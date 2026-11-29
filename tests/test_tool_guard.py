
import pytest

from backend.security.tool_guard import (
    is_tool_allowed,
    validate_tool_arguments,
    execute_safe_tool
)


def test_approved_tool():
    assert is_tool_allowed("text_analyzer") is True


def test_unapproved_tool():
    assert is_tool_allowed("delete_files") is False


def test_valid_arguments():
    assert validate_tool_arguments(
        "text_analyzer",
        {"text": "Check this message"}
    ) is True


def test_missing_arguments():
    assert validate_tool_arguments(
        "text_analyzer",
        {}
    ) is False


def test_extra_arguments():
    assert validate_tool_arguments(
        "text_analyzer",
        {
            "text": "Check this message",
            "command": "invalid"
        }
    ) is False


def test_wrong_argument_type():
    assert validate_tool_arguments(
        "text_analyzer",
        {"text": 123}
    ) is False


@pytest.mark.parametrize("tool_name", [
    "virustotal",
    "urlhaus"
])
def test_external_tools_require_permission(tool_name):

    with pytest.raises(PermissionError):
        execute_safe_tool(
            tool_name,
            {"url": "https://example.com"},
            allow_external_lookups=False
        )


def test_tool_failure_does_not_expose_internal_error(monkeypatch):
    from backend.tools import registry
    from backend.security.tool_guard import execute_safe_tool

    def failing_tool(text):
        raise RuntimeError("Sensitive internal details")

    monkeypatch.setattr(
        registry,
        "TOOL_REGISTRY",
        {
            "text_analyzer": {
                "description": "Test tool",
                "function": failing_tool
            }
        }
    )

    result = execute_safe_tool(
        "text_analyzer",
        {"text": "Test input"}
    )

    assert result["status"] == "error"
    assert result["error"] == "Tool execution failed"
    assert "Sensitive internal details" not in str(result)

def test_audit_failure_does_not_affect_successful_tool(monkeypatch):
    from backend.tools import registry
    from backend.security import tool_guard

    def successful_tool(text):
        return {"message": "Analysis completed"}

    def failing_audit(*args, **kwargs):
        raise RuntimeError("Database unavailable")

    monkeypatch.setattr(
        registry,
        "TOOL_REGISTRY",
        {
            "text_analyzer": {
                "description": "Test tool",
                "function": successful_tool
            }
        }
    )

    monkeypatch.setattr(
        tool_guard,
        "log_tool_execution",
        failing_audit
    )

    result = tool_guard.execute_safe_tool(
        "text_analyzer",
        {"text": "Test input"}
    )

    assert result["status"] == "success"
    assert result["result"]["message"] == "Analysis completed"