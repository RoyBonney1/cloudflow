from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID


@dataclass
class Transaction:
    transaction_id: UUID
    account_id: str
    transaction_date: date
    description: str
    amount: Decimal
    currency: str
    source: str
    category: str | None = None
    external_id: str | None = None


@dataclass
class RejectedTransaction:
    file_name: str
    row_number: int
    row: dict
    error: str