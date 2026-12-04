# Loan Report Engine

A FastAPI-based loan report generation system with async worker processing. Users submit report requests via REST API, which are queued in PostgreSQL and processed by background workers that generate CSV reports.

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Client    │────▶│  FastAPI    │────▶│  PostgreSQL │
│  (HTTP)     │     │   API       │     │  (Queue)    │
└─────────────┘     └─────────────┘     └──────┬──────┘
                                                │
                                                ▼
                                         ┌─────────────┐
                                         │  Workers    │
                                         │ (Poll &     │
                                         │  Process)   │
                                         └──────┬──────┘
                                                │
                                                ▼
                                         ┌─────────────┐
                                         │   CSV Files │
                                         │  (Storage)  │
                                         └─────────────┘
```

## Features

- **REST API** - Submit loan register report requests with filters (date range, status, branch)
- **Async Processing** - Background workers poll for pending jobs using `SELECT ... FOR UPDATE SKIP LOCKED`
- **Streaming CSV Generation** - Memory-efficient chunked database queries for large datasets
- **PostgreSQL Functions** - Uses `loan_report_db.get_loan_register()` stored procedure
- **Fake Data Generator** - Populates realistic test data (branches, customers, loans, installments)
- **Health Checks** - `/health` endpoint verifies database connectivity

## Tech Stack

| Layer | Technology |
|-------|------------|
| API | FastAPI 0.165+ |
| Database | PostgreSQL (psycopg3, SQLAlchemy 2.1) |
| Workers | ThreadPoolExecutor + threading.Event |
| Config | pydantic-settings (env-based) |
| Data Gen | Faker (en_IN locale) |

## Project Structure

```
loanReportEngine/
├── app/
│   ├── main.py                 # FastAPI app entry point
│   ├── core/
│   │   └── config.py           # Pydantic settings from .env
│   ├── database/
│   │   └── connection.py       # SQLAlchemy engine & session
│   ├── api/
│   │   └── report.py           # POST /api/v1/reports/
│   ├── schemas/
│   │   └── report.py           # Pydantic request/response models
│   ├── models/
│   │   ├── base.py             # SQLAlchemy declarative base
│   │   └── report_request.py   # ReportRequest ORM model
│   ├── services/
│   │   ├── csv_generator.py    # Streaming CSV writer
│   │   └── report_service.py   # Create report request in DB
│   ├── workers/
│   │   ├── job_manager.py      # Claim next pending job (SKIP LOCKED)
│   │   └── worker.py           # Worker loop + ThreadPoolExecutor
│   └── data_generator/
│       ├── main.py             # Generate fake loan data
│       ├── config.py           # Generation parameters
│       └── generate_*.py       # Branch/customer/loan/installment generators
├── requirements.txt
└── .env                        # Database & worker config
```

## Quick Start

### 1. Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Database schema `loan_report_db` with function `get_loan_register(from_date, to_date, loan_status, branch_id)`

### 2. Install Dependencies

```bash
python -m venv loanVenv
source loanVenv/bin/activate
pip install -r requirements.txt
```

### 3. Configure Environment

Create `.env` in project root:

```env
APP_NAME="Loan Report Engine"
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_USER=postgres
DATABASE_PASSWORD=your_password
DATABASE_NAME=loan_report_db
DATABASE_SCHEMA=loan_report_db

WORKER_COUNT=3
WORKER_POLL_INTERVAL_SECONDS=5
FETCH_CHUNK_SIZE=10000
REPORT_STORAGE_PATH=./reports
```

### 4. Generate Test Data (Optional)

```bash
python -m app.data_generator.main
```

### 5. Run API Server

```bash
uvicorn app.main:app --reload --port 8000
```

### 6. Run Workers (Separate Terminal)

```bash
python -m app.workers.worker
```

## API Usage

### Submit Report Request

```bash
curl -X POST http://localhost:8000/api/v1/reports/ \
  -H "Content-Type: application/json" \
  -d '{
    "report_name": "loan_register",
    "requested_by": "user123",
    "filters": {
      "from_date": "2024-01-01",
      "to_date": "2024-12-31",
      "loan_status": "ACTIVE",
      "branch_id": 1
    }
  }'
```

**Response:**
```json
{
  "request_id": 1,
  "report_name": "loan_register",
  "status": "PENDING",
  "created_at": "2024-01-15T10:30:00"
}
```

### Health Check

```bash
curl http://localhost:8000/health
```

## Worker Flow

1. **Claim Job** - `SELECT ... FROM report_requests WHERE status='PENDING' ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 1`
2. **Update Status** - Set to `PROCESSING`, record `started_at`
3. **Generate CSV** - Stream query results in chunks to file
4. **Complete** - Update status to `COMPLETED` with `file_path` and `total_records`
5. **Error Handling** - On failure, set status to `FAILED` with `error_message`

## Known Gaps / TODOs

- [ ] Retry mechanism for failed jobs (model has `retry_count` column)
- [ ] Graceful worker shutdown handling edge cases
- [ ] API to retrieve completed report file/download
- [ ] Report listing/filtering endpoints
- [ ] Authentication/authorization
- [ ] Structured logging (currently uses print)
- [ ] Unit/integration tests

## Database Schema (Expected)

The system expects these tables in the `loan_report_db` schema:

- `branches` - Branch master data
- `customers` - Customer records linked to branches
- `customer_loans` - Loan records linked to customers
- `loan_installments` - Installment schedule per loan
- `report_requests` - Job queue (auto-created by SQLAlchemy)

And a PostgreSQL function:
```sql
CREATE FUNCTION loan_report_db.get_loan_register(
    from_date DATE,
    to_date DATE,
    loan_status VARCHAR,
    branch_id BIGINT
) RETURNS SETOF record ...
```

## License

Internal project — not licensed for external distribution.