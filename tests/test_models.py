from datetime import date
from decimal import Decimal
from uuid import uuid4

from cloudflow.models import Transaction


def test_create_transaction():
    transaction = Transaction(
        transaction_id=uuid4(),
        account_id="ACC001",
        transaction_date=date(2026, 12, 5),
        description="Netflix",
        amount=Decimal("-15.49"),
        currency="USD",
        source="csv",
    )
    assert transaction.amount == Decimal("-15.49")
