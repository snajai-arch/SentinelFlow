import threading
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import backend.main as main
from backend.config.settings import settings
from backend.database.models import create_tables
from backend.database.repository import (
    create_investigation,
    save_investigation_result,
    save_conversation_message
)


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_file = tmp_path / "test_api.db"

    monkeypatch.setattr(
        settings,
        "database_path",
        str(database_file)
    )

    create_tables()

    return TestClient(main.app)


def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "online"
    assert response.json()["application"] == "SentinelFlow"


def test_empty_investigation_history(client):
    response = client.get("/api/investigations")

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_get_saved_investigation(client):
    investigation_id = create_investigation("Test message")

    report = {"risk_level": "medium"}
    evidence = [{"tool": "text_analyzer"}]

    save_investigation_result(
        investigation_id,
        report,
        evidence
    )

    response = client.get(
        f"/api/investigations/{investigation_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == investigation_id
    assert response.json()["report"] == report
    assert response.json()["evidence"] == evidence


def test_missing_investigation_returns_404(client):
    response = client.get("/api/investigations/999999")

    assert response.status_code == 404


def test_create_investigation_endpoint(client, monkeypatch):
    fake_state = SimpleNamespace(evidence=[])

    monkeypatch.setattr(
        main,
        "run_investigation",
        lambda **kwargs: fake_state
    )

    monkeypatch.setattr(
        main,
        "generate_report",
        lambda state: {
            "status": "completed",
            "risk_level": "low",
            "findings": []
        }
)

    response = client.post(
        "/api/investigations",
        json={
            "input_text": "Check this example message",
            "allow_external_lookups": False
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["report"]["risk_level"] == "low"
    assert data["external_lookups_allowed"] is False
    assert data["investigation_id"] is not None


def test_reject_empty_input(client):
    response = client.post(
        "/api/investigations",
        json={"input_text": ""}
    )

    assert response.status_code == 422


def test_reject_whitespace_only_input(client):
    response = client.post(
        "/api/investigations",
        json={"input_text": "     "}
    )

    assert response.status_code == 400


def test_reject_input_over_maximum_length(client):
    response = client.post(
        "/api/investigations",
        json={"input_text": "A" * 10001}
    )

    assert response.status_code == 422


def test_reject_missing_input_field(client):
    response = client.post(
        "/api/investigations",
        json={}
    )

    assert response.status_code == 422


def test_reject_non_string_input(client):
    response = client.post(
        "/api/investigations",
        json={"input_text": 12345}
    )

    assert response.status_code == 422


def test_reject_invalid_json_shape(client):
    response = client.post(
        "/api/investigations",
        json=["not", "an", "object"]
    )

    assert response.status_code == 422


def test_failed_investigation_is_recorded_safely(client, monkeypatch):

    def simulate_failure(**kwargs):
        raise RuntimeError("Sensitive internal database details")

    monkeypatch.setattr(
        main,
        "run_investigation",
        simulate_failure
    )

    response = client.post(
        "/api/investigations",
        json={
            "input_text": "Test failed investigation",
            "allow_external_lookups": False
        }
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Investigation failed."
    assert "Sensitive internal database details" not in response.text

    history = client.get("/api/investigations").json()

    failed_record = next(
        item for item in history["investigations"]
        if item["input_text"] == "Test failed investigation"
    )

    assert failed_record["status"] == "failed"


def test_get_saved_investigation_includes_conversation(client):
    investigation_id = create_investigation("Check suspicious email")

    save_investigation_result(
        investigation_id,
        {"risk_level": "medium"},
        []
    )

    save_conversation_message(
        investigation_id,
        "user",
        "What did you find?"
    )

    save_conversation_message(
        investigation_id,
        "assistant",
        "I found a suspicious link."
    )

    response = client.get(
        f"/api/investigations/{investigation_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["messages"]) == 2

    assert data["messages"][0]["role"] == "user"
    assert data["messages"][0]["content"] == "What did you find?"

    assert data["messages"][1]["role"] == "assistant"
    assert data["messages"][1]["content"] == "I found a suspicious link."



def test_cancel_running_investigation(client, monkeypatch):
    cancel_event = threading.Event()
    investigation_id = 123

    monkeypatch.setattr(
        main,
        "get_saved_investigation",
        lambda investigation_id: {"status": "running"}
    )

    monkeypatch.setitem(
        main.active_cancellations,
        investigation_id,
        cancel_event
    )

    response = client.post(
        f"/api/investigations/{investigation_id}/cancel"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "cancellation_requested"
    assert cancel_event.is_set() is True

    main.active_cancellations.pop(investigation_id, None)
