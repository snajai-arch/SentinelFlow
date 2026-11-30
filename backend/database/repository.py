
from backend.database.connection import database_connection

import json
from datetime import datetime, timezone



def create_investigation(input_text):

    with database_connection() as connection:

        cursor = connection.execute(
            "INSERT INTO investigations (input_text) VALUES (?)",
            (input_text,)
        )

        investigation_id = cursor.lastrowid

        connection.commit()

        return investigation_id



def get_investigation(investigation_id):

    with database_connection() as connection:

        result = connection.execute(
            "SELECT * FROM investigations WHERE id = ?",
            (investigation_id,)
        ).fetchone()

        return dict(result) if result else None


def get_all_investigations():

    with database_connection() as connection:

        results = connection.execute(
            "SELECT * FROM investigations ORDER BY id DESC"
        ).fetchall()

        return [dict(row) for row in results]


def update_status(investigation_id, status):

    with database_connection() as connection:

        connection.execute(
            "UPDATE investigations SET status = ? WHERE id = ?",
            (status, investigation_id)
        )

        connection.commit()


def save_investigation_result(investigation_id, report, evidence):

    with database_connection() as connection:

        connection.execute(
            """
            UPDATE investigations
            SET report_json = ?,
                evidence_json = ?,
                status = ?,
                completed_at = ?
            WHERE id = ?
            """,
            (
                json.dumps(report),
                json.dumps(evidence),
                report.get("status", "failed"),
                datetime.now(timezone.utc).isoformat(),
                investigation_id
            )
        )

        connection.commit()


def get_saved_investigation(investigation_id):

    with database_connection() as connection:

        result = connection.execute(
            """
            SELECT * FROM investigations
            WHERE id = ?
            """,
            (investigation_id,)
        ).fetchone()

        if result is None:
            return None

        investigation = dict(result)

        if investigation["report_json"]:
            investigation["report_json"] = json.loads(
                investigation["report_json"]
            )

        if investigation["evidence_json"]:
            investigation["evidence_json"] = json.loads(
                investigation["evidence_json"]
            )

        return investigation


def save_conversation_message(investigation_id, role, content):

    if role not in ("user", "assistant"):
        raise ValueError("Invalid conversation role.")

    with database_connection() as connection:

        cursor = connection.execute(
            """
            INSERT INTO conversation_messages
            (investigation_id, role, content)
            VALUES (?, ?, ?)
            """,
            (investigation_id, role, content)
        )

        connection.commit()

        return cursor.lastrowid


def get_conversation_messages(investigation_id):

    with database_connection() as connection:

        results = connection.execute(
            """
            SELECT id, role, content, created_at
            FROM conversation_messages
            WHERE investigation_id = ?
            ORDER BY id ASC
            """,
            (investigation_id,)
        ).fetchall()

        return [dict(row) for row in results]


def clear_conversation_messages(investigation_id):

    with database_connection() as connection:

        connection.execute(
            """
            DELETE FROM conversation_messages
            WHERE investigation_id = ?
            """,
            (investigation_id,)
        )

        connection.commit()


def delete_investigation(investigation_id):

    with database_connection() as connection:

        connection.execute(
            """
            DELETE FROM conversation_messages
            WHERE investigation_id = ?
            """,
            (investigation_id,)
        )

        cursor = connection.execute(
            """
            DELETE FROM investigations
            WHERE id = ?
            """,
            (investigation_id,)
        )

        connection.commit()

        return cursor.rowcount > 0

    
def save_execution_trace(investigation_id, event_type, message):

    if not event_type or not isinstance(event_type, str):
        raise ValueError("Invalid event type.")

    if not message or not isinstance(message, str):
        raise ValueError("Invalid trace message.")

    with database_connection() as connection:

        cursor = connection.execute(
            """
            INSERT INTO execution_traces
            (investigation_id, event_type, message, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                investigation_id,
                event_type,
                message,
                datetime.now(timezone.utc).isoformat()
            )
        )

        connection.commit()

        return cursor.lastrowid


def get_execution_traces(investigation_id):

    with database_connection() as connection:

        results = connection.execute(
            """
            SELECT id, investigation_id, event_type, message, created_at
            FROM execution_traces
            WHERE investigation_id = ?
            ORDER BY id ASC
            """,
            (investigation_id,)
        ).fetchall()

        return [dict(row) for row in results]