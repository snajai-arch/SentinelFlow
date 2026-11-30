
import base64
import ipaddress
from urllib.parse import urlsplit

import httpx

from backend.config.settings import settings


VIRUSTOTAL_URL = "https://www.virustotal.com/api/v3/urls"


def validate_public_url(url):

    if not isinstance(url, str) or not url.strip():
        raise ValueError("A valid URL is required.")

    url = url.strip()

    try:
        parsed = urlsplit(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are allowed.")

        if not parsed.hostname:
            raise ValueError("URL must contain a hostname.")

        if parsed.username or parsed.password:
            raise ValueError("URLs containing credentials are not allowed.")

        # Validate the port if one is provided.
        _ = parsed.port

        hostname = parsed.hostname.rstrip(".").lower()

        # Block local and internal hostnames.
        blocked_suffixes = (
            ".localhost",
            ".local",
            ".internal",
            ".test",
            ".invalid"
        )

        if hostname == "localhost" or hostname.endswith(blocked_suffixes):
            raise ValueError("Private or local hostnames are not allowed.")

        # Check whether the hostname is an IP address.
        try:
            ip = ipaddress.ip_address(hostname)

            if not ip.is_global:
                raise ValueError("Private or non-public IP addresses are not allowed.")

        except ValueError as error:

            # Re-raise our own security validation errors.
            if "not allowed" in str(error):
                raise

            # Otherwise, validate it as a domain name.
            try:
                hostname.encode("idna")
            except UnicodeError:
                raise ValueError("Invalid domain name.")

            if "." not in hostname:
                raise ValueError("A public domain name is required.")

        return url

    except ValueError:
        raise

    except Exception:
        raise ValueError("Invalid URL format.")


def check_url_reputation(url):

    validated_url = validate_public_url(url)

    if not settings.virustotal_api_key:
        raise ValueError("VirusTotal API key is missing.")

    # Generate the SHA-256 identifier for the exact URL.
    url_id = base64.urlsafe_b64encode(
        validated_url.encode("utf-8")
    ).decode("ascii").rstrip("=")

    headers = {
        "x-apikey": settings.virustotal_api_key
    }

    try:

        response = httpx.get(
            f"{VIRUSTOTAL_URL}/{url_id}",
            headers=headers,
            timeout=settings.tool_timeout_seconds
        )

        if response.status_code == 404:
            return {
                "tool": "virustotal",
                "status": "not_found",
                "message": "No existing VirusTotal report was found."
            }

        if response.status_code == 429:
            return {
                "tool": "virustotal",
                "status": "rate_limited",
                "message": "VirusTotal API rate limit reached."
            }

        if response.status_code in (401, 403):
            return {
                "tool": "virustotal",
                "status": "authentication_error",
                "message": "VirusTotal rejected the API credentials or permissions."
            }

        response.raise_for_status()

        data = response.json()["data"]["attributes"]

        stats = data.get("last_analysis_stats", {})

        return {
            "tool": "virustotal",
            "status": "success",
            "hostname": urlsplit(validated_url).hostname,
            "reputation": data.get("reputation", 0),
            "analysis_stats": {
                "malicious": stats.get("malicious", 0),
                "suspicious": stats.get("suspicious", 0),
                "harmless": stats.get("harmless", 0),
                "undetected": stats.get("undetected", 0)
            },
            "last_analysis_date": data.get("last_analysis_date")
        }

    except httpx.TimeoutException:

        return {
            "tool": "virustotal",
            "status": "timeout",
            "message": "VirusTotal request timed out."
        }

    except httpx.HTTPStatusError:

        return {
            "tool": "virustotal",
            "status": "api_error",
            "message": "VirusTotal returned an unsuccessful response."
        }

    except (ValueError, KeyError, TypeError):

        return {
            "tool": "virustotal",
            "status": "invalid_response",
            "message": "VirusTotal returned an unexpected response."
        }

    except httpx.RequestError:

        return {
            "tool": "virustotal",
            "status": "connection_error",
            "message": "Could not connect to VirusTotal."
        }
