# EduSantri Finance Service

Payment, tuition, and financial management service for the EduSantri microservices ecosystem.
Manages fee types, student invoices, payments, student wallets, and accounting (COA + journals).

## Features

- **Fee Management** — Define fee types (SPP, boarding, uniforms, development, extracurricular)
- **Invoice Generation** — Create invoices for students with fee references, amounts, and due dates
- **Payment Recording** — Record payments with auto-status computation (pending → partial → paid)
- **Student Money** — Student wallet CRUD with debit/credit mutation processing and running balance
- **Accounting** — Chart of Accounts tree (parent/children) + journal entry pairs (debit/credit with auto group_id)

- **Event Publishing** — RabbitMQ events on create/update/delete for all entities (exchange: `finance_events`)
- **Auth Integration** — All endpoints require JWT; admin role required for admin operations
- **Soft Delete** — All data uses `deleted_at`; no true deletions

## Database ERD

```mermaid
erDiagram
    fees {
        int id PK
        string name
        decimal amount
        string period
        text description
        bool is_active
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    invoices {
        int id PK
        int student_user_id
        int fee_id FK
        decimal amount_due
        date due_date
        string status
        date period_start
        date period_end
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    payments {
        int id PK
        int invoice_id FK
        decimal amount_paid
        datetime payment_date
        string payment_method
        string reference_number
        text notes
        string created_by
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    student_money {
        int id PK
        int student_user_id
        int school_id
        decimal amount
        decimal x_limit
        decimal accumulation
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    student_money_mutations {
        int id PK
        int student_user_id
        int school_id
        datetime date
        int user_id
        string card_id
        decimal open
        decimal debit
        decimal credit
        decimal close
        text note
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    student_money_monthlies {
        int id PK
        int student_user_id
        int school_id
        int month
        int year
        decimal open
        decimal debit
        decimal credit
        decimal close
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    accounting_coas {
        int id PK
        int school_id
        string code
        bool is_header
        string name
        int parent_id FK
        string type
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    accounting_journals {
        int id PK
        int group_id
        int school_id
        datetime date
        int user_id
        int accounting_coa_id FK
        string type
        decimal amount
        text note
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }

    fees ||--o{ invoices : "has"
    invoices ||--o{ payments : "has"
    accounting_coas ||--o{ accounting_coas : "parent/children"
    accounting_coas ||--o{ accounting_journals : "referenced in"
```

**Cross-service relationships:**
- `invoices.student_user_id` references `users.id` in the Auth Service
- `payments.created_by` stores the JWT `sub` claim (auth user ID)
- `student_money.student_user_id`, `student_money_mutations.student_user_id` reference Auth Service users
- Merchant & Top-Up management has been extracted to the standalone **Merchant Service** (`:8009`)

## Invoice Status Flow

```
pending ──→ partial ──→ paid
   │                   
   └──→ overdue ─────→ paid
   └──→ cancelled
```

- **pending** — Initial state on creation
- **partial** — One or more payments recorded but total < amount_due
- **paid** — Sum of payments >= amount_due (set automatically)
- **overdue** — Manually set via `POST /mark-overdue` (admin only); past-due pending/partial invoices
- **cancelled** — Manually set by admin

## API Endpoints

### Fees (`/api/v1/fees`)

| Method | Path | Auth | Request | Response | Description | Events |
|--------|------|------|---------|----------|-------------|--------|
| GET | `/` | Bearer | Query: `skip`, `limit`, `is_active` | `list[FeeResponse]` | List fee types | — |
| POST | `/` | Admin | `FeeCreate` | `FeeResponse` (201) | Create fee type | `finance.fee.created` |
| GET | `/{fee_id}` | Bearer | — | `FeeResponse` | Get fee by ID | — |
| PUT | `/{fee_id}` | Admin | `FeeUpdate` | `FeeResponse` | Update fee | `finance.fee.updated` |
| DELETE | `/{fee_id}` | Admin | — | 204 | Soft-delete fee | `finance.fee.deleted` |

### Invoices (`/api/v1/invoices`)

| Method | Path | Auth | Request | Response | Description | Events |
|--------|------|------|---------|----------|-------------|--------|
| GET | `/` | Bearer | Query: `skip`, `limit`, `student_user_id`, `status` | `list[InvoiceResponse]` | List invoices | — |
| POST | `/` | Admin | `InvoiceCreate` | `InvoiceResponse` (201) | Create invoice | `finance.invoice.created` |
| GET | `/{invoice_id}` | Bearer | — | `InvoiceResponse` | Get invoice by ID | — |
| PUT | `/{invoice_id}` | Admin | `InvoiceUpdate` | `InvoiceResponse` | Update invoice | `finance.invoice.updated` |
| DELETE | `/{invoice_id}` | Admin | — | 204 | Soft-delete invoice | `finance.invoice.deleted` |
| POST | `/mark-overdue` | Admin | `OverdueRequest` | `OverdueResponse` | Mark pending/partial past-due invoices as overdue | — |

### Payments (`/api/v1/payments`)

| Method | Path | Auth | Request | Response | Description | Events |
|--------|------|------|---------|----------|-------------|--------|
| GET | `/` | Bearer | Query: `skip`, `limit`, `invoice_id` | `list[PaymentResponse]` | List payments | — |
| POST | `/` | Bearer | `PaymentCreate` | `PaymentResponse` (201) | Record payment; auto-updates invoice status | `finance.payment.created` |
| GET | `/{payment_id}` | Bearer | — | `PaymentResponse` | Get payment by ID | — |
| PUT | `/{payment_id}` | Admin | `PaymentUpdate` | `PaymentResponse` | Update payment | `finance.payment.updated` |
| DELETE | `/{payment_id}` | Admin | — | 204 | Soft-delete payment | `finance.payment.deleted` |

### Student Money (`/api/v1/student-money`)

| Method | Path | Auth | Request | Response | Description | Events |
|--------|------|------|---------|----------|-------------|--------|
| GET | `/` | Bearer | Query: `skip`, `limit`, `school_id`, `student_user_id` | `list[StudentMoneyResponse]` | List student wallets | — |
| POST | `/` | Admin | `StudentMoneyCreate` | `StudentMoneyResponse` (201) | Create wallet | `finance.student_money.created` |
| GET | `/{id}` | Bearer | — | `StudentMoneyResponse` | Get wallet by ID | — |
| PUT | `/{id}` | Admin | `StudentMoneyUpdate` | `StudentMoneyResponse` | Update wallet (x_limit) | `finance.student_money.updated` |
| DELETE | `/{id}` | Admin | — | 204 | Soft-delete wallet | `finance.student_money.deleted` |
| POST | `/{id}/mutations` | Admin | `StudentMoneyMutationCreate` | ...MutationResponse (201) | Process mutation; auto-computes running balance (open/close) | `finance.student_money.mutation.created` |
| GET | `/{id}/mutations` | Bearer | Query: `skip`, `limit`, `start_date`, `end_date` | `list[...MutationResponse]` | List mutations for wallet | — |

### Accounting (`/api/v1/accounting`)

#### COA (Chart of Accounts)

| Method | Path | Auth | Request | Response | Description | Events |
|--------|------|------|---------|----------|-------------|--------|
| GET | `/coas` | Bearer | Query: `skip`, `limit`, `school_id`, `parent_id` | `list[AccountingCoaResponse]` | List COAs (filterable by school/parent) | — |
| POST | `/coas` | Admin | `AccountingCoaCreate` | `AccountingCoaResponse` (201) | Create COA (parent_id for tree structure) | `finance.coa.created` |
| GET | `/coas/{coa_id}` | Bearer | — | `AccountingCoaResponse` | Get COA with children (tree) | — |
| PUT | `/coas/{coa_id}` | Admin | `AccountingCoaUpdate` | `AccountingCoaResponse` | Update COA | `finance.coa.updated` |
| DELETE | `/coas/{coa_id}` | Admin | — | 204 | Soft-delete COA | `finance.coa.deleted` |

#### Journals

| Method | Path | Auth | Request | Response | Description | Events |
|--------|------|------|---------|----------|-------------|--------|
| GET | `/journals` | Bearer | Query: `skip`, `limit`, `school_id`, `accounting_coa_id`, `start_date`, `end_date` | `list[...JournalResponse]` | List journal entries | — |
| POST | `/journals` | Admin | `AccountingJournalCreate` | `AccountingJournalResponse` (201) | Create journal entry; auto-assigns group_id | `finance.journal.created` |
| GET | `/journals/group/{group_id}` | Bearer | — | `list[...JournalResponse]` | Get all entries in a group | — |
| DELETE | `/journals/{journal_id}` | Admin | — | 204 | Soft-delete journal entry | `finance.journal.deleted` |

> **Note:** Merchant & Top-Up endpoints have been extracted to the standalone **Merchant Service** (`:8009`, exchange `merchant_events`). See `services/merchant/README.md`.

## Event Publishing (RabbitMQ)

The finance service publishes events to the `finance_events` topic exchange.

### Routing Key Convention

```
finance.{entity}.{action}
```

| Entity | Actions | Example |
|--------|---------|---------|
| `fee` | created, updated, deleted | `finance.fee.created` |
| `invoice` | created, updated, deleted | `finance.invoice.created` |
| `payment` | created, updated, deleted | `finance.payment.created` |
| `student_money` | created, updated, deleted | `finance.student_money.created` |
| `student_money.mutation` | created | `finance.student_money.mutation.created` |
| `coa` | created, updated, deleted | `finance.coa.created` |
| `journal` | created, deleted | `finance.journal.created` |
| `merchant` | created, updated, deleted | Moved to Merchant Service |
| `merchant_tx` | created | Moved to Merchant Service |
| `top_up` | created, updated | Moved to Merchant Service |

### Event Payload

```json
{
  "event": "finance.invoice.created",
  "entity_id": 42,
  "data": { ... },
  "timestamp": "2026-05-12T12:00:00Z"
}
```

## Auth Architecture

```
 Request → Finance Service
               │
               ├─ JWT verified LOCALLY via shared JWT_SECRET_KEY
               │
               ├─ Read (GET) → Bearer token (any authenticated user)
               ├─ Write (POST/PUT/DELETE) → Admin role required
               ├─ POST /payments → Bearer (any authenticated user)
                ├─ (Merchant endpoints moved to Merchant Service)
               │
               └─ User existence check (on invoice create):
                    GET {AUTH_SERVICE_URL}/api/v1/users/{student_user_id}
```

## RabbitMQ Setup

The service connects to RabbitMQ on startup via `setup_rabbitmq()` in the lifespan hook.
Configure via `RABBITMQ_URL` environment variable:

```
amqp://user:password@host:5672/vhost
```

Connection errors are logged but do not block startup. If RabbitMQ is unavailable,
events are silently skipped (logged as warnings).

## Seed Data

Run with: `docker compose exec finance_service python seed.py`

Creates 6 fee types and 36 invoice items for all 16 students (auth user IDs 6-21).

Prerequisites: Auth Service + Student Service seeded (students must exist with auth user IDs 6-21).

## Dependencies

- **FastAPI 0.111** — Async web framework
- **SQLAlchemy 2.0** — Async ORM (asyncpg)
- **PostgreSQL 15** — Database
- **aio-pika 9.4** — RabbitMQ async client
- **httpx** — Inter-service HTTP client (Auth Service calls)
- **python-jose** — JWT verification

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | — | `postgresql+asyncpg://user:pass@host:5432/db_finance` |
| `AUTH_SERVICE_URL` | `http://edusantri_auth:8001` | Auth Service internal URL |
| `RABBITMQ_URL` | `amqp://edusantri_mq:RabbitMQSecurePass123@edusantri_rabbitmq:5672/edusantri_vhost` | RabbitMQ connection string |
| `JWT_SECRET_KEY` | — | Shared JWT secret (must match Auth Service) |

## Project Structure

```
services/finance/
 app/
  api/
   __init__.py          # Router exports
   fees.py              # Fee CRUD + event publishing
   invoices.py          # Invoice CRUD + mark-overdue + event publishing
   payments.py          # Payment CRUD + auto-status + event publishing
   student_money.py     # Student wallet CRUD + mutation processing
   accounting.py        # COA tree + journal entries with auto group_id
    # (merchant & top-up moved to Merchant Service)
  broker/
   __init__.py          # Public API: setup_rabbitmq, close_rabbitmq, publish_event
   producer.py          # RabbitMQ producer (topic exchange `finance_events`)
  core/
   config.py            # Pydantic Settings
   security.py          # JWT decode + auth dependencies
   auth_client.py       # Auth Service HTTP client
  db/
   base.py              # DeclarativeBase, TimestampMixin, SoftDeleteMixin
   session.py           # Async session factory
  models/
   fee.py               # Fee model
   invoice.py           # Invoice model
   payment.py           # Payment model
   student_money.py     # Student wallet model
   student_money_mutation.py  # Mutation model
   student_money_monthly.py   # Monthly snapshot model
   accounting_coa.py    # Chart of Accounts model
   accounting_journal.py      # Journal entry model
    # (merchant, merchant_tx, student_top_up moved to Merchant Service)
  schemas/
   fee.py               # FeeCreate, FeeUpdate, FeeResponse
   invoice.py           # InvoiceCreate, InvoiceUpdate, InvoiceResponse
   payment.py           # PaymentCreate, PaymentUpdate, PaymentResponse (+ PaymentMethod enum)
   student_money.py     # StudentMoneyCreate/Update/Response, MutationCreate/Response
   accounting.py        # AccountingCoaCreate/Update/Response, AccountingJournalCreate/Response
    # (merchant schemas moved to Merchant Service)
  main.py               # FastAPI entry point
 seed.py                # Demo data seeder
 Dockerfile
 requirements.txt
```

## Port

`8003` (internal Docker network: `edusantri_finance:8003`)
