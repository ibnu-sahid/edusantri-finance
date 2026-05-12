# EduSantri Finance Service

Payment, tuition, and financial management service.

## Features

- **Fee Management** — Define fee types (SPP, boarding, uniforms, etc.)
- **Invoice Generation** — Create invoices for students with due dates
- **Payment Recording** — Record payments with auto-status updates (pending → partial → paid)
- **Auth Integration** — JWT verification, admin-only write operations

## API Endpoints

### Fees (`/api/v1/fees`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/` | Public | List fee types |
| POST | `/` | Admin | Create fee type |
| GET | `/{id}` | Public | Get fee type |
| PUT | `/{id}` | Admin | Update fee type |
| DELETE | `/{id}` | Admin | Delete fee type |

### Invoices (`/api/v1/invoices`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/` | Public | List invoices (filter by student/status) |
| POST | `/` | Admin | Create invoice |
| GET | `/{id}` | Public | Get invoice details |
| PUT | `/{id}` | Admin | Update invoice |

### Payments (`/api/v1/payments`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/` | Public | List payments (filter by invoice) |
| POST | `/` | Any auth | Record payment |
| GET | `/{id}` | Public | Get payment details |

## Quick Start

```bash
docker compose exec finance_service python seed.py
```

## Models

- **Fee** — Fee type definitions (name, amount, period)
- **Invoice** — Student invoices (amount, due date, status)
- **Payment** — Payment records (amount, method, reference)

## Status Flow

```
pending → partial → paid
       ↘ cancelled
```
