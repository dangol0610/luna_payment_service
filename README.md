# Luna Payment — Async Payment Processing Service

Микросервис для асинхронной обработки платежей с гарантированной доставкой событий через Outbox pattern.

## Архитектура

```
┌──────────┐     POST /payments      ┌──────────┐
│  Client  │ ───────────────────────► │  FastAPI │
│          │ ◄─────────────────────── │  (API)   │
└──────────┘    202 Accepted          └────┬─────┘
                                           │
                              ┌────────────┴────────────┐
                              │   PostgreSQL             │
                              │  payments + outbox       │
                              └────────────┬────────────┘
                                           │
                              ┌────────────▼────────────┐
                              │   Relay Process          │
                              │  (outbox → RabbitMQ)     │
                              └────────────┬────────────┘
                                           │
                              ┌────────────▼────────────┐
                              │   RabbitMQ               │
                              │  payment.created queue   │
                              └────────────┬────────────┘
                                           │
                              ┌────────────▼────────────┐
                              │   FastStream Consumer    │
                              │  (process + webhook)     │
                              └─────────────────────────┘
```

## Стек

- **FastAPI** — REST API
- **SQLAlchemy 2.0** (async) + **asyncpg** — работа с БД
- **PostgreSQL** — хранение платежей и outbox-сообщений
- **FastStream** + **aio-pika** — RabbitMQ consumer
- **Alembic** — миграции
- **Pydantic v2** — валидация схем
- **httpx** — отправка webhook уведомлений
- **tenacity** — retry логика с экспоненциальной задержкой

## Запуск

### Через Docker Compose

```bash
docker compose up -d
```

Запустятся 5 сервисов:

| Сервис | Порт | Описание |
|--------|------|----------|
| `postgres` | 5432 | PostgreSQL |
| `rabbitmq` | 5672, 15672 | RabbitMQ + Management UI |
| `fastapi` | 8000 | REST API |
| `faststream` | — | Consumer + Outbox relay |
| `pgadmin` | 5050 | pgAdmin (admin@admin.com / admin) |

### Локальная разработка

```bash
uv sync
source .venv/bin/activate

# Применить миграции
alembic upgrade head

# Запустить API
uvicorn src.main:app --reload

# Запустить consumer (в другом терминале)
faststream run src.apps.faststream.main:app
```

## API

### Аутентификация

Все эндпоинты требуют заголовок `X-API-Key`:

```bash
export API_KEY=frZh2XCLvq3Qoyu9pcFLWctGGAUzibfVIzC5SbwvGZE
```

### Создание платежа

```bash
curl -X POST http://localhost:8000/api/v1/payments/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -H "Idempotency-Key: $(uuidgen)" \
  -d '{
    "amount": 1500.00,
    "currency": "RUB",
    "description": "Оплата заказа #12345",
    "webhook_url": "https://webhook.site/your-unique-id",
    "meta": {"order_id": "12345", "user_id": "67890"}
  }'
```

**Ответ (202 Accepted):**
```json
{
  "id": "a1b2c3d4-...",
  "status": "pending",
  "created_at": "2026-04-13T10:00:00Z"
}
```

### Получение платежа

```bash
curl http://localhost:8000/api/v1/payments/{payment_id} \
  -H "X-API-Key: $API_KEY"
```

**Ответ:**
```json
{
  "id": "a1b2c3d4-...",
  "amount": 1500.00,
  "currency": "RUB",
  "description": "Оплата заказа #12345",
  "status": "succeeded",
  "webhook_url": "https://webhook.site/your-unique-id",
  "meta": {"order_id": "12345", "user_id": "67890"},
  "created_at": "2026-04-13T10:00:00Z",
  "processed_at": "2026-04-13T10:00:05Z"
}
```

### Статусы платежа

| Статус | Описание |
|--------|----------|
| `pending` | Платёж создан, ожидает обработки |
| `succeeded` | Платёж успешно обработан |
| `failed` | Обработка завершилась ошибкой |

## Outbox Pattern

Гарантия доставки событий через паттерн Transactional Outbox:

1. **API** записывает `Payment` + `OutboxMessage` в **одной транзакции**
2. **Relay process** (фоновый цикл) читает `PENDING` сообщения из `outbox_messages`
3. Публикует в RabbitMQ → обновляет статус на `PUBLISHED`
4. При ошибке: инкремент `retry_count` → после 3 попыток → `FAILED`

```
POST /payments → [payment + outbox] → COMMIT
                                           ↓
                              Relay: SELECT WHERE status='pending'
                                           ↓
                              broker.publish() → UPDATE status='published'
```

## Retry & Dead Letter Queue

### Consumer (обработка платежа)

1. Получает сообщение из `payment.created` (quorum queue)
2. Эмулирует обработку (2–5 сек, 90% успех / 10% ошибка)
3. Обновляет статус платежа (`succeeded` / `failed`)
4. Отправляет webhook с retry (3 попытки, экспоненциальная задержка: 1с, 2с, 4с)

### DLQ

- Очередь `payment.created` имеет `x-delivery-limit: 3`
- После 3 nack RabbitMQ автоматически отправляет сообщение в DLQ
- DLQ subscriber логирует и финально помечает платёж как `FAILED`

## Структура проекта

```
src/
├── main.py                          # FastAPI приложение
├── api/
│   └── api_router.py                # Корневой роутер /api/v1
├── apps/
│   ├── payment/
│   │   ├── models.py                # SQLAlchemy модель Payment
│   │   ├── schemas.py               # Pydantic DTO
│   │   ├── repository.py            # CRUD операции
│   │   ├── service.py               # Бизнес-логика создания
│   │   ├── dependencies.py          # DI для FastAPI
│   │   └── routers.py               # HTTP эндпоинты
│   ├── outbox/
│   │   ├── models.py                # SQLAlchemy модель OutboxMessage
│   │   ├── repository.py            # CRUD + retry логика
│   │   └── dependencies.py          # DI
│   └── faststream/
│       ├── main.py                  # FastStream приложение
│       ├── schemas.py               # Схемы сообщений
│       ├── queues.py                # Конфигурация очередей (DLQ, quorum)
│       ├── dependencies.py          # Общие DI зависимости для FastStream
│       ├── consumer/
│       │   ├── handler.py           # RabbitMQ subscriber + DLQ
│       │   ├── service.py           # Логика обработки платежа
│       │   └── webhook.py           # Webhook отправка с tenacity retry
│       └── publisher/
│           └── relay_process.py     # Outbox → RabbitMQ relay
├── settings/
│   └── settings.py                  # Pydantic-settings конфигурация
├── utils/
│   ├── database.py                  # Async SQLAlchemy engine
│   ├── dependencies.py              # Общие DI зависимости
│   ├── exceptions.py                # Кастомные исключения
│   └── security.py                  # API Key валидация
└── migrations/
    └── versions/                    # Alembic миграции
```

## Конфигурация

Переменные окружения (файл `src/.env`):

```env
# PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=luna_payments
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# RabbitMQ
RABBITMQ_HOST=rabbitmq
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest

# API
API_KEY=your-secret-key-here
```

## Миграции

```bash
# Создать новую миграцию
alembic revision --autogenerate -m "description"

# Применить все миграции
alembic upgrade head

# Откатить последнюю
alembic downgrade -1
```

## RabbitMQ Management UI

Откройте **http://localhost:15672** (guest / guest) для просмотра очередей, обменников и сообщений.
