
import pytest

from backend.database.models import create_tables
from backend.database.repository import (
    create_investigation,
    get_execution_traces
)
from backend.agent.planner import AgentDecision
from backend.agent.runner import run_investigation


@pytest.fixture
def test_database(tmp_path, monkeypatch):

    from backend.config.settings import settings

    database_file = tmp_path / "runner_traces.db"

    monkeypatch.setattr(
        settings,
        "database_path",
        str(database_file)
    )

    create_tables()

    return database_file


def test_runner_records_investigation_trace_sequence(
    test_database,
    monkeypatch
):

    from backend.agent import runner

    investigation_id = create_investigation(
        "Analyze this suspicious message"
    )

    decisions = [
        AgentDecision(
            action="call_tool",
            tool_name="text_analyzer",
            arguments={"text": "Analyze this suspicious message"},
            reason="Analyze the supplied text"
        ),
        AgentDecision(
            action="finish",
            reason="Enough evidence collected"
        )
    ]

    def fake_generate_decision(prompt):

        return decisions.pop(0)

    def fake_execute_safe_tool(
        tool_name,
        arguments,
        allow_external_lookups=False
    ):

        return {
            "tool": tool_name,
            "status": "success",
            "result": "Test analysis completed"
        }

    monkeypatch.setattr(
        runner,
        "generate_decision",
        fake_generate_decision
    )

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        fake_execute_safe_tool
    )

    run_investigation(
        "Analyze this suspicious message",
        investigation_id,
        allow_external_lookups=False
    )

    traces = get_execution_traces(investigation_id)

    event_types = [
        trace["event_type"]
        for trace in traces
    ]

    assert event_types == [
        "investigation_started",
        "tool_started",
        "tool_completed",
        "investigation_completed",
        "external_lookup_skipped",
        "investigation_finished"
    ]
