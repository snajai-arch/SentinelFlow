
import json

from backend.agent.state import AgentState
from backend.agent.planner import build_planner_prompt
from backend.ai.gemini_client import generate_decision

from backend.tools.register import register_default_tools
from backend.tools.registry import list_tools
from backend.tools.url_parser import extract_urls
from backend.tools.virustotal import validate_public_url

from backend.security.tool_guard import execute_safe_tool


EXTERNAL_TOOLS = {
    "virustotal",
    "urlhaus"
}


def run_external_lookups(state, seen_calls):
    """
    Run both external threat-intelligence checks
    for eligible URLs when the user has given permission.
    """

    if not state.allow_external_lookups:
        return

    urls = extract_urls(state.input_text)

    # Remove duplicate URLs while preserving their order.
    urls = list(dict.fromkeys(urls))

    for url in urls:

        # Only query public URLs.
        try:
            validated_url = validate_public_url(url)
        except ValueError:
            continue

        arguments = {"url": validated_url}

        for tool_name in ("virustotal", "urlhaus"):

            call_signature = (
                tool_name,
                json.dumps(arguments, sort_keys=True)
            )

            # Avoid repeating a lookup already attempted by Gemini.
            if call_signature in seen_calls:
                continue

            seen_calls.add(call_signature)

            try:
                result = execute_safe_tool(
                    tool_name,
                    arguments,
                    allow_external_lookups=True
                )

            except Exception as error:
                result = {
                    "tool": tool_name,
                    "status": "error",
                    "error": str(error)
                }

            state.add_executed_tool(tool_name)
            state.add_evidence(tool_name, result)


def run_investigation(
    input_text,
    investigation_id,
    allow_external_lookups=False
):

    if not list_tools():
        register_default_tools()

    state = AgentState(
        investigation_id=investigation_id,
        input_text=input_text,
        allow_external_lookups=allow_external_lookups
    )

    # Remember previously attempted tool calls.
    seen_calls = set()

    while state.can_continue():

        try:
            prompt = build_planner_prompt(
                state,
                list_tools()
            )

            decision = generate_decision(prompt)

        except Exception as error:

            has_successful_evidence = any(
                item["result"].get("status") == "success"
                for item in state.evidence
            )

            status = "partial" if has_successful_evidence else "failed"

            state.stop(
                f"Planner error: {type(error).__name__}",
                status
            )

            break

        if decision.action == "finish":
            state.stop(decision.reason, "completed")
            break

        arguments = decision.arguments.model_dump(
            exclude_none=True
        )

        # Create a unique signature for this tool call.
        call_signature = (
            decision.tool_name,
            json.dumps(arguments, sort_keys=True)
        )

        # Block identical calls.
        if call_signature in seen_calls:

            result = {
                "tool": decision.tool_name,
                "status": "blocked",
                "error": "Duplicate tool call blocked."
            }

        # Block external lookups without user permission.
        elif (
            decision.tool_name in EXTERNAL_TOOLS
            and not state.allow_external_lookups
        ):

            seen_calls.add(call_signature)

            result = {
                "tool": decision.tool_name,
                "status": "blocked",
                "error": "External lookup requires user permission."
            }

        else:
            seen_calls.add(call_signature)

            try:
                result = execute_safe_tool(
                    decision.tool_name,
                    arguments,
                    allow_external_lookups=state.allow_external_lookups
                )

            except Exception as error:
                result = {
                    "tool": decision.tool_name,
                    "status": "error",
                    "error": str(error)
                }

        state.add_executed_tool(decision.tool_name)

        state.add_evidence(
            decision.tool_name,
            result
        )

        state.next_iteration()

    if not state.is_finished:
        state.stop(
            "Maximum iteration limit reached",
            "partial"
        )

    # Run deterministic external lookups after the agent loop.
    run_external_lookups(state, seen_calls)

    return state
