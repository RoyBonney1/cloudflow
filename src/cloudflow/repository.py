from collections.abc import Iterable
from dataclasses import asdict
from decimal import Context, Decimal

from sqlalchemy import insert, select
from sqlalchemy.orm import Session, sessionmaker

from cloudflow.db_models import TransactionRecord
from cloudflow.models import Transaction

_AMOUNT_LIMIT = Decimal("10000000000000000")
_CENT = Decimal("0.01")


class TransactionRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def store(self, transactions: Iterable[Transaction]) -> None:
        records = []
        for transaction in transactions:
            amount = transaction.amount
            if not amount.is_finite() or amount.copy_abs() >= _AMOUNT_LIMIT:
                raise ValueError("amount must be finite and within the NUMERIC(18, 2) range")
            if amount != amount.quantize(_CENT, context=Context(prec=19)):
                raise ValueError("amount cannot have fractional cents")
            records.append(asdict(transaction))

        if records:
            with self.sessions.begin() as session:
                session.execute(insert(TransactionRecord), records)

    def list_by_account(self, account_id: str) -> list[Transaction]:
        statement = (
            select(*TransactionRecord.__table__.columns)
            .where(TransactionRecord.account_id == account_id)
            .order_by(TransactionRecord.transaction_date, TransactionRecord.transaction_id)
        )
        with self.sessions() as session:
            return [Transaction(**row) for row in session.execute(statement).mappings()]
