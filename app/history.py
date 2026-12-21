"""Session history — every scored answer is persisted to a local SQLite file so
the student can see their band trajectory across sessions, not just one report.

Rows are keyed by a random per-browser id (made in localStorage by the page),
so on a public deployment each visitor only ever sees their own attempts.

Deliberately stdlib-only (sqlite3): no new dependency, and the database is a
single file under data/ that survives restarts. History is a nice-to-have, so
every call fails soft — a persistence problem must never break practice."""
import datetime
import os
import sqlite3

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("HISTORY_DB", os.path.join(_PROJECT_ROOT, "data", "speakup.db"))

_SCHEMA = """
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id TEXT NOT NULL DEFAULT '',
  ts TEXT NOT NULL,
  mode TEXT NOT NULL,
  language TEXT NOT NULL,
  question TEXT NOT NULL,
  wpm INTEGER NOT NULL,
  filler_count INTEGER NOT NULL,
  clarity_pct INTEGER NOT NULL,
  pause_count INTEGER NOT NULL,
  content_score INTEGER NOT NULL,
  score INTEGER NOT NULL,
  detected_language TEXT NOT NULL
);
"""

# CEFR-style level mapping mirrors the one the report view uses (index.html
# showReport) so the trajectory and the report never disagree.
def estimate_band(score: int) -> str:
    if score >= 85:
        return "C1"
    if score >= 72:
        return "B2"
    if score >= 58:
        return "B1"
    if score >= 44:
        return "A2"
    return "A1"


def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(_SCHEMA)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(attempts)")}
    if "client_id" not in cols:  # databases made before per-browser history
        conn.execute("ALTER TABLE attempts ADD COLUMN client_id TEXT NOT NULL DEFAULT ''")
    return conn


def record_attempt(
    *,
    client_id: str,
    mode: str,
    language: str,
    question: str,
    wpm: int,
    filler_count: int,
    clarity_pct: int,
    pause_count: int,
    content_score: int,
    score: int,
    detected_language: str,
) -> None:
    client_id = (client_id or "")[:64]
    if not client_id:
        return  # no browser id: nobody could ever read this row back
    try:
        with _connect() as conn:
            conn.execute(
                "INSERT INTO attempts (client_id, ts, mode, language, question, wpm, filler_count,"
                " clarity_pct, pause_count, content_score, score, detected_language)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    client_id,
                    datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                    mode,
                    language,
                    question[:500],
                    wpm,
                    filler_count,
                    clarity_pct,
                    pause_count,
                    content_score,
                    score,
                    detected_language,
                ),
            )
    except Exception:
        pass  # history must never break the practice flow


def get_history(client_id: str, limit: int = 60) -> dict:
    """Recent attempts plus the aggregate the trajectory card needs.
    recent_avg/first_avg each average up to 3 answers so one lucky or unlucky
    answer doesn't swing the trend line."""
    client_id = (client_id or "")[:64]
    if not client_id:
        return {"attempts": [], "total": 0}
    try:
        with _connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT ts, mode, language, wpm, filler_count, clarity_pct, pause_count,"
                " content_score, score FROM attempts WHERE client_id = ? ORDER BY id ASC",
                (client_id,),
            ).fetchall()
    except Exception:
        rows = []

    attempts = [
        {
            "ts": r["ts"],
            "mode": r["mode"],
            "language": r["language"],
            "wpm": r["wpm"],
            "filler_count": r["filler_count"],
            "clarity_pct": r["clarity_pct"],
            "pause_count": r["pause_count"],
            "content_score": r["content_score"],
            "score": r["score"],
        }
        for r in rows
    ]
    if not attempts:
        return {"attempts": [], "total": 0}

    scores = [a["score"] for a in attempts]
    avg_score = round(sum(scores) / len(scores))
    first = scores[:3]
    recent = scores[-3:]
    first_avg = round(sum(first) / len(first))
    recent_avg = round(sum(recent) / len(recent))
    return {
        "attempts": attempts[-limit:],
        "total": len(attempts),
        "avg_score": avg_score,
        "recent_avg": recent_avg,
        "first_avg": first_avg,
        "delta": recent_avg - first_avg,
        "band": estimate_band(recent_avg),
    }
