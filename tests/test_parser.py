import csv
from datetime import date
from decimal import Decimal

import pytest

from cloudflow.parser import parse_csv


def test_parse_valid_csv():
    transactions, errors = parse_csv(
        "tests/data/data.csv",
        "ACC001",
    )

    assert len(errors) == 0


def test_parse_invalid_csv():
    transactions, errors = parse_csv(
        "tests/data/invalid.csv", "ACC001"
    )

    assert len(transactions) == 3
    assert len(errors) == 2
    assert errors[0].row_number == 3
    assert errors[1].row_number == 5
    assert errors[0].row["description"] == "Netflix"
    assert errors[1].row["description"] == "Amazon"
    assert transactions[0].description == "Walmart"
    assert transactions[1].description == "Payroll"
    assert transactions[2].description == "Chipotle"


def test_missing_column():
    with pytest.raises(ValueError, match="Missing required column: amount"):
        parse_csv("tests/data/missing_column.csv", "ACC001")


HEADER = "date,description,amount,currency\n"


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        ("", "CSV header is required"),
        ("date,description,amount,currency,currency\n", "headers must be non-empty and unique"),
        (HEADER + "2026-12-01,Synthetic coffee,1.25,USD,extra\n", "row 2 has more fields"),
    ],
)
def test_parse_structurally_invalid_file(tmp_path, contents, message):
    path = tmp_path / "statement.csv"
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        parse_csv(str(path), "ACC001")


def test_parse_header_only(tmp_path):
    path = tmp_path / "statement.csv"
    path.write_text(HEADER, encoding="utf-8")

    assert parse_csv(str(path), "ACC001") == ([], [])


@pytest.mark.parametrize(
    ("record", "field", "original", "reason"),
    [
        ("2026-12-01,Synthetic coffee,1.25", "currency", None, "missing or blank"),
        ("2026-12-01,Synthetic coffee,,USD", "amount", "", "missing or blank"),
        ("2026-12-01,   ,1.25,USD", "description", "   ", "missing or blank"),
        (" ,Synthetic coffee,1.25,USD", "date", " ", "missing or blank"),
        ("2026-02-30,Synthetic coffee,1.25,USD", "date", "2026-02-30", "ISO date"),
        ("20261201,Synthetic coffee,1.25,USD", "date", "20261201", "ISO date"),
        ("2026-12-01,Synthetic coffee,nope,USD", "amount", "nope", "decimal number"),
        ("2026-12-01,Synthetic coffee,NaN,USD", "amount", "NaN", "finite"),
        ("2026-12-01,Synthetic coffee,Infinity,USD", "amount", "Infinity", "finite"),
        ("2026-12-01,Synthetic coffee,-Infinity,USD", "amount", "-Infinity", "finite"),
        ("2026-12-01,Synthetic coffee,1.25,EUR", "currency", "EUR", "only USD"),
    ],
)
def test_reject_invalid_fields(tmp_path, record, field, original, reason):
    path = tmp_path / "statement.csv"
    path.write_text(HEADER + record + "\n", encoding="utf-8")

    transactions, rejections = parse_csv(str(path), "ACC001")

    assert transactions == []
    rejection, = rejections
    assert rejection.file_name == str(path)
    assert rejection.row_number == 2
    assert rejection.row[field] == original
    assert rejection.error.startswith(f"{field}:")
    assert reason in rejection.error


def test_normalize_transactions_without_deduplication(tmp_path):
    path = tmp_path / "statement.csv"
    path.write_text(
        HEADER
        + "2026-12-01,  Synthetic deposit  ,12.05, usd \n"
        + "2026-12-01,Synthetic purchase,-3.40,USD\n"
        + "2026-12-02,Synthetic adjustment,0.00,USD\n"
        + "2026-12-01,  Synthetic deposit  ,12.05, usd \n",
        encoding="utf-8",
    )

    transactions, rejections = parse_csv(str(path), "ACC001")

    assert rejections == []
    assert [item.amount for item in transactions] == [
        Decimal("12.05"), Decimal("-3.40"), Decimal("0.00"), Decimal("12.05"),
    ]
    assert all(isinstance(item.amount, Decimal) for item in transactions)
    assert all(item.currency == "USD" for item in transactions)
    assert transactions[0].description == "Synthetic deposit"
    assert transactions[0].transaction_date == date(2026, 12, 1)
    assert transactions[0].transaction_id != transactions[-1].transaction_id


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        parse_csv(str(tmp_path / "missing.csv"), "ACC001")


def test_invalid_encoding(tmp_path):
    path = tmp_path / "statement.csv"
    path.write_bytes(HEADER.encode() + b"2026-12-01,\xff,1.25,USD\n")

    with pytest.raises(UnicodeDecodeError):
        parse_csv(str(path), "ACC001")


def test_malformed_csv_after_valid_row(tmp_path):
    path = tmp_path / "statement.csv"
    path.write_text(
        HEADER + '2026-12-01,Synthetic deposit,1.25,USD\n2026-12-02,"unterminated\n',
        encoding="utf-8",
    )

    with pytest.raises(csv.Error, match="unexpected end of data"):
        parse_csv(str(path), "ACC001")
