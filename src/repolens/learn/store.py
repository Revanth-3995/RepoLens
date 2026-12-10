"""Per-project `learn.db` SQLite persistence (separate from `repolens.db`), migrations, and export/import."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

LEARN_SCHEMA_VERSION = 2
_VALID_FINDING_STATUSES = frozenset({"open", "ignored", "fixed", "reviewed"})
_MAX_IMPORT_BYTES = 5 * 1024 * 1024
_MAX_TEXT_LEN = 20_000


def _utc_now() -> str:
    return datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


_DDL_V1 = """
CREATE TABLE IF NOT EXISTS learn_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS explanations_cache (
    cache_key TEXT PRIMARY KEY,
    graph_hash TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    kind TEXT NOT NULL,
    target TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS findings_cache (
    cache_key TEXT PRIMARY KEY,
    graph_hash TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS finding_status (
    fingerprint TEXT PRIMARY KEY,
    status TEXT NOT NULL CHECK(status IN ('open', 'ignored', 'fixed', 'reviewed')),
    note TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS studied_items (
    item_key TEXT PRIMARY KEY,
    item_kind TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    studied_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quiz_progress (
    question_key TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    box INTEGER NOT NULL DEFAULT 1,
    next_due_session INTEGER NOT NULL DEFAULT 0,
    correct_count INTEGER NOT NULL DEFAULT 0,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    last_answered_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quiz_sessions (
    session_id TEXT PRIMARY KEY,
    seed INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_explanations (
    target_key TEXT PRIMARY KEY,
    explanation_text TEXT NOT NULL,
    checklist_checked_json TEXT NOT NULL DEFAULT '[]',
    overlap_terms_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_notes (
    note_key TEXT PRIMARY KEY,
    note_text TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta_state (
    k TEXT PRIMARY KEY,
    v TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_sessions (
    chat_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    messages_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class LearnStore:
    """Thread-safe local SQLite store for learning progress, caches, and Leitner state."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA foreign_keys=ON;")
        self._migrate()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def __enter__(self) -> LearnStore:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _migrate(self) -> None:
        with self._lock:
            self._conn.executescript(_DDL_V1)
            row = self._conn.execute("SELECT MAX(version) FROM learn_migrations").fetchone()
            cur_v = int(row[0]) if row and row[0] is not None else 0
            if cur_v < 2:
                self._conn.execute(
                    "INSERT OR REPLACE INTO learn_migrations (version, applied_at) VALUES (?, ?)",
                    (2, _utc_now()),
                )
            self._conn.commit()

    def schema_version(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT MAX(version) FROM learn_migrations").fetchone()
            return int(row[0]) if row and row[0] is not None else 0

    def ensure_cache_epoch(self, graph_hash: str, content_hash: str) -> bool:
        """Invalidate cached explanations/findings when `(graph_hash, content_hash)` changes.

        Returns True if caches were invalidated (or fresh), preserving user progress.
        """
        with self._lock:
            r_g = self._conn.execute("SELECT v FROM meta_state WHERE k='last_graph_hash'").fetchone()
            r_c = self._conn.execute("SELECT v FROM meta_state WHERE k='last_content_hash'").fetchone()
            prev_g = str(r_g["v"]) if r_g else ""
            prev_c = str(r_c["v"]) if r_c else ""
            if prev_g == graph_hash and prev_c == content_hash:
                return False
            self._conn.execute("DELETE FROM explanations_cache")
            self._conn.execute("DELETE FROM findings_cache")
            self._conn.execute(
                "INSERT OR REPLACE INTO meta_state (k, v) VALUES ('last_graph_hash', ?)",
                (graph_hash,),
            )
            self._conn.execute(
                "INSERT OR REPLACE INTO meta_state (k, v) VALUES ('last_content_hash', ?)",
                (content_hash,),
            )
            self._conn.commit()
            return True

    def get_cached_explanation(
        self, kind: str, target: str, *, graph_hash: str, content_hash: str
    ) -> dict[str, Any] | None:
        key = f"{graph_hash}:{content_hash}:{kind}:{target}"
        with self._lock:
            row = self._conn.execute(
                "SELECT payload_json FROM explanations_cache WHERE cache_key = ?", (key,)
            ).fetchone()
            if row is None:
                return None
            return dict(json.loads(str(row["payload_json"])))

    def put_cached_explanation(
        self,
        kind: str,
        target: str,
        payload: dict[str, Any],
        *,
        graph_hash: str,
        content_hash: str,
    ) -> None:
        key = f"{graph_hash}:{content_hash}:{kind}:{target}"
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO explanations_cache "
                "(cache_key, graph_hash, content_hash, kind, target, payload_json, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (key, graph_hash, content_hash, kind, target, json.dumps(payload, sort_keys=True), _utc_now()),
            )
            self._conn.commit()

    def get_cached_findings(self, *, graph_hash: str, content_hash: str) -> dict[str, Any] | None:
        key = f"{graph_hash}:{content_hash}:findings"
        with self._lock:
            row = self._conn.execute(
                "SELECT payload_json FROM findings_cache WHERE cache_key = ?", (key,)
            ).fetchone()
            if row is None:
                return None
            return dict(json.loads(str(row["payload_json"])))

    def put_cached_findings(
        self, payload: dict[str, Any], *, graph_hash: str, content_hash: str
    ) -> None:
        key = f"{graph_hash}:{content_hash}:findings"
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO findings_cache "
                "(cache_key, graph_hash, content_hash, payload_json, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (key, graph_hash, content_hash, json.dumps(payload, sort_keys=True), _utc_now()),
            )
            self._conn.commit()

    # --- Finding status ---

    def set_finding_status(self, fingerprint: str, status: str, note: str = "") -> None:
        st = status.strip().lower()
        if st not in _VALID_FINDING_STATUSES:
            raise ValueError(f"Invalid finding status '{status}'; expected {sorted(_VALID_FINDING_STATUSES)}")
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO finding_status (fingerprint, status, note, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (fingerprint[:128], st, note[:_MAX_TEXT_LEN], _utc_now()),
            )
            self._conn.commit()

    def get_finding_statuses(self) -> dict[str, dict[str, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT fingerprint, status, note, updated_at FROM finding_status ORDER BY fingerprint"
            ).fetchall()
            return {
                str(r["fingerprint"]): {
                    "status": str(r["status"]),
                    "note": str(r["note"]),
                    "updated_at": str(r["updated_at"]),
                }
                for r in rows
            }

    # --- Studied items ---

    def mark_studied(self, item_key: str, item_kind: str, label: str = "") -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO studied_items (item_key, item_kind, label, studied_at) "
                "VALUES (?, ?, ?, ?)",
                (item_key[:512], item_kind[:64], label[:512], _utc_now()),
            )
            self._conn.commit()

    def list_studied(self) -> list[dict[str, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT item_key, item_kind, label, studied_at FROM studied_items ORDER BY studied_at DESC, item_key"
            ).fetchall()
            return [
                {
                    "item_key": str(r["item_key"]),
                    "item_kind": str(r["item_kind"]),
                    "label": str(r["label"]),
                    "studied_at": str(r["studied_at"]),
                }
                for r in rows
            ]

    # --- Leitner spaced repetition & quiz sessions ---

    def session_counter(self, increment: bool = False) -> int:
        with self._lock:
            row = self._conn.execute("SELECT v FROM meta_state WHERE k='session_counter'").fetchone()
            cur = int(row["v"]) if row else 0
            if increment:
                cur += 1
                self._conn.execute(
                    "INSERT OR REPLACE INTO meta_state (k, v) VALUES ('session_counter', ?)",
                    (str(cur),),
                )
                self._conn.commit()
            return cur

    def record_quiz_answer(self, question_key: str, topic: str, is_correct: bool) -> dict[str, Any]:
        """Update Leitner box (1..5; intervals 1, 2, 4, 7, 14 sessions)."""
        intervals = {1: 1, 2: 2, 3: 4, 4: 7, 5: 14}
        with self._lock:
            sess_idx = self.session_counter(increment=False)
            row = self._conn.execute(
                "SELECT box, correct_count, attempt_count FROM quiz_progress WHERE question_key = ?",
                (question_key,),
            ).fetchone()
            prev_box = int(row["box"]) if row else 1
            prev_correct = int(row["correct_count"]) if row else 0
            prev_attempts = int(row["attempt_count"]) if row else 0
            new_box = min(5, prev_box + 1) if is_correct else 1
            due_sess = sess_idx + intervals[new_box]
            new_correct = prev_correct + (1 if is_correct else 0)
            new_attempts = prev_attempts + 1
            self._conn.execute(
                "INSERT OR REPLACE INTO quiz_progress "
                "(question_key, topic, box, next_due_session, correct_count, attempt_count, last_answered_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (question_key, topic, new_box, due_sess, new_correct, new_attempts, _utc_now()),
            )
            self._conn.commit()
            return {
                "question_key": question_key,
                "topic": topic,
                "box": new_box,
                "next_due_session": due_sess,
                "correct_count": new_correct,
                "attempt_count": new_attempts,
            }

    def list_quiz_progress(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT question_key, topic, box, next_due_session, correct_count, attempt_count, last_answered_at "
                "FROM quiz_progress ORDER BY next_due_session ASC, question_key ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def save_quiz_session(self, session_id: str, seed: int, payload: dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO quiz_sessions (session_id, seed, created_at, payload_json) "
                "VALUES (?, ?, ?, ?)",
                (session_id, int(seed), _utc_now(), json.dumps(payload, sort_keys=True)),
            )
            self._conn.commit()

    def get_quiz_session(self, session_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT payload_json FROM quiz_sessions WHERE session_id = ?", (session_id,)
            ).fetchone()
            return dict(json.loads(str(row["payload_json"]))) if row else None

    # --- Explain-it-back & user notes ---

    def save_user_explanation(
        self,
        target_key: str,
        explanation_text: str,
        checklist_checked: list[str],
        overlap_terms: list[str],
    ) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO user_explanations "
                "(target_key, explanation_text, checklist_checked_json, overlap_terms_json, updated_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    target_key[:512],
                    explanation_text[:_MAX_TEXT_LEN],
                    json.dumps([str(x)[:256] for x in checklist_checked[:100]]),
                    json.dumps([str(x)[:128] for x in overlap_terms[:200]]),
                    _utc_now(),
                ),
            )
            self._conn.commit()

    def get_user_explanations(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT target_key, explanation_text, checklist_checked_json, overlap_terms_json, updated_at "
                "FROM user_explanations ORDER BY target_key"
            ).fetchall()
            return {
                str(r["target_key"]): {
                    "explanation_text": str(r["explanation_text"]),
                    "checklist_checked": list(json.loads(str(r["checklist_checked_json"]))),
                    "overlap_terms": list(json.loads(str(r["overlap_terms_json"]))),
                    "updated_at": str(r["updated_at"]),
                }
                for r in rows
            }

    def save_note(self, note_key: str, note_text: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO user_notes (note_key, note_text, updated_at) VALUES (?, ?, ?)",
                (note_key[:512], note_text[:_MAX_TEXT_LEN], _utc_now()),
            )
            self._conn.commit()

    def list_notes(self) -> dict[str, str]:
        with self._lock:
            rows = self._conn.execute("SELECT note_key, note_text FROM user_notes ORDER BY note_key").fetchall()
            return {str(r["note_key"]): str(r["note_text"]) for r in rows}

    # --- Progress snapshot, export, import, reset ---

    def get_progress_summary(self) -> dict[str, Any]:
        studied = self.list_studied()
        qp = self.list_quiz_progress()
        exps = self.get_user_explanations()
        fstat = self.get_finding_statuses()
        notes = self.list_notes()
        return {
            "schema_version": LEARN_SCHEMA_VERSION,
            "session_counter": self.session_counter(increment=False),
            "studied_count": len(studied),
            "studied_items": studied,
            "quiz_questions_practised": len(qp),
            "quiz_correct_total": sum(int(x["correct_count"]) for x in qp),
            "quiz_attempt_total": sum(int(x["attempt_count"]) for x in qp),
            "quiz_progress": qp,
            "user_explanations": exps,
            "finding_statuses": fstat,
            "notes": notes,
        }

    def export_progress_json(self) -> str:
        return json.dumps(self.get_progress_summary(), indent=2, sort_keys=True) + "\n"

    def import_progress_json(self, raw_json: str | dict[str, Any]) -> dict[str, int]:
        """Strictly validate and merge/restore student progress JSON (rejects malformed/oversized payloads)."""
        if isinstance(raw_json, str):
            if len(raw_json.encode("utf-8", errors="ignore")) > _MAX_IMPORT_BYTES:
                raise ValueError("Progress import exceeds 5 MB limit.")
            parsed = json.loads(raw_json)
        else:
            parsed = raw_json
        if not isinstance(parsed, dict):
            raise ValueError("Progress JSON must be an object.")
        if int(parsed.get("schema_version", 0)) not in (1, LEARN_SCHEMA_VERSION):
            raise ValueError(f"Unsupported learn progress schema_version: {parsed.get('schema_version')}")

        counts = {"studied": 0, "quiz": 0, "explanations": 0, "findings": 0, "notes": 0}
        with self._lock:
            for item in parsed.get("studied_items", []):
                if not isinstance(item, dict) or not isinstance(item.get("item_key"), str):
                    raise ValueError("Invalid studied_items entry.")
                self.mark_studied(
                    str(item["item_key"]),
                    str(item.get("item_kind", "function")),
                    str(item.get("label", "")),
                )
                counts["studied"] += 1

            for qp in parsed.get("quiz_progress", []):
                if not isinstance(qp, dict) or not isinstance(qp.get("question_key"), str):
                    raise ValueError("Invalid quiz_progress entry.")
                box = int(qp.get("box", 1))
                if not 1 <= box <= 5:
                    raise ValueError(f"Invalid Leitner box {box}; must be 1..5.")
                self._conn.execute(
                    "INSERT OR REPLACE INTO quiz_progress "
                    "(question_key, topic, box, next_due_session, correct_count, attempt_count, last_answered_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        str(qp["question_key"])[:512],
                        str(qp.get("topic", "general"))[:128],
                        box,
                        max(0, int(qp.get("next_due_session", 0))),
                        max(0, int(qp.get("correct_count", 0))),
                        max(0, int(qp.get("attempt_count", 0))),
                        str(qp.get("last_answered_at", _utc_now()))[:64],
                    ),
                )
                counts["quiz"] += 1

            exps = parsed.get("user_explanations", {})
            if not isinstance(exps, dict):
                raise ValueError("user_explanations must be a mapping.")
            for tk, val in exps.items():
                if not isinstance(val, dict):
                    raise ValueError("Invalid user_explanations entry.")
                self.save_user_explanation(
                    str(tk),
                    str(val.get("explanation_text", "")),
                    list(val.get("checklist_checked", [])),
                    list(val.get("overlap_terms", [])),
                )
                counts["explanations"] += 1

            fstat = parsed.get("finding_statuses", {})
            if not isinstance(fstat, dict):
                raise ValueError("finding_statuses must be a mapping.")
            for fp, val in fstat.items():
                if not isinstance(val, dict):
                    raise ValueError("Invalid finding_statuses entry.")
                self.set_finding_status(str(fp), str(val.get("status", "open")), str(val.get("note", "")))
                counts["findings"] += 1

            notes = parsed.get("notes", {})
            if not isinstance(notes, dict):
                raise ValueError("notes must be a mapping.")
            for nk, nv in notes.items():
                self.save_note(str(nk), str(nv))
                counts["notes"] += 1

            self._conn.commit()
        return counts

    def reset_progress(self) -> None:
        with self._lock:
            for tbl in (
                "finding_status",
                "studied_items",
                "quiz_progress",
                "quiz_sessions",
                "user_explanations",
                "user_notes",
                "chat_sessions",
            ):
                self._conn.execute(f"DELETE FROM {tbl}")
            self._conn.execute("DELETE FROM meta_state WHERE k = 'session_counter'")
            self._conn.commit()

    def get_meta(self, key: str, default: str = "") -> str:
        with self._lock:
            row = self._conn.execute("SELECT v FROM meta_state WHERE k = ?", (key[:128],)).fetchone()
            return str(row["v"]) if row else default

    def set_meta(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO meta_state (k, v) VALUES (?, ?)",
                (key[:128], str(value)[:_MAX_TEXT_LEN]),
            )
            self._conn.commit()

    def list_chats(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT chat_id, title, messages_json, updated_at FROM chat_sessions ORDER BY updated_at DESC"
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                try:
                    msgs = json.loads(str(r["messages_json"]))
                except Exception:
                    msgs = []
                out.append(
                    {
                        "chat_id": str(r["chat_id"]),
                        "title": str(r["title"]),
                        "turns": len(msgs),
                        "updated_at": str(r["updated_at"]),
                    }
                )
            return out

    def get_chat(self, chat_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT chat_id, title, messages_json, updated_at FROM chat_sessions WHERE chat_id = ?",
                (chat_id[:128],),
            ).fetchone()
            if not row:
                return None
            return {
                "chat_id": str(row["chat_id"]),
                "title": str(row["title"]),
                "messages": json.loads(str(row["messages_json"])),
                "updated_at": str(row["updated_at"]),
            }

    def save_chat(self, chat_id: str, title: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
        cid = (chat_id or "").strip()[:128]
        if not cid:
            raise ValueError("chat_id cannot be empty.")
        clean_title = (title or "Repository Chat").strip()[:160]
        now = _utc_now()
        payload = json.dumps(messages[-40:], ensure_ascii=False)
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO chat_sessions (chat_id, title, messages_json, updated_at) VALUES (?, ?, ?, ?)",
                (cid, clean_title, payload, now),
            )
            self._conn.commit()
        return {"chat_id": cid, "title": clean_title, "turns": len(messages[-40:]), "updated_at": now}

    def delete_chat(self, chat_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM chat_sessions WHERE chat_id = ?", (chat_id[:128],))
            self._conn.commit()
            return cur.rowcount > 0
