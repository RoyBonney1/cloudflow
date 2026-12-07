import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from cloudflow import api

HEADER = "date,description,amount,currency\n"
IMPORT_URL = "/accounts/synthetic-a/transactions/import"


class MemoryRepository:
    def __init__(self):
        self.transactions = []

    def store(self, transactions):
        self.transactions.extend(transactions)

    def list_by_account(self, account_id):
        return [item for item in self.transactions if item.account_id == account_id]


@pytest.fixture
def client(monkeypatch):
    repository = MemoryRepository()

    def missing_configuration():
        raise ValueError("Synthetic missing configuration")

    monkeypatch.setattr(api, "make_engine", missing_configuration)
    monkeypatch.setitem(api.app.dependency_overrides, api.get_repository, lambda: repository)
    with TestClient(api.app) as test_client:
        yield test_client, repository


def upload(client, content, url=IMPORT_URL):
    return client.post(url, files={"file": ("synthetic.csv", content, "text/csv")})


def test_health(client):
    test_client, _ = client
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_successful_import(client):
    test_client, repository = client
    response = upload(test_client, HEADER + "2026-12-01,  Synthetic coffee  ,-3.25, usd\n")

    assert response.status_code == 200
    assert response.json() == {
        "account_id": "synthetic-a",
        "accepted_count": 1,
        "rejected_count": 0,
        "errors": [],
    }
    assert repository.transactions[0].description == "Synthetic coffee"


def test_partial_acceptance(client):
    test_client, repository = client
    response = upload(
        test_client,
        HEADER + "2026-12-01,Synthetic coffee,-3.25,USD\ninvalid,Synthetic private row,1,USD\n",
    )

    assert response.status_code == 200
    assert response.json() == {
        "account_id": "synthetic-a",
        "accepted_count": 1,
        "rejected_count": 1,
        "errors": [{"row_number": 3, "error": "date: expected a valid ISO date (YYYY-MM-DD)"}],
    }
    assert len(repository.transactions) == 1


@pytest.mark.parametrize(
    "content",
    [
        "date,description,currency\n",
        HEADER + '2026-12-01,Synthetic coffee,3.25,USD\n2026-12-02,"unclosed',
        HEADER.encode() + b"\xff",
    ],
)
def test_structurally_invalid_csv(client, content):
    test_client, repository = client
    response = upload(test_client, content)

    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid UTF-8 CSV file or header"}
    assert repository.transactions == []


def test_oversized_upload(client):
    test_client, repository = client
    response = upload(test_client, b"x" * (api.MAX_UPLOAD_BYTES + 1))

    assert response.status_code == 413
    assert repository.transactions == []


def test_monetary_validation_preserves_valid_rows(client):
    test_client, repository = client
    response = upload(
        test_client,
        HEADER
        + "2026-12-01,Synthetic valid,9999999999999999.99,USD\n"
        + "2026-12-01,Synthetic fractional cents,0.001,USD\n"
        + "2026-12-01,Synthetic outside range,10000000000000000.00,USD\n",
    )

    assert response.status_code == 200
    assert response.json()["accepted_count"] == 1
    assert response.json()["rejected_count"] == 2
    assert response.json()["errors"] == [
        {"row_number": 3, "error": "amount: fractional cents are unsupported"},
        {"row_number": 4, "error": "amount: outside the NUMERIC(18, 2) range"},
    ]
    assert len(repository.transactions) == 1


def test_account_specific_retrieval_and_empty_results(client):
    test_client, _ = client
    first = upload(test_client, HEADER + "2026-12-01,Synthetic one,9999999999999999.99,USD\n")
    assert first.status_code == 200
    second = upload(
        test_client,
        HEADER + "2026-12-01,Synthetic two,2.50,USD\n",
        "/accounts/synthetic-b/transactions/import",
    )
    assert second.status_code == 200

    response = test_client.get("/accounts/synthetic-a/transactions")
    assert response.status_code == 200
    transaction, = response.json()
    assert transaction["account_id"] == "synthetic-a"
    assert transaction["description"] == "Synthetic one"
    assert transaction["amount"] == "9999999999999999.99"
    empty = test_client.get("/accounts/synthetic-empty/transactions")
    assert empty.status_code == 200
    assert empty.json() == []


def test_database_failure_and_upload_cleanup(client, monkeypatch):
    test_client, repository = client
    streams = []
    parse = api.parse_csv_stream

    def capture_stream(stream, *args, **kwargs):
        streams.append(stream)
        return parse(stream, *args, **kwargs)

    def fail(*args):
        raise SQLAlchemyError("Sensitive synthetic database details")

    monkeypatch.setattr(api, "parse_csv_stream", capture_stream)
    monkeypatch.setattr(repository, "store", fail)
    monkeypatch.setattr(repository, "list_by_account", fail)
    content = HEADER + "2026-12-01,Synthetic coffee,-3.25,USD\n"
    import_result = upload(test_client, content)
    list_result = test_client.get("/accounts/synthetic-a/transactions")

    for response in (import_result, list_result):
        assert response.status_code == 503
        assert response.json() == {"detail": "Transaction storage is unavailable"}
    stream, = streams
    assert stream.closed


def test_invalid_multipart_field_does_not_echo_input(client):
    test_client, _ = client
    response = test_client.post(IMPORT_URL, files={"file": (None, "Sensitive synthetic text")})

    assert response.status_code == 422
    assert "Sensitive synthetic text" not in response.text
