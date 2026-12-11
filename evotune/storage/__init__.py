"""Database engine, migrations and transaction scopes."""
import os
from contextlib import contextmanager
from pathlib import Path
from threading import RLock

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def database_url() -> str:
    return os.environ.get("EVOTUNE_DB_URL", "sqlite:///./data/evotune.db")


def make_engine(url: str):
    address = make_url(url)
    options = {}
    if address.get_backend_name() == "sqlite":
        if address.database in (None, "", ":memory:"):
            options["poolclass"] = StaticPool
        elif not address.query.get("uri"):
            Path(address.database).parent.mkdir(parents=True, exist_ok=True)
        options["connect_args"] = {"check_same_thread": False, "timeout": 30}
    engine = create_engine(url, **options)
    if address.get_backend_name() == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
    return engine


class Database:
    def __init__(self, url: str | None = None):
        self.engine = make_engine(url or database_url())
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)
        self.lock = RLock()

    def migrate(self):
        config = Config()
        config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
        with self.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")

    @contextmanager
    def transaction(self):
        # SQLite's in-memory pool also shares a single connection across threads.
        with self.lock, self.sessions.begin() as session:
            yield session
