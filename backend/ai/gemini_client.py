
import time

from google import genai
from google.genai import errors
from pydantic import ValidationError

from backend.config.settings import settings
from backend.agent.planner import AgentDecision


client = None


def get_client():
    global client

    if not settings.gemini_api_key:
        raise ValueError(
            "Gemini API key is not configured. "
            "Add GEMINI_API_KEY to your .env file."
        )

    if client is None:
        client = genai.Client(
            api_key=settings.gemini_api_key
        )

    return client


def ask_gemini(prompt):
    response = get_client().models.generate_content(
        model=settings.gemini_model,
        contents=prompt
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    return response.text


def generate_decision(prompt):

    delays = [2, 4]

    for attempt in range(3):
        try:
            response = get_client().models.generate_content(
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
                raise ValueError(
                    "Gemini returned an invalid decision"
                ) from error

            return decision

        except errors.APIError as error:

            retryable_statuses = [429, 500, 502, 503, 504]

            if error.code not in retryable_statuses:
                raise

            if attempt == 2:
                raise

            delay = delays[attempt]

            print(
                f"Gemini temporarily unavailable. "
                f"Retrying in {delay} seconds..."
            )

            time.sleep(delay)
