from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RowError(BaseModel):
    row_number: int
    error: str


class ImportResult(BaseModel):
    account_id: str
    accepted_count: int
    rejected_count: int
    errors: list[RowError]


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    transaction_id: UUID
    account_id: str
    transaction_date: date
    description: str
    amount: Decimal
    currency: str
    source: str
    category: str | None
    external_id: str | None
