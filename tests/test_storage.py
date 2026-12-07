import os
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from cloudflow import api
from cloudflow.database import database_url, make_engine, make_session_factory
from cloudflow.db_models import TransactionRecord
from cloudflow.models import Transaction
from cloudflow.repository import TransactionRepository


@pytest.fixture(scope="module")
def engine():
    load_dotenv(override=False)
    if not os.getenv("TEST_DB_NAME"):
        pytest.skip("Configure TEST_DB_* to run PostgreSQL integration tests")

    engine = make_engine(testing=True)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    try:
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def transaction():
    return Transaction(
        transaction_id=uuid4(),
        account_id=str(uuid4()),
        transaction_date=date(2026, 12, 5),
        description="Synthetic purchase",
        amount=Decimal("-15.49"),
        currency="USD",
        source="csv",
    )


@pytest.fixture
def repository(engine, transaction):
    sessions = make_session_factory(engine)
    yield TransactionRepository(sessions)
    with sessions.begin() as session:
        session.execute(
            delete(TransactionRecord).where(
                TransactionRecord.account_id.in_(
                    [transaction.account_id, "other-" + transaction.account_id]
                )
            )
        )


def test_storage_round_trip(repository, transaction):
    duplicate = replace(transaction, transaction_id=uuid4())
    other = replace(
        transaction,
        transaction_id=uuid4(),
        account_id="other-" + transaction.account_id,
        amount=Decimal("9999999999999999.99"),
        category="synthetic groceries",
        external_id="synthetic-1",
    )
    repository.store([transaction, duplicate, other])

    rows = repository.list_by_account(transaction.account_id)
    assert rows == sorted([transaction, duplicate], key=lambda row: row.transaction_id)
    assert all(isinstance(row.amount, Decimal) for row in rows)
    assert rows[0].category is None
    assert rows[0].external_id is None
    assert repository.list_by_account(other.account_id) == [other]
    assert repository.list_by_account(str(uuid4())) == []


def test_batch_rollback_on_duplicate_primary_key(repository, transaction):
    repository.store([transaction])
    new = replace(transaction, transaction_id=uuid4())

    with pytest.raises(IntegrityError):
        repository.store([new, transaction])

    assert repository.list_by_account(transaction.account_id) == [transaction]
    repository.store([new])
    assert len(repository.list_by_account(transaction.account_id)) == 2


@pytest.mark.parametrize(
    "value", ["0.001", "9999999999999999.999", "1E16", "-1E16", "NaN", "Infinity"]
)
def test_invalid_amount_rejected_before_opening_session(transaction, value):
    repository = TransactionRepository(sessionmaker())

    with pytest.raises(ValueError, match="amount"):
        repository.store([transaction, replace(transaction, amount=Decimal(value))])


def test_reject_development_database_for_integration(monkeypatch):
    monkeypatch.setenv("DB_NAME", "cloudflow_test")
    monkeypatch.setenv("TEST_DB_NAME", "cloudflow_test")
    monkeypatch.setenv("TEST_DB_USER", "synthetic_test_user")
    monkeypatch.setenv("TEST_DB_HOST", "127.0.0.1")

    with pytest.raises(ValueError, match="separate database"):
        database_url(testing=True)

def test_api_round_trip_with_postgresql(engine, repository, transaction, monkeypatch):
    monkeypatch.setattr(api, "make_engine", lambda: engine)
    path = f"/accounts/{transaction.account_id}/transactions"
    content = (
        "date,description,amount,currency\n"
        "2026-12-05,Synthetic purchase,-15.49,USD\n"
        "2026-12-05,Synthetic fractional amount,0.001,USD\n"
    )

    with TestClient(api.app) as client:
        imported = client.post(
            path + "/import", files={"file": ("synthetic.csv", content, "text/csv")}
        )
        retrieved = client.get(path)

    assert imported.status_code == 200
    assert imported.json()["accepted_count"] == 1
    assert imported.json()["rejected_count"] == 1
    assert retrieved.status_code == 200
    record, = retrieved.json()
    stored, = repository.list_by_account(transaction.account_id)
    assert record["transaction_id"] == str(stored.transaction_id)
    assert record["amount"] == "-15.49"
