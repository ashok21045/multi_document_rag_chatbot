"""
db.py — SQLite database layer.

Tables:
- users(id, username, password_hash, salt, created_at)
- documents(id, user_id, filename, filetype, mode, created_at)
- chunks(id, document_id, user_id, chunk_index, content, created_at)
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "app_data.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            filetype TEXT NOT NULL,      -- json / markdown / pdf
            mode TEXT,                   -- for pdf: 'parsed' or 'raw'
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


# ---------- Document / chunk helpers ----------

def insert_document(user_id: int, filename: str, filetype: str, mode: str | None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO documents (user_id, filename, filetype, mode) VALUES (?, ?, ?, ?)",
        (user_id, filename, filetype, mode),
    )
    doc_id = cur.lastrowid
    conn.commit()
    conn.close()
    return doc_id


def insert_chunks(document_id: int, user_id: int, chunks: list[str]):
    conn = get_conn()
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO chunks (document_id, user_id, chunk_index, content) VALUES (?, ?, ?, ?)",
        [(document_id, user_id, i, c) for i, c in enumerate(chunks)],
    )
    conn.commit()
    conn.close()


def get_documents(user_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM documents WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_chunks_for_document(document_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM chunks WHERE document_id = ? ORDER BY chunk_index ASC",
        (document_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def get_all_chunks_for_user(user_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT chunks.*, documents.filename, documents.filetype
        FROM chunks
        JOIN documents ON chunks.document_id = documents.id
        WHERE chunks.user_id = ?
        ORDER BY chunks.document_id, chunks.chunk_index
        """,
        (user_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def delete_document(document_id: int, user_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM documents WHERE id = ? AND user_id = ?", (document_id, user_id)
    )
    conn.commit()
    conn.close()
