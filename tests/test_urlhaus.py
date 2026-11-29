
import httpx

from backend.tools import urlhaus
from backend.config.settings import settings


def test_urlhaus_uses_configured_timeout(monkeypatch):
    monkeypatch.setattr(settings, "urlhaus_auth_key", "test-key")
    monkeypatch.setattr(settings, "tool_timeout_seconds", 15)

    captured = {}

    def fake_post(url, data, headers, timeout):
        captured["timeout"] = timeout

        return httpx.Response(
            200,
            json={"query_status": "no_results"},
            request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(urlhaus.httpx, "post", fake_post)

    result = urlhaus.check_urlhaus("https://example.com")

    assert captured["timeout"] == 15
    assert result["status"] == "not_found"
