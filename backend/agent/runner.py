
import json
import logging
from backend.agent.state import AgentState
from backend.agent.planner import build_planner_prompt
from backend.ai.gemini_client import generate_decision

from backend.tools.register import register_default_tools
from backend.tools.registry import list_tools
from backend.tools.url_parser import extract_urls
from backend.tools.virustotal import validate_public_url
from backend.database.repository import save_execution_trace
from backend.security.tool_guard import execute_safe_tool

logger = logging.getLogger(__name__)

EXTERNAL_TOOLS = {
    "virustotal",
    "urlhaus"
}

def record_trace(investigation_id, event_type, message):
    """
    Save an execution event without interrupting the agent
    if trace storage fails.
    """

    try:
        save_execution_trace(
            investigation_id,
            event_type,
            message
        )

    except Exception:
        logger.warning(
            "Execution trace could not be saved "
            "(investigation_id=%s, event_type=%s).",
            investigation_id,
            event_type
        )


def check_cancellation(state, cancel_event):
    if cancel_event and cancel_event.is_set():
        state.stop(
            "Investigation stopped by user.",
            "cancelled"
        )
        record_trace(
            state.investigation_id,
            "investigation_stopped",
            "Investigation stopped by user."
        )
        return True

    return False

def run_external_lookups(state, seen_calls, cancel_event=None):
    """
    Run both external threat-intelligence checks
    for eligible URLs when the user has given permission.
    """

    if not state.allow_external_lookups:

        record_trace(
            state.investigation_id,
            "external_lookup_skipped",
            "External lookups skipped because permission was not granted."
        )

        return

    urls = extract_urls(state.input_text)

    # Remove duplicate URLs while preserving their order.
    urls = list(dict.fromkeys(urls))

    for url in urls:

        if check_cancellation(state, cancel_event):
            return

        # Only query public URLs.
        try:
            validated_url = validate_public_url(url)
        except ValueError:
            continue

        arguments = {"url": validated_url}

        for tool_name in ("virustotal", "urlhaus"):

            if check_cancellation(state, cancel_event):
                return

            call_signature = (
                tool_name,
                json.dumps(arguments, sort_keys=True)
            )

            # Avoid repeating a lookup already attempted by Gemini.
            if call_signature in seen_calls:
                continue

            seen_calls.add(call_signature)

            record_trace(
                state.investigation_id,
                "external_lookup_started",
                f"Starting external lookup: {tool_name}."
            )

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

            event_type = (
                "external_lookup_completed"
                if result.get("status") == "success"
                else "external_lookup_failed"
            )

            record_trace(
                state.investigation_id,
                event_type,
                f"External lookup {tool_name}: "
                f"{result.get('status', 'unknown')}."
            )

            state.add_executed_tool(tool_name)
            state.add_evidence(tool_name, result)


def run_investigation(
    input_text,
    investigation_id,
    allow_external_lookups=False,
    cancel_event=None
):

    if not list_tools():
        register_default_tools()

    state = AgentState(
        investigation_id=investigation_id,
        input_text=input_text,
        allow_external_lookups=allow_external_lookups
    )

    record_trace(
        investigation_id,
        "investigation_started",
        "Investigation started."
    )

    # Remember previously attempted tool calls.
    seen_calls = set()

    while state.can_continue():

        if check_cancellation(state, cancel_event):
            break

        try:
            prompt = build_planner_prompt(
                state,
                list_tools()
            )

            decision = generate_decision(prompt)

        except Exception as error:

            import logging
            logging.exception(
                "Planner failed during investigation %s", investigation_id
            )

            has_successful_evidence = any(
                item["result"].get("status") == "success"
                for item in state.evidence
            )

            status = "partial" if has_successful_evidence else "failed"

            state.stop(
                f"Planner error: {type(error).__name__}",
                status
            )

            record_trace(
                investigation_id,
                "investigation_failed",
                f"Planner failed. Investigation status: {status}."
            )

            break

        if check_cancellation(state, cancel_event):
            break

        if decision.action == "finish":

            state.stop(decision.reason, "completed")

            record_trace(
                investigation_id,
                "investigation_completed",
                "Agent completed its investigation."
            )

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

            record_trace(
                investigation_id,
                "tool_started",
                f"Executing tool: {decision.tool_name}."
            )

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

            event_type = (
                "tool_completed"
                if result.get("status") == "success"
                else "tool_failed"
            )

            record_trace(
                investigation_id,
                event_type,
                f"Tool {decision.tool_name}: {result.get('status', 'unknown')}."
            )

        state.add_executed_tool(decision.tool_name)

        if result.get("status") == "blocked":

            record_trace(
                investigation_id,
                "tool_blocked",
                f"Tool {decision.tool_name} was blocked: "
                f"{result.get('error', 'Policy restriction')}."
            )

        state.add_evidence(
            decision.tool_name,
            result
        )

        state.next_iteration()

    if not state.is_finished:
        if not check_cancellation(state, cancel_event):
            state.stop(
                "Maximum iteration limit reached",
                "partial"
            )

            record_trace(
                investigation_id,
                "iteration_limit_reached",
                "Maximum agent iteration limit reached."
            )


    # Run deterministic external lookups after the agent loop.
    run_external_lookups(state, seen_calls, cancel_event)

    record_trace(
        investigation_id,
        "investigation_finished",
        f"Investigation finished with status: {state.completion_status}."
    )

    return state
