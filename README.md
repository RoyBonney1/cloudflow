# CloudFlow

CloudFlow is a financial data processing platform designed to automate the ingestion, validation and asynchronous processing of transaction files.

## Project goals

- Validate financial CSV files.
- Identify and report invalid transaction records.
- Process files asynchronously.
- Handle processing failures and duplicate requests.
- Deploy cloud infrastructure using Terraform.

## Technology stack

- Python 3.12
- pytest
- Ruff
- Git and GitHub

Planned technologies: FastAPI, AWS S3, Amazon SQS and Terraform.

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

Currently working on M0: project initialization and development environment setup. Application functionality has not yet been implemented.
