# CloudFlow

CloudFlow is a personal finance intelligence platform for understanding spending across bank and credit card accounts.

## Product goals

- Import bank and credit card statements through CSV uploads.
- Synchronize bank transactions automatically through Plaid in a future milestone.
- Categorize transactions and analyze spending.
- Detect recurring subscriptions and flag potential duplicate charges.
- Provide a personal finance dashboard.

## Engineering roadmap

- Build the backend with Python 3.12 and FastAPI.
- Use AWS S3 for statement uploads and Amazon SQS for asynchronous processing with retries, idempotency, and failure recovery.
- Store transactions in a database and enforce authentication and user data isolation.
- Build the dashboard with React.
- Manage infrastructure with Terraform and automate CI/CD with GitHub Actions.
- Use pytest and Ruff for local and CI checks.

## Local setup

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -e ".[dev]"
```

## Database setup

Use PostgreSQL with an application role that owns the development database or has permission to run migrations and read and write transactions. For a fresh local setup, an administrator can create the databases and roles below in `psql`. Use unique passwords when prompted and skip creation for resources already provisioned.

```sql
CREATE ROLE cloudflow_app LOGIN;
\password cloudflow_app
CREATE DATABASE cloudflow OWNER cloudflow_app;
CREATE ROLE cloudflow_test_app LOGIN;
\password cloudflow_test_app
CREATE DATABASE cloudflow_test OWNER cloudflow_test_app;
```

Copy the sample configuration and replace the placeholders in `.env`. Environment variables take precedence over values in the file.

```powershell
Copy-Item .env.example .env
python -m alembic upgrade head
python -m alembic current
```

To revert the initial migration, run `python -m alembic downgrade base`. This drops the transactions table and its data. Apply or revert migrations explicitly. Importing CloudFlow does not connect to the database or create tables.

`TransactionRepository` takes the session factory returned by `make_session_factory(make_engine())`. Its `store` method writes a batch atomically, and `list_by_account` returns domain transactions filtered by account ID and ordered by date and transaction ID. Account filtering is a query feature. Authorization is deferred to a later milestone. Storage preserves distinct UUIDs and rejects non-finite amounts, amounts outside `NUMERIC(18, 2)`, and amounts with nonzero fractional cents.

## Testing

For PostgreSQL integration tests, uncomment and fill in the dedicated TEST_DB_* settings in the sample configuration. The test database name must end in _test and differ from DB_NAME. The tests apply migrations to the dedicated database and clean up their synthetic rows. Without TEST_DB_NAME, PostgreSQL integration tests are skipped. A configured but unreachable database fails the integration tests.

```powershell
python -m pytest -v
```

## Linting

```powershell
python -m ruff check .
```

## Project status

M1 covers local CSV parsing, transaction normalization, and validation. M2 adds PostgreSQL transaction storage, migrations, and integration tests. Development and tests use synthetic financial data. CSV uploads, Plaid synchronization, and the other roadmap features are planned for later milestones.

Future ingestion components should accommodate multiple sources. Keep source-specific parsing and field mapping at the ingestion boundary so CSV statements and future Plaid transactions can use the same normalized transaction format and validation rules.
