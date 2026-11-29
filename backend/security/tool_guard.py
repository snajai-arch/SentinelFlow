
import time
import logging
from backend.config.settings import settings
from backend.security.audit import log_tool_execution
from backend.tools.registry import get_tool

logger = logging.getLogger(__name__)
# Tools that are permitted to execute.
ALLOWED_TOOLS = {
    "text_analyzer",
    "url_parser",
    "email_analyzer",
    "domain_inspector",
    "virustotal",
    "urlhaus"
}


def is_tool_allowed(tool_name):

    if not isinstance(tool_name, str):
        return False

    return tool_name in ALLOWED_TOOLS


# Exact arguments required by each tool.
TOOL_ARGUMENTS = {
    "text_analyzer": {"text"},
    "url_parser": {"text"},
    "email_analyzer": {"raw_email"},
    "domain_inspector": {"url"},
    "virustotal": {"url"},
    "urlhaus": {"url"}
}


def validate_tool_arguments(tool_name, arguments):

    if not is_tool_allowed(tool_name):
        return False

    if not isinstance(arguments, dict):
        return False

    expected_arguments = TOOL_ARGUMENTS[tool_name]

    if set(arguments.keys()) != expected_arguments:
        return False

    for value in arguments.values():

        if not isinstance(value, str):
            return False

        if not value.strip():
            return False

    return True



def execute_safe_tool(tool_name, arguments, allow_external_lookups=False):

    if not is_tool_allowed(tool_name):
        raise PermissionError("Tool is not allowed")

    if tool_name in {"virustotal", "urlhaus"} and not allow_external_lookups:
        raise PermissionError("External lookup requires user permission")

    if not validate_tool_arguments(tool_name, arguments):
        raise ValueError("Invalid tool arguments")

    tool = get_tool(tool_name)

    if tool is None:
        raise RuntimeError("Tool is not registered")

    start_time = time.perf_counter()

    try:


        result = tool["function"](**arguments)

        duration = time.perf_counter() - start_time

        try:
            log_tool_execution(
                tool_name,
                "success",
                duration
            )

        except Exception:
            logger.exception(
                "Audit logging failed for tool: %s",
                tool_name
            )

        return {
            "tool": tool_name,
            "status": "success",
            "result": result
        }


    except TimeoutError:

        duration = time.perf_counter() - start_time

        log_tool_execution(
            tool_name,
            "error",
            duration,
            "Tool execution timed out"
        )

        return {
            "tool": tool_name,
            "status": "error",
            "error": "Tool execution timed out"
        }

    except Exception:

        duration = time.perf_counter() - start_time

        log_tool_execution(
            tool_name,
            "error",
            duration,
            "Tool execution failed"
        )

        return {
            "tool": tool_name,
            "status": "error",
            "error": "Tool execution failed"
        }
    