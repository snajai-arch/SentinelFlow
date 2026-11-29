
class AgentState:

    def __init__(
        self,
        investigation_id,
        input_text,
        allow_external_lookups=False
    ):

        self.investigation_id = investigation_id
        self.input_text = input_text

        # Permission to query external threat-intelligence services.
        # Disabled by default.
        self.allow_external_lookups = allow_external_lookups

        self.iteration = 0
        self.executed_tools = []
        self.evidence = []

        self.is_finished = False
        self.stop_reason = None
        self.completion_status = "running"

    def add_evidence(self, tool_name, result):

        self.evidence.append({
            "tool": tool_name,
            "result": result
        })

    def add_executed_tool(self, tool_name):

        self.executed_tools.append(tool_name)

    def next_iteration(self):

        self.iteration += 1

    def stop(self, reason, status):

        self.is_finished = True
        self.stop_reason = reason
        self.completion_status = status

    def can_continue(self):

        if self.is_finished:
            return False

        from backend.agent.limits import can_continue

        return can_continue(self.iteration)
