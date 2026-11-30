
import pytest

from backend.database.models import create_tables
from backend.database.repository import (
    create_investigation,
    save_execution_trace,
    get_execution_traces,
    delete_investigation
)


@pytest.fixture
def test_database(tmp_path, monkeypatch):

    from backend.config.settings import settings

    database_file = tmp_path / "test_traces.db"

    monkeypatch.setattr(
        settings,
        "database_path",
        str(database_file)
    )

    create_tables()

    return database_file


def test_trace_is_saved(test_database):

    investigation_id = create_investigation("Test message")

    trace_id = save_execution_trace(
        investigation_id,
        "started",
        "Investigation started"
    )

    traces = get_execution_traces(investigation_id)

    assert trace_id > 0
    assert len(traces) == 1
    assert traces[0]["event_type"] == "started"
    assert traces[0]["message"] == "Investigation started"


def test_traces_are_returned_in_order(test_database):

    investigation_id = create_investigation("Test message")

    save_execution_trace(
        investigation_id,
        "started",
        "Investigation started"
    )

    save_execution_trace(
        investigation_id,
        "tool_completed",
        "Text analysis completed"
    )

    traces = get_execution_traces(investigation_id)

    assert len(traces) == 2
    assert traces[0]["event_type"] == "started"
    assert traces[1]["event_type"] == "tool_completed"


def test_traces_are_deleted_with_investigation(test_database):

    investigation_id = create_investigation("Test message")

    save_execution_trace(
        investigation_id,
        "started",
        "Investigation started"
    )

    delete_investigation(investigation_id)

    traces = get_execution_traces(investigation_id)

    assert traces == []


def test_invalid_trace_is_rejected(test_database):

    investigation_id = create_investigation("Test message")

    with pytest.raises(ValueError):

        save_execution_trace(
            investigation_id,
            "",
            "Invalid event"
        )
