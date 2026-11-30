
from backend.database.connection import get_connection


def create_tables():

    connection = get_connection()

    # Main investigations table

    connection.execute("""
        CREATE TABLE IF NOT EXISTS investigations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            input_text TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Check which columns already exist

    cursor = connection.execute(
        "PRAGMA table_info(investigations)"
    )

    existing_columns = {
        row["name"] for row in cursor.fetchall()
    }

    # Add missing columns without deleting existing data

    new_columns = {
        "report_json": "TEXT",
        "evidence_json": "TEXT",
        "completed_at": "TEXT"
    }

    for column, data_type in new_columns.items():

        if column not in existing_columns:

            connection.execute(
                f"ALTER TABLE investigations ADD COLUMN {column} {data_type}"
            )

    # Conversation messages table

    connection.execute("""
        CREATE TABLE IF NOT EXISTS conversation_messages (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            investigation_id INTEGER NOT NULL,

            role TEXT NOT NULL CHECK (
                role IN ('user', 'assistant')
            ),

            content TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (investigation_id)
                REFERENCES investigations(id)
                ON DELETE CASCADE
        )
    """)

    # Index for retrieving messages belonging to an investigation

    connection.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_conversation_investigation
        ON conversation_messages(investigation_id, id)
    """)

        # Execution traces table

    connection.execute("""
        CREATE TABLE IF NOT EXISTS execution_traces (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            investigation_id INTEGER NOT NULL,

            event_type TEXT NOT NULL,

            message TEXT NOT NULL,

            created_at TEXT NOT NULL,

            FOREIGN KEY (investigation_id)
                REFERENCES investigations(id)
                ON DELETE CASCADE
        )
    """)

    # Index for retrieving traces belonging to an investigation

    connection.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_execution_traces_investigation
        ON execution_traces(investigation_id, id)
    """)

    connection.commit()

    connection.close()
