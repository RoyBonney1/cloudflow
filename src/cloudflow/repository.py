from collections.abc import Iterable
from dataclasses import asdict

from sqlalchemy import insert, select
from sqlalchemy.orm import Session, sessionmaker

from cloudflow.db_models import TransactionRecord
from cloudflow.models import Transaction
from cloudflow.money import validate_amount


class TransactionRepository:
    def __init__(self, sessions: sessionmaker[Session]) -> None:
        self.sessions = sessions

    def store(self, transactions: Iterable[Transaction]) -> None:
        records = []
        for transaction in transactions:
            validate_amount(transaction.amount)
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
