import os

from dotenv import load_dotenv
from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def database_url(*, testing: bool = False) -> URL:
    load_dotenv(override=False)
    prefix = "TEST_DB_" if testing else "DB_"
    required = ("NAME", "USER", "HOST")
    missing = [prefix + key for key in required if not os.getenv(prefix + key)]
    if missing:
        raise ValueError(f"Missing database configuration: {', '.join(missing)}")

    name = os.environ[prefix + "NAME"]
    if testing and (not name.endswith("_test") or name == os.getenv("DB_NAME")):
        raise ValueError("TEST_DB_NAME must identify a separate database ending in _test")

    return URL.create(
        "postgresql+psycopg",
        username=os.environ[prefix + "USER"],
        password=os.getenv(prefix + "PASSWORD"),
        host=os.environ[prefix + "HOST"],
        port=int(os.getenv(prefix + "PORT", "5432")),
        database=name,
    )


def make_engine(*, testing: bool = False) -> Engine:
    return create_engine(database_url(testing=testing), hide_parameters=True)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(engine)
