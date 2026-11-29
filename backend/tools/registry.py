
TOOL_REGISTRY = {}


def register_tool(name, description, function):

    if name in TOOL_REGISTRY:
        raise ValueError(f"Tool already registered: {name}")

    TOOL_REGISTRY[name] = {
        "description": description,
        "function": function
    }


def get_tool(name):

    return TOOL_REGISTRY.get(name)


def list_tools():

    return [
        {
            "name": name,
            "description": details["description"]
        }
        for name, details in TOOL_REGISTRY.items()
    ]
