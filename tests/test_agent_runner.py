
import backend.agent.runner as runner
import threading
from backend.agent.planner import AgentDecision
from backend.config.settings import settings


def make_tool_decision(text):
    return AgentDecision(
        action="call_tool",
        tool_name="text_analyzer",
        arguments={"text": text},
        reason="Analyze the supplied text"
    )


def make_finish_decision():
    return AgentDecision(
        action="finish",
        reason="Investigation completed"
    )


def prepare_runner(monkeypatch):
    monkeypatch.setattr(
        runner,
        "list_tools",
        lambda: [
            {
                "name": "text_analyzer",
                "description": "Analyzes text"
            }
        ]
    )


def test_runner_executes_tool_and_finishes(monkeypatch):
    prepare_runner(monkeypatch)

    decisions = [
        make_tool_decision("Check this message"),
        make_finish_decision()
    ]

    monkeypatch.setattr(
        runner,
        "generate_decision",
        lambda prompt: decisions.pop(0)
    )

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        lambda *args, **kwargs: {
            "tool": "text_analyzer",
            "status": "success",
            "result": {"findings": []}
        }
    )

    state = runner.run_investigation(
        "Check this message",
        investigation_id=1
    )

    assert state.is_finished is True
    assert state.iteration == 1
    assert len(state.evidence) == 1
    assert state.completion_status == "completed"


def test_runner_blocks_duplicate_calls(monkeypatch):
    prepare_runner(monkeypatch)

    decisions = [
        make_tool_decision("Same message"),
        make_tool_decision("Same message"),
        make_finish_decision()
    ]

    monkeypatch.setattr(
        runner,
        "generate_decision",
        lambda prompt: decisions.pop(0)
    )

    execution_count = 0

    def fake_execute(*args, **kwargs):
        nonlocal execution_count
        execution_count += 1
        return {"tool": "text_analyzer", "status": "success"}

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        fake_execute
    )

    state = runner.run_investigation(
        "Same message",
        investigation_id=2
    )

    assert execution_count == 1
    assert state.iteration == 2
    assert state.evidence[1]["result"]["status"] == "blocked"


def test_runner_blocks_external_lookup_without_permission(monkeypatch):
    prepare_runner(monkeypatch)

    external_decision = AgentDecision(
        action="call_tool",
        tool_name="virustotal",
        arguments={"url": "https://example.com"},
        reason="Check URL reputation"
    )

    decisions = [
        external_decision,
        make_finish_decision()
    ]

    monkeypatch.setattr(
        runner,
        "generate_decision",
        lambda prompt: decisions.pop(0)
    )

    def unexpected_execution(*args, **kwargs):
        raise AssertionError("External tool should not execute")

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        unexpected_execution
    )

    state = runner.run_investigation(
        "Check https://example.com",
        investigation_id=3,
        allow_external_lookups=False
    )

    assert state.iteration == 1
    assert state.evidence[0]["result"]["status"] == "blocked"


def test_runner_stops_at_iteration_limit(monkeypatch):
    prepare_runner(monkeypatch)

    monkeypatch.setattr(settings, "agent_max_iterations", 2)

    decisions = [
        make_tool_decision("First message"),
        make_tool_decision("Second message")
    ]

    monkeypatch.setattr(
        runner,
        "generate_decision",
        lambda prompt: decisions.pop(0)
    )

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        lambda *args, **kwargs: {
            "tool": "text_analyzer",
            "status": "success"
        }
    )

    state = runner.run_investigation(
        "Test iteration limit",
        investigation_id=4
    )

    assert state.iteration == 2
    assert state.is_finished is True
    assert state.stop_reason == "Maximum iteration limit reached"
    assert state.completion_status == "partial"


def test_runner_handles_gemini_failure(monkeypatch):
    prepare_runner(monkeypatch)

    def simulate_gemini_failure(prompt):
        raise RuntimeError("Simulated Gemini failure")

    monkeypatch.setattr(
        runner,
        "generate_decision",
        simulate_gemini_failure
    )

    state = runner.run_investigation(
        "Test failure recovery",
        investigation_id=5
    )

    assert state.is_finished is True
    assert state.iteration == 0
    assert state.stop_reason == "Planner error: RuntimeError"
    assert state.evidence == []



def test_external_lookup_allowed_only_with_consent(monkeypatch):
    prepare_runner(monkeypatch)

    external_decision = AgentDecision(
        action="call_tool",
        tool_name="virustotal",
        arguments={"url": "https://example.com"},
        reason="Check URL reputation"
    )

    decisions = [
        external_decision,
        make_finish_decision()
    ]

    monkeypatch.setattr(
        runner,
        "generate_decision",
        lambda prompt: decisions.pop(0)
    )

    executed = []

    def fake_execute(tool_name, arguments, **kwargs):
        executed.append(
            (tool_name, kwargs.get("allow_external_lookups"))
        )
        return {"tool": tool_name, "status": "success"}

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        fake_execute
    )

    state = runner.run_investigation(
        "Check https://example.com",
        investigation_id=6,
        allow_external_lookups=True
    )

    assert executed == [
        ("virustotal", True),
        ("urlhaus", True)
    ]

    assert state.completion_status == "completed"


def test_runner_marks_gemini_failure_after_evidence_as_partial(monkeypatch):
    prepare_runner(monkeypatch)

    call_count = 0

    def simulate_gemini_failure(prompt):
        nonlocal call_count
        call_count += 1

        if call_count == 1:
            return make_tool_decision("Check this message")

        raise RuntimeError("Simulated Gemini failure")

    monkeypatch.setattr(
        runner,
        "generate_decision",
        simulate_gemini_failure
    )

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        lambda *args, **kwargs: {
            "tool": "text_analyzer",
            "status": "success",
            "result": {"findings": []}
        }
    )

    state = runner.run_investigation(
        "Check this message",
        investigation_id=7
    )

    assert state.is_finished is True
    assert state.iteration == 1
    assert len(state.evidence) == 1
    assert state.completion_status == "partial"


def test_external_lookups_never_run_when_disabled(monkeypatch):
    prepare_runner(monkeypatch)

    monkeypatch.setattr(
        runner,
        "generate_decision",
        lambda prompt: make_finish_decision()
    )

    executed = []

    def fake_execute(tool_name, arguments, **kwargs):
        executed.append(tool_name)
        return {"tool": tool_name, "status": "success"}

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        fake_execute
    )

    state = runner.run_investigation(
        "Check https://example.com",
        investigation_id=8,
        allow_external_lookups=False
    )

    assert executed == []
    assert state.completion_status == "completed"


def test_external_lookups_skip_reserved_ip_addresses(monkeypatch):
    prepare_runner(monkeypatch)

    monkeypatch.setattr(
        runner,
        "generate_decision",
        lambda prompt: make_finish_decision()
    )

    executed = []

    def fake_execute(tool_name, arguments, **kwargs):
        executed.append(tool_name)
        return {"tool": tool_name, "status": "success"}

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        fake_execute
    )

    state = runner.run_investigation(
        "Check https://192.0.2.1/login",
        investigation_id=9,
        allow_external_lookups=True
    )

    assert executed == []
    assert state.completion_status == "completed"



def test_runner_stops_when_cancelled_before_start(monkeypatch):
    import threading
    import backend.agent.runner as runner

    prepare_runner(monkeypatch)

    cancel_event = threading.Event()
    cancel_event.set()

    execution_count = 0

    def fake_execute(*args, **kwargs):
        nonlocal execution_count
        execution_count += 1
        return {"tool": "text_analyzer", "status": "success"}

    monkeypatch.setattr(
        runner,
        "execute_safe_tool",
        fake_execute
    )

    state = runner.run_investigation(
        "Check this suspicious message",
        investigation_id=99,
        cancel_event=cancel_event
    )

    assert state.is_finished is True
    assert state.completion_status == "cancelled"
    assert execution_count == 0
