
from google import genai
from pydantic import ValidationError

from backend.config.settings import settings
from backend.agent.planner import AgentDecision


if not settings.gemini_api_key:
    raise ValueError("Gemini API key is missing")


client = genai.Client(
    api_key=settings.gemini_api_key
)


def ask_gemini(prompt):
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    return response.text


def generate_decision(prompt):
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_json_schema": AgentDecision.model_json_schema()
        }
    )

    if not response.text:
        raise ValueError("Gemini returned an empty decision")

    try:
        decision = AgentDecision.model_validate_json(
            response.text
        )
    except ValidationError as error:
        raise ValueError("Gemini returned an invalid decision") from error

    return decision
