"""Storage layer: tickets are saved in a SQLite database."""

import os
import sqlite3
from datetime import datetime, timezone

from app.models import Classification, Ticket, TicketCreate

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    description TEXT    NOT NULL,
    category    TEXT    NOT NULL,
    priority    TEXT    NOT NULL,
    suggestion  TEXT    NOT NULL,
    source      TEXT    NOT NULL,
    created_at  TEXT    NOT NULL
);
"""


def get_db_path() -> str:
    return os.getenv("DB_PATH", "tickets.db")


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def _row_to_ticket(row: sqlite3.Row) -> Ticket:
    return Ticket(**dict(row))


def insert_ticket(ticket: TicketCreate, result: Classification) -> Ticket:
    created_at = datetime.now(timezone.utc).isoformat()
    with connect() as conn:
        cursor = conn.execute(
            """INSERT INTO tickets (title, description, category, priority, suggestion, source, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (ticket.title, ticket.description, result.category.value, result.priority.value,
             result.suggestion, result.source, created_at),
        )
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return _row_to_ticket(row)


def list_tickets(category: str | None = None, priority: str | None = None) -> list[Ticket]:
    query = "SELECT * FROM tickets WHERE 1=1"
    params: list[str] = []
    if category:
        query += " AND category = ?"
        params.append(category)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY id DESC"
    with connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_ticket(r) for r in rows]


def get_ticket(ticket_id: int) -> Ticket | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return _row_to_ticket(row) if row else None


def stats() -> dict:
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        by_cat = conn.execute("SELECT category, COUNT(*) FROM tickets GROUP BY category").fetchall()
        by_prio = conn.execute("SELECT priority, COUNT(*) FROM tickets GROUP BY priority").fetchall()
    return {
        "total": total,
        "by_category": {row[0]: row[1] for row in by_cat},
        "by_priority": {row[0]: row[1] for row in by_prio},
    }
