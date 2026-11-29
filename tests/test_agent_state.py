
from backend.agent.state import AgentState

def test_initial_state():
    state = AgentState(
        investigation_id=1,
        input_text="Check this suspicious message"
    )

    assert state.investigation_id == 1
    assert state.input_text == "Check this suspicious message"
    assert state.iteration == 0
    assert state.evidence == []
    assert state.executed_tools == []
    assert state.is_finished is False
    assert state.completion_status == "running"


def test_add_evidence():
    state = AgentState(1, "Test message")

    state.add_evidence(
        "text_analyzer",
        {"status": "success", "findings": []}
    )

    assert len(state.evidence) == 1
    assert state.evidence[0]["tool"] == "text_analyzer"


def test_add_executed_tool():
    state = AgentState(1, "Test message")

    state.add_executed_tool("text_analyzer")

    assert "text_analyzer" in state.executed_tools


def test_next_iteration():
    state = AgentState(1, "Test message")

    state.next_iteration()
    state.next_iteration()

    assert state.iteration == 2


def test_stop_agent():
    state = AgentState(1, "Test message")

    state.stop("Investigation completed", "completed")

    assert state.is_finished is True
    assert state.stop_reason == "Investigation completed"
    assert state.completion_status == "completed"
    assert state.can_continue() is False


def test_agent_can_continue_initially():
    state = AgentState(1, "Test message")

    assert state.can_continue() is True

def test_stop_agent_partial():
    state = AgentState(1, "Test message")

    state.stop("Maximum iteration limit reached", "partial")

    assert state.is_finished is True
    assert state.completion_status == "partial"


def test_stop_agent_failed():
    state = AgentState(1, "Test message")

    state.stop("Planner error: ValueError", "failed")

    assert state.is_finished is True
    assert state.completion_status == "failed"