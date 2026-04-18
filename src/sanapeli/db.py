"""Database access for the word database."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "sanapeli.db"
SCHEMA_PATH = Path(__file__).resolve().parent.parent.parent / "schema.sql"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Return a connection to the word database."""
    path = db_path or DB_PATH
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Apply the schema to the database if tables don't exist."""
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        conn.executescript(f.read())


def is_valid_word(conn: sqlite3.Connection, word: str) -> bool:
    """Check whether *word* exists in the database."""
    cur = conn.execute(
        "SELECT 1 FROM word WHERE word = ? COLLATE NOCASE LIMIT 1",
        (word,),
    )
    return cur.fetchone() is not None


def get_word_count(conn: sqlite3.Connection) -> int:
    """Return the total number of words in the database."""
    cur = conn.execute("SELECT COUNT(*) FROM word")
    return cur.fetchone()[0]  # type: ignore[no-any-return]
