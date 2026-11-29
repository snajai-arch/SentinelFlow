
import backend.tools.registry as registry
from backend.tools.register import register_default_tools


def test_registers_all_default_tools(monkeypatch):
    monkeypatch.setattr(registry, "TOOL_REGISTRY", {})

    register_default_tools()

    expected_tools = {
        "text_analyzer",
        "url_parser",
        "email_analyzer",
        "domain_inspector",
        "virustotal",
        "urlhaus"
    }

    assert set(registry.TOOL_REGISTRY.keys()) == expected_tools


def test_registration_can_run_twice(monkeypatch):
    monkeypatch.setattr(registry, "TOOL_REGISTRY", {})

    register_default_tools()
    register_default_tools()

    assert len(registry.TOOL_REGISTRY) == 6


def test_partial_registration_is_completed(monkeypatch):
    monkeypatch.setattr(registry, "TOOL_REGISTRY", {})

    registry.register_tool(
        "text_analyzer",
        "Already registered",
        lambda text: {"status": "success"}
    )

    register_default_tools()

    assert len(registry.TOOL_REGISTRY) == 6
    assert registry.get_tool("text_analyzer")["description"] == "Already registered"
    assert registry.get_tool("url_parser") is not None
