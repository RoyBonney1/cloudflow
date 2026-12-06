import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from cloudflow.models import RejectedTransaction, Transaction


def parse_csv(
    file_path: str, account_id: str
) -> tuple[list[Transaction], list[RejectedTransaction]]:
    transactions = []
    errors = []
    required_columns = ("date", "description", "amount", "currency")

    with open(file_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file, strict=True)
        headers = reader.fieldnames
        if not headers:
            raise ValueError("CSV header is required")
        for name in required_columns:
            if name not in headers:
                raise ValueError(f"Missing required column: {name}")
        if any(not name.strip() for name in headers) or len(set(headers)) != len(headers):
            raise ValueError("CSV headers must be non-empty and unique")

        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(f"CSV row {row_number} has more fields than the header")

            try:
                values = {}
                for name in required_columns:
                    value = row[name]
                    if value is None or not value.strip():
                        raise ValueError(f"{name}: required value is missing or blank")
                    values[name] = value.strip()

                try:
                    transaction_date = date.fromisoformat(values["date"])
                except ValueError:
                    raise ValueError("date: expected a valid ISO date (YYYY-MM-DD)") from None
                if transaction_date.isoformat() != values["date"]:
                    raise ValueError("date: expected a valid ISO date (YYYY-MM-DD)")

                try:
                    amount = Decimal(values["amount"])
                except InvalidOperation:
                    raise ValueError("amount: expected a decimal number") from None
                if not amount.is_finite():
                    raise ValueError("amount: expected a finite decimal number")

                currency = values["currency"].upper()
                if currency != "USD":
                    raise ValueError("currency: only USD is supported")
            except ValueError as error:
                errors.append(
                    RejectedTransaction(
                        file_name=file_path,
                        row_number=row_number,
                        row=row,
                        error=str(error),
                    )
                )
                continue

            transactions.append(
                Transaction(
                    transaction_id=uuid4(),
                    account_id=account_id,
                    transaction_date=transaction_date,
                    description=values["description"],
                    amount=amount,
                    currency=currency,
                    source="csv",
                )
            )

    return transactions, errors
