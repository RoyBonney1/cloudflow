import csv
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from io import TextIOWrapper
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from cloudflow import __version__
from cloudflow.database import make_engine, make_session_factory
from cloudflow.parser import parse_csv_stream
from cloudflow.repository import TransactionRepository
from cloudflow.schemas import ImportResult, RowError, TransactionResponse

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        engine = await run_in_threadpool(make_engine)
    except (ValueError, SQLAlchemyError):
        app.state.sessions = None
        yield
        return

    try:
        app.state.sessions = make_session_factory(engine)
        yield
    finally:
        await run_in_threadpool(engine.dispose)


app = FastAPI(title="CloudFlow", version=__version__, lifespan=lifespan)


@app.exception_handler(SQLAlchemyError)
def database_error_handler(request: Request, error: SQLAlchemyError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Transaction storage is unavailable"})


@app.exception_handler(RequestValidationError)
def validation_error_handler(request: Request, error: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422, content={"detail": "Invalid request. Supply a multipart file for imports"}
    )


def get_repository(request: Request) -> TransactionRepository:
    sessions = getattr(request.app.state, "sessions", None)
    if sessions is None:
        raise HTTPException(status_code=503, detail="Transaction storage is unavailable")
    return TransactionRepository(sessions)


Repository = Annotated[TransactionRepository, Depends(get_repository)]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/accounts/{account_id}/transactions/import")
def import_transactions(account_id: str, file: UploadFile, repository: Repository) -> ImportResult:
    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds the 5 MiB upload limit")

    try:
        with TextIOWrapper(file.file, encoding="utf-8", newline="") as stream:
            transactions, rejected = parse_csv_stream(stream, account_id, file_name="upload.csv")
    except (csv.Error, ValueError):
        raise HTTPException(status_code=400, detail="Invalid UTF-8 CSV file or header") from None

    if transactions:
        repository.store(transactions)
    return ImportResult(
        account_id=account_id,
        accepted_count=len(transactions),
        rejected_count=len(rejected),
        errors=[RowError(row_number=row.row_number, error=row.error) for row in rejected],
    )


@app.get("/accounts/{account_id}/transactions")
def list_transactions(account_id: str, repository: Repository) -> list[TransactionResponse]:
    return [
        TransactionResponse.model_validate(transaction)
        for transaction in repository.list_by_account(account_id)
    ]
