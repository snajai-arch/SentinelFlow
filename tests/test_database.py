
import pytest
from concurrent.futures import ThreadPoolExecutor
from backend.config.settings import settings
from backend.database.models import create_tables
from backend.database.repository import (
    create_investigation,
    save_investigation_result,
    get_saved_investigation,
    get_all_investigations,
    save_conversation_message,
    get_conversation_messages
)


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    database_file = tmp_path / "test_sentinelflow.db"

    monkeypatch.setattr(
        settings,
        "database_path",
        str(database_file)
    )

    create_tables()

    return database_file


def test_create_investigation(test_database):
    investigation_id = create_investigation(
        "Check this suspicious message"
    )

    assert investigation_id is not None

    saved = get_saved_investigation(investigation_id)

    assert saved["input_text"] == "Check this suspicious message"


def test_save_and_retrieve_report(test_database):
    investigation_id = create_investigation("Test message")

    report = {
        "status": "completed",
        "risk_level": "medium",
        "findings": [
            {"type": "suspicious_phrase"}
        ]
}

    evidence = [
        {
            "tool": "text_analyzer",
            "result": {"status": "success"}
        }
    ]

    save_investigation_result(
        investigation_id,
        report,
        evidence
    )

    saved = get_saved_investigation(investigation_id)

    assert saved["status"] == "completed"
    assert saved["report_json"] == report
    assert saved["evidence_json"] == evidence


def test_multiple_investigations_are_separate(test_database):
    first_id = create_investigation("First message")
    second_id = create_investigation("Second message")

    save_investigation_result(
        first_id,
        {"risk_level": "low"},
        []
    )

    save_investigation_result(
        second_id,
        {"risk_level": "high"},
        []
    )

    first = get_saved_investigation(first_id)
    second = get_saved_investigation(second_id)

    assert first["input_text"] == "First message"
    assert second["input_text"] == "Second message"

    assert first["report_json"]["risk_level"] == "low"
    assert second["report_json"]["risk_level"] == "high"


def test_investigation_history(test_database):
    create_investigation("First message")
    create_investigation("Second message")

    history = get_all_investigations()

    assert len(history) == 2


def test_nonexistent_investigation(test_database):
    saved = get_saved_investigation(999999)

    assert saved is None

def test_concurrent_investigation_creation(test_database):

    messages = [
        f"Concurrent message {i}"
        for i in range(10)
    ]

    with ThreadPoolExecutor(max_workers=5) as executor:
        ids = list(executor.map(create_investigation, messages))

    assert len(set(ids)) == 10

    history = get_all_investigations()

    assert len(history) == 10


def test_save_and_retrieve_conversation(test_database):
    investigation_id = create_investigation("Check suspicious email")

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

    messages = get_conversation_messages(investigation_id)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "What did you find?"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "I found a suspicious link."


def test_conversations_are_separate(test_database):
    first_id = create_investigation("First investigation")
    second_id = create_investigation("Second investigation")

    save_conversation_message(
        first_id,
        "user",
        "Question for investigation one"
    )

    save_conversation_message(
        second_id,
        "user",
        "Question for investigation two"
    )

    first_messages = get_conversation_messages(first_id)
    second_messages = get_conversation_messages(second_id)

    assert len(first_messages) == 1
    assert len(second_messages) == 1

    assert first_messages[0]["content"] == "Question for investigation one"
    assert second_messages[0]["content"] == "Question for investigation two"


def test_invalid_conversation_role(test_database):
    investigation_id = create_investigation("Test investigation")

    with pytest.raises(ValueError):
        save_conversation_message(
            investigation_id,
            "admin",
            "Invalid message"
        )

@pytest.mark.parametrize(
    "status",
    ["completed", "partial", "failed"]
)
def test_investigation_status_persistence(test_database, status):
    investigation_id = create_investigation("Test status persistence")

    report = {
        "status": status,
        "risk_level": "medium",
        "findings": []
    }

    save_investigation_result(
        investigation_id,
        report,
        []
    )

    saved = get_saved_investigation(investigation_id)

    assert saved["status"] == status
    assert saved["report_json"]["status"] == status