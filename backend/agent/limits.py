from backend.config.settings import settings


def can_continue(iteration):

    if not isinstance(iteration, int):
        return False

    if iteration < 0:
        return False

    return iteration < settings.agent_max_iterations