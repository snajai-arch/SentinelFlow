from datetime import datetime, timezone

from backend.database.connection import get_connection



def log_tool_execution(tool_name, status, duration, error=None):

    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tool_name TEXT NOT NULL,
                status TEXT NOT NULL,
                duration REAL NOT NULL,
                error TEXT,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute(
            """
            INSERT INTO audit_logs (
                tool_name,
                status,
                duration,
                error,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                tool_name,
                status,
                duration,
                error,
                datetime.now(timezone.utc).isoformat()
            )
        )

        connection.commit()

    finally:
        connection.close()
