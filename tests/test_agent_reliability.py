
import pytest

from backend.agent.limits import can_continue
from backend.agent.planner import AgentDecision


def test_valid_tool_decision():
    decision = AgentDecision(
        action="call_tool",
        tool_name="text_analyzer",
        arguments={"text": "Check this message"},
        reason="Analyze the supplied text"
    )

    assert decision.action == "call_tool"


def test_valid_finish_decision():
    decision = AgentDecision(
        action="finish",
        reason="Enough evidence collected"
    )

    assert decision.action == "finish"


def test_finish_decision_cannot_have_tool():
    with pytest.raises(ValueError):
        AgentDecision(
            action="finish",
            tool_name="text_analyzer",
            reason="Invalid finish decision"
        )


def test_call_tool_requires_tool_name():
    with pytest.raises(ValueError):
        AgentDecision(
            action="call_tool",
            arguments={"text": "Check this"},
            reason="Missing tool name"
        )


def test_call_tool_requires_exactly_one_argument():
    with pytest.raises(ValueError):
        AgentDecision(
            action="call_tool",
            tool_name="text_analyzer",
            arguments={
                "text": "Check this",
                "url": "https://example.com"
            },
            reason="Too many arguments"
        )


@pytest.mark.parametrize(
    "iteration, expected",
    [
        (0, True),
        (5, True),
        (9, True),
        (10, False),
        (11, False),
        (-1, False),
        ("5", False)
    ]
)
def test_agent_iteration_limit(iteration, expected):
    assert can_continue(iteration) is expected
