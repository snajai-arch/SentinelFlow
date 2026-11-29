
import pytest

from backend.security import audit

@pytest.fixture
def test_database(tmp_path, monkeypatch):
    from backend.config.settings import settings
    from backend.database.models import create_tables

    database_file = tmp_path / "test_sentinelflow.db"

    monkeypatch.setattr(
        settings,
        "database_path",
        str(database_file)
    )

    create_tables()

    return database_file

def test_audit_log_is_saved(test_database):
    audit.log_tool_execution(
        "text_analyzer",
        "success",
        0.25
    )

    from backend.database.connection import get_connection

    connection = get_connection()

    try:
        rows = connection.execute(
            "SELECT * FROM audit_logs"
        ).fetchall()

        assert len(rows) == 1
        assert rows[0]["tool_name"] == "text_analyzer"
        assert rows[0]["status"] == "success"
        assert rows[0]["duration"] == 0.25

    finally:
        connection.close()


def test_audit_connection_closes_on_failure(monkeypatch):
    class FakeConnection:
        closed = False

        def execute(self, *args, **kwargs):
            raise RuntimeError("Database failure")

        def close(self):
            self.closed = True

    fake_connection = FakeConnection()

    monkeypatch.setattr(
        audit,
        "get_connection",
        lambda: fake_connection
    )

    with pytest.raises(RuntimeError):
        audit.log_tool_execution(
            "text_analyzer",
            "success",
            0.25
        )

    assert fake_connection.closed is True
