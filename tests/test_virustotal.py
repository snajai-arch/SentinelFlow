
import httpx

from backend.tools import virustotal
from backend.config.settings import settings


def test_virustotal_uses_configured_timeout(monkeypatch):
    monkeypatch.setattr(settings, "virustotal_api_key", "test-key")
    monkeypatch.setattr(settings, "tool_timeout_seconds", 15)

    captured = {}

    def fake_get(url, headers, timeout):
        captured["timeout"] = timeout

        return httpx.Response(
            404,
            request=httpx.Request("GET", url)
        )

    monkeypatch.setattr(virustotal.httpx, "get", fake_get)

    result = virustotal.check_url_reputation(
        "https://example.com"
    )

    assert captured["timeout"] == 15
    assert result["status"] == "not_found"
