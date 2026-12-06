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

## Testing

```powershell
python -m pytest -v
```

## Linting

```powershell
python -m ruff check .
```

## Project status

M1 is limited to local CSV parsing, transaction normalization, and validation using synthetic financial data. CSV uploads, Plaid synchronization, and the other roadmap features are planned for later milestones.

Future ingestion components should accommodate multiple sources. Keep source-specific parsing and field mapping at the ingestion boundary so CSV statements and future Plaid transactions can use the same normalized transaction format and validation rules.
