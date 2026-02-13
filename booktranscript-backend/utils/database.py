"""
SQLite database module – replaces Supabase for local development.

Provides:
  - get_db()      → returns a sqlite3.Connection (singleton)
  - init_db()     → creates all tables if they don't exist
  - Helper functions mirroring Supabase query patterns
"""

import json
import sqlite3
import uuid
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from configs import settings

_DB_PATH = Path(settings.STORAGE_DIR) / "local.db"
_conn: Optional[sqlite3.Connection] = None


# ──────────────────────────────────────────────
#  Connection
# ──────────────────────────────────────────────

def get_db() -> sqlite3.Connection:
    """Return a module-level singleton connection (thread-safe WAL mode)."""
    global _conn
    if _conn is not None:
        return _conn
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    _conn = sqlite3.connect(str(_DB_PATH), check_same_thread=False)
    _conn.row_factory = sqlite3.Row          # dict-like access
    _conn.execute("PRAGMA journal_mode=WAL")
    _conn.execute("PRAGMA foreign_keys=ON")
    init_db(_conn)
    return _conn


def init_db(conn: Optional[sqlite3.Connection] = None) -> None:
    """Create tables + indexes (idempotent)."""
    c = conn or get_db()
    c.executescript(_SCHEMA_SQL)
    c.commit()


# ──────────────────────────────────────────────
#  Schema
# ──────────────────────────────────────────────

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS books (
    id              TEXT PRIMARY KEY DEFAULT '',
    user_id         TEXT,
    title           TEXT,
    status          TEXT DEFAULT 'processing',
    source_sha256   TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(user_id, source_sha256)
);

CREATE TABLE IF NOT EXISTS files (
    id              TEXT PRIMARY KEY DEFAULT '',
    book_id         TEXT NOT NULL REFERENCES books(id),
    storage_path    TEXT,
    kind            TEXT DEFAULT 'pdf',
    pages           INTEGER,
    has_drm         INTEGER DEFAULT 0,
    sha256          TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chunks (
    id              TEXT PRIMARY KEY DEFAULT '',
    book_id         TEXT NOT NULL REFERENCES books(id),
    chunk_index     INTEGER,
    page_start      INTEGER,
    page_end        INTEGER,
    text            TEXT,
    token_count     INTEGER,
    embedding       TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS summaries (
    id              TEXT PRIMARY KEY DEFAULT '',
    book_id         TEXT NOT NULL REFERENCES books(id),
    kind            TEXT,
    content         TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS jobs (
    job_id          TEXT PRIMARY KEY,
    book_id         TEXT,
    type            TEXT,
    status          TEXT,
    progress        INTEGER DEFAULT 0,
    message         TEXT,
    error           TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS activities (
    id              TEXT PRIMARY KEY DEFAULT '',
    user_id         TEXT,
    action          TEXT,
    target          TEXT,
    details         TEXT,
    status          TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS subscriptions (
    id              TEXT PRIMARY KEY DEFAULT '',
    user_id         TEXT,
    plan            TEXT DEFAULT 'free',
    expires_at      TEXT,
    started_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS answer_cache (
    id              TEXT PRIMARY KEY DEFAULT '',
    book_id         TEXT REFERENCES books(id),
    query_hash      TEXT,
    answer          TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_books_user      ON books(user_id);
CREATE INDEX IF NOT EXISTS idx_files_book      ON files(book_id);
CREATE INDEX IF NOT EXISTS idx_chunks_book     ON chunks(book_id);
CREATE INDEX IF NOT EXISTS idx_summaries_book  ON summaries(book_id);
CREATE INDEX IF NOT EXISTS idx_jobs_book       ON jobs(book_id);
CREATE INDEX IF NOT EXISTS idx_activities_user ON activities(user_id);
CREATE INDEX IF NOT EXISTS idx_cache_book_hash ON answer_cache(book_id, query_hash);
"""


# ──────────────────────────────────────────────
#  Generic helpers
# ──────────────────────────────────────────────

def _new_id() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return dict(row)


def _rows_to_list(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    return [dict(r) for r in rows]


def _json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


def _json_loads(text: Optional[str]) -> Any:
    if text is None:
        return None
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


# ──────────────────────────────────────────────
#  Books
# ──────────────────────────────────────────────

def upsert_book(user_id: Optional[str], title: Optional[str], source_sha256: Optional[str]) -> Optional[str]:
    """INSERT OR REPLACE book, return book id."""
    db = get_db()
    # Check if exists
    row = db.execute(
        "SELECT id FROM books WHERE user_id = ? AND source_sha256 = ?",
        (user_id, source_sha256),
    ).fetchone()
    if row:
        db.execute(
            "UPDATE books SET title = ?, status = 'processing' WHERE id = ?",
            (title, row["id"]),
        )
        db.commit()
        return row["id"]
    book_id = _new_id()
    db.execute(
        "INSERT INTO books (id, user_id, title, status, source_sha256, created_at) VALUES (?, ?, ?, 'processing', ?, ?)",
        (book_id, user_id, title, source_sha256, _now()),
    )
    db.commit()
    return book_id


def update_book_status(book_id: str, status: str) -> None:
    db = get_db()
    db.execute("UPDATE books SET status = ? WHERE id = ?", (status, book_id))
    db.commit()


def get_book(book_id: str) -> Optional[Dict[str, Any]]:
    row = get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    return _row_to_dict(row)


def list_books(user_id: str, q: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    db = get_db()
    sql = "SELECT id, title, status, created_at FROM books WHERE user_id = ?"
    params: list = [user_id]
    if q:
        sql += " AND title LIKE ?"
        params.append(f"%{q}%")
    sql += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params += [limit, offset]
    return _rows_to_list(db.execute(sql, params).fetchall())


# ──────────────────────────────────────────────
#  Files
# ──────────────────────────────────────────────

def insert_file(book_id: str, storage_path: str, pages: int, sha256: Optional[str]) -> str:
    fid = _new_id()
    db = get_db()
    db.execute(
        "INSERT INTO files (id, book_id, storage_path, kind, pages, has_drm, sha256, created_at) VALUES (?, ?, ?, 'pdf', ?, 0, ?, ?)",
        (fid, book_id, storage_path, pages, sha256, _now()),
    )
    db.commit()
    return fid


def get_latest_file(book_id: str) -> Optional[Dict[str, Any]]:
    row = get_db().execute(
        "SELECT * FROM files WHERE book_id = ? ORDER BY created_at DESC LIMIT 1",
        (book_id,),
    ).fetchone()
    return _row_to_dict(row)


def get_files_for_books(book_ids: List[str]) -> List[Dict[str, Any]]:
    if not book_ids:
        return []
    placeholders = ",".join("?" for _ in book_ids)
    return _rows_to_list(
        get_db().execute(
            f"SELECT book_id, pages, created_at FROM files WHERE book_id IN ({placeholders}) ORDER BY created_at DESC",
            book_ids,
        ).fetchall()
    )


# ──────────────────────────────────────────────
#  Chunks
# ──────────────────────────────────────────────

def insert_chunks(book_id: str, chunks: List[Dict[str, Any]], batch_size: int = 200) -> None:
    db = get_db()
    rows = []
    for i, ch in enumerate(chunks):
        text = ch.get("text") or ""
        pg = ch.get("page_number")
        rows.append((
            _new_id(),
            book_id,
            pg if isinstance(pg, int) else i + 1,
            pg if isinstance(pg, int) else None,
            pg if isinstance(pg, int) else None,
            text,
            len(text.split()),
            None,  # embedding
            _now(),
        ))
    for i in range(0, len(rows), batch_size):
        batch = rows[i: i + batch_size]
        db.executemany(
            "INSERT INTO chunks (id, book_id, chunk_index, page_start, page_end, text, token_count, embedding, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            batch,
        )
    db.commit()


def count_chunks_for_books(book_ids: List[str]) -> Dict[str, int]:
    if not book_ids:
        return {}
    placeholders = ",".join("?" for _ in book_ids)
    rows = get_db().execute(
        f"SELECT book_id, COUNT(*) as cnt FROM chunks WHERE book_id IN ({placeholders}) GROUP BY book_id",
        book_ids,
    ).fetchall()
    return {r["book_id"]: r["cnt"] for r in rows}


def get_chunks(book_id: str, limit: int = 2000, order_asc: bool = True) -> List[Dict[str, Any]]:
    direction = "ASC" if order_asc else "DESC"
    return _rows_to_list(
        get_db().execute(
            f"SELECT * FROM chunks WHERE book_id = ? ORDER BY chunk_index {direction} LIMIT ?",
            (book_id, limit),
        ).fetchall()
    )


def get_chunks_by_indexes(book_id: str, indexes: List[int], limit: int = 2000) -> List[Dict[str, Any]]:
    if not indexes:
        return []
    placeholders = ",".join("?" for _ in indexes)
    return _rows_to_list(
        get_db().execute(
            f"SELECT id, chunk_index, page_start, text FROM chunks WHERE book_id = ? AND chunk_index IN ({placeholders}) LIMIT ?",
            [book_id] + indexes + [limit],
        ).fetchall()
    )


def search_chunks_text(book_id: str, query: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    Simple text-based search replacing Supabase RPC search_chunks (pgvector).
    Uses SQLite LIKE for keyword matching. For better results,
    you could upgrade to FTS5 later.
    """
    db = get_db()
    words = [w.strip() for w in query.split() if w.strip()]
    if not words:
        return []

    # Score each chunk by how many query words it contains
    all_chunks = _rows_to_list(
        db.execute(
            "SELECT id, chunk_index, page_start, text FROM chunks WHERE book_id = ?",
            (book_id,),
        ).fetchall()
    )

    scored = []
    lower_words = [w.lower() for w in words]
    for ch in all_chunks:
        txt_lower = (ch.get("text") or "").lower()
        score = sum(1 for w in lower_words if w in txt_lower)
        if score > 0:
            scored.append((score, ch))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [ch for _, ch in scored[:limit]]


# ──────────────────────────────────────────────
#  Summaries
# ──────────────────────────────────────────────

def insert_summary(book_id: str, kind: str, content: Any) -> str:
    sid = _new_id()
    db = get_db()
    db.execute(
        "INSERT INTO summaries (id, book_id, kind, content, created_at) VALUES (?, ?, ?, ?, ?)",
        (sid, book_id, kind, _json_dumps(content), _now()),
    )
    db.commit()
    return sid


def get_summary(book_id: str, kind: str) -> Optional[Dict[str, Any]]:
    row = get_db().execute(
        "SELECT * FROM summaries WHERE book_id = ? AND kind = ? ORDER BY created_at DESC LIMIT 1",
        (book_id, kind),
    ).fetchone()
    if row is None:
        return None
    d = _row_to_dict(row)
    d["content"] = _json_loads(d.get("content"))
    return d


def get_summaries_by_kinds(book_id: str, kinds: List[str]) -> List[Dict[str, Any]]:
    if not kinds:
        return []
    placeholders = ",".join("?" for _ in kinds)
    rows = _rows_to_list(
        get_db().execute(
            f"SELECT * FROM summaries WHERE book_id = ? AND kind IN ({placeholders}) ORDER BY created_at DESC LIMIT 1",
            [book_id] + kinds,
        ).fetchall()
    )
    for r in rows:
        r["content"] = _json_loads(r.get("content"))
    return rows


def has_summary_for_books(book_ids: List[str], kind: str = "summary") -> set:
    if not book_ids:
        return set()
    placeholders = ",".join("?" for _ in book_ids)
    rows = get_db().execute(
        f"SELECT DISTINCT book_id FROM summaries WHERE book_id IN ({placeholders}) AND kind = ?",
        book_ids + [kind],
    ).fetchall()
    return {r["book_id"] for r in rows}


# ──────────────────────────────────────────────
#  Jobs
# ──────────────────────────────────────────────

def upsert_job(
    job_id: str,
    book_id: str,
    type_: str,
    status: str,
    progress: int,
    message: str,
    error: Optional[str] = None,
) -> None:
    db = get_db()
    now = _now()
    db.execute(
        """INSERT INTO jobs (job_id, book_id, type, status, progress, message, error, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(job_id) DO UPDATE SET
             status = excluded.status,
             progress = excluded.progress,
             message = excluded.message,
             error = excluded.error,
             updated_at = excluded.updated_at""",
        (job_id, book_id, type_, status, progress, message, error, now, now),
    )
    db.commit()


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    row = get_db().execute(
        "SELECT * FROM jobs WHERE job_id = ? ORDER BY created_at DESC LIMIT 1",
        (job_id,),
    ).fetchone()
    return _row_to_dict(row)


def get_latest_jobs_for_books(book_ids: List[str]) -> Dict[str, Dict[str, Any]]:
    """Return latest job per book_id."""
    if not book_ids:
        return {}
    placeholders = ",".join("?" for _ in book_ids)
    rows = _rows_to_list(
        get_db().execute(
            f"SELECT * FROM jobs WHERE book_id IN ({placeholders}) ORDER BY updated_at DESC",
            book_ids,
        ).fetchall()
    )
    result: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        bid = r["book_id"]
        if bid not in result:
            result[bid] = r
    return result


# ──────────────────────────────────────────────
#  Activities
# ──────────────────────────────────────────────

def insert_activity(
    user_id: str,
    action: str,
    target: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    status: Optional[str] = "ok",
) -> str:
    aid = _new_id()
    db = get_db()
    db.execute(
        "INSERT INTO activities (id, user_id, action, target, details, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (aid, user_id, action, target, _json_dumps(details or {}), status, _now()),
    )
    db.commit()
    return aid


def list_activities(user_id: str, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
    rows = _rows_to_list(
        get_db().execute(
            "SELECT * FROM activities WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (user_id, limit, offset),
        ).fetchall()
    )
    for r in rows:
        r["details"] = _json_loads(r.get("details"))
    return rows


# ──────────────────────────────────────────────
#  Subscriptions
# ──────────────────────────────────────────────

def get_active_subscription(user_id: str) -> Optional[Dict[str, Any]]:
    row = get_db().execute(
        "SELECT * FROM subscriptions WHERE user_id = ? ORDER BY started_at DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    return _row_to_dict(row)


def insert_subscription(user_id: str, plan: str = "free", expires_at: Optional[str] = None) -> str:
    sid = _new_id()
    db = get_db()
    db.execute(
        "INSERT INTO subscriptions (id, user_id, plan, expires_at, started_at) VALUES (?, ?, ?, ?, ?)",
        (sid, user_id, plan, expires_at, _now()),
    )
    db.commit()
    return sid


# ──────────────────────────────────────────────
#  Answer Cache
# ──────────────────────────────────────────────

def get_cached_answer(book_id: str, query_hash: str) -> Optional[Dict[str, Any]]:
    row = get_db().execute(
        "SELECT answer FROM answer_cache WHERE book_id = ? AND query_hash = ? ORDER BY created_at DESC LIMIT 1",
        (book_id, query_hash),
    ).fetchone()
    if row is None:
        return None
    return _json_loads(row["answer"])


def insert_cached_answer(book_id: str, query_hash: str, answer: Any) -> str:
    cid = _new_id()
    db = get_db()
    db.execute(
        "INSERT INTO answer_cache (id, book_id, query_hash, answer, created_at) VALUES (?, ?, ?, ?, ?)",
        (cid, book_id, query_hash, _json_dumps(answer), _now()),
    )
    db.commit()
    return cid
