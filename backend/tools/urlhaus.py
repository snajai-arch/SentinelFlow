
import httpx

from backend.config.settings import settings
from backend.tools.virustotal import validate_public_url


URLHAUS_URL = "https://urlhaus-api.abuse.ch/v1/url/"


def check_urlhaus(url):

    validated_url = validate_public_url(url)

    if not settings.urlhaus_auth_key:
        raise ValueError("URLhaus Auth-Key is missing.")

    headers = {
        "Auth-Key": settings.urlhaus_auth_key
    }

    try:

        response = httpx.post(
            URLHAUS_URL,
            data={"url": validated_url},
            headers=headers,
            timeout=settings.tool_timeout_seconds
        )

        if response.status_code == 429:
            return {
                "tool": "urlhaus",
                "status": "rate_limited"
            }

        if response.status_code in (401, 403):
            return {
                "tool": "urlhaus",
                "status": "authentication_error"
            }

        response.raise_for_status()

        data = response.json()

        query_status = data.get("query_status")

        if query_status == "no_results":
            return {
                "tool": "urlhaus",
                "status": "not_found",
                "message": "URL was not found in the URLhaus database."
            }

        if query_status == "ok":
            return {
                "tool": "urlhaus",
                "status": "listed",
                "hostname": data.get("host"),
                "url_status": data.get("url_status"),
                "threat": data.get("threat"),
                "date_added": data.get("date_added"),
                "tags": data.get("tags", []),
                "reference": data.get("urlhaus_reference")
            }

        return {
            "tool": "urlhaus",
            "status": "unexpected_response"
        }

    except httpx.TimeoutException:
        return {
            "tool": "urlhaus",
            "status": "timeout"
        }

    except httpx.HTTPStatusError:
        return {
            "tool": "urlhaus",
            "status": "api_error"
        }

    except httpx.RequestError:
        return {
            "tool": "urlhaus",
            "status": "connection_error"
        }

    except (ValueError, KeyError, TypeError):
        return {
            "tool": "urlhaus",
            "status": "invalid_response"
        }
