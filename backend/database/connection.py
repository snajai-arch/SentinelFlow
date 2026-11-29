
import sqlite3
from pathlib import Path
from contextlib import contextmanager
from backend.config.settings import settings


def get_connection():

    database_path = Path(settings.database_path)

    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        database_path,
        timeout=15.0
    )

    connection.execute("PRAGMA foreign_keys = ON")

    connection.row_factory = sqlite3.Row

    return connection

@contextmanager
def database_connection():

    connection = get_connection()

    try:
        yield connection

    finally:
        connection.close()
