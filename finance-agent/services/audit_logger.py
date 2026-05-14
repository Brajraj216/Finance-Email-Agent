"""
services/audit_logger.py — SQLite audit trail for every agent run.
"""
import sqlite3
import os
from datetime import datetime
from config import DB_PATH


def init_db() -> None:
    """Create the logs directory and email_logs table if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_logs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp    TEXT    NOT NULL,
            invoice_no   TEXT,
            client_name  TEXT,
            days_overdue INTEGER,
            stage        TEXT,
            status       TEXT,
            subject      TEXT,
            body         TEXT,
            retries      INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def log_interaction(record: dict) -> None:
    """Insert one completed agent run into the audit log."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO email_logs
            (timestamp, invoice_no, client_name, days_overdue, stage, status, subject, body, retries)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        record.get("invoice_no", ""),
        record.get("client_name", ""),
        record.get("days_overdue", 0),
        record.get("stage", ""),
        record.get("status", ""),
        record.get("subject", ""),
        record.get("body", ""),
        record.get("retries", 0),
    ))
    conn.commit()
    conn.close()


def fetch_all_logs() -> list[dict]:
    """Return all audit log rows as a list of dicts (for Streamlit)."""
    if not os.path.exists(DB_PATH):
        return []
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM email_logs ORDER BY timestamp DESC")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows
def get_follow_up_count(invoice_no: str) -> int:
    """Return how many emails have been successfully sent for this invoice."""
    if not os.path.exists(DB_PATH):
        return 0
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM email_logs WHERE invoice_no = ? AND status = 'Sent (Dry-Run)'",
        (invoice_no,)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count