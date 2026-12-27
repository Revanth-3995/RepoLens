"""Separate SQLite incremental parse cache (`cache.db`) for Task F2."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens.adapters.base import (
    CallFact,
    ExtractedFacts,
    ImportFact,
    InheritanceFact,
    SymbolFact,
)
from repolens.adapters.ts_utils import QUERIES_DIR
from repolens.graph.enums import EdgeKind, NodeKind, ParseStatus, Tier, Visibility
from repolens.graph.ir import DiagnosticRecord
from repolens.store.migrations import CURRENT_SCHEMA_VERSION

_CACHE_DDL = """
CREATE TABLE IF NOT EXISTS parse_cache (
    cache_key           TEXT PRIMARY KEY,
    repo_rel_path       TEXT NOT NULL,
    content_hash        TEXT NOT NULL,
    language            TEXT NOT NULL,
    extractor_name      TEXT NOT NULL,
    extractor_version   TEXT NOT NULL,
    query_hash          TEXT NOT NULL,
    schema_version      INTEGER NOT NULL,
    facts_json          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);
"""


def compute_query_hash(language: str) -> str:
    """Hash the .scm query file(s) for `language` to invalidate cache on query edits."""
    files = {
        "python": ["python.scm"],
        "javascript": ["javascript.scm"],
        "typescript": ["typescript.scm", "tsx.scm"],
        "java": ["java.scm"],
        "go": ["go.scm"],
        "c": ["c.scm"],
        "cpp": ["cpp.scm"],
    }.get(language, [])
    h = hashlib.sha256()
    for fname in files:
        p = QUERIES_DIR / fname
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def make_parse_cache_key(
    *,
    repo_rel_path: str,
    content_hash: str,
    extractor_name: str,
    extractor_version: str,
    query_hash: str,
    schema_version: int = CURRENT_SCHEMA_VERSION,
    options_key: str = "",
) -> str:
    payload = "|".join(
        [
            repo_rel_path,
            content_hash,
            extractor_name,
            extractor_version,
            query_hash,
            str(schema_version),
            options_key,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]


class ParseCache:
    """Persistent incremental cache storing ExtractedFacts outside the snapshot DB."""

    def __init__(self, cache_db_path: Path) -> None:
        self.db_path = cache_db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        self._conn.execute("PRAGMA journal_mode = WAL;")
        self._conn.execute("PRAGMA synchronous = NORMAL;")
        self._conn.executescript(_CACHE_DDL)

    def __enter__(self) -> ParseCache:
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def get(self, cache_key: str) -> ExtractedFacts | None:
        row = self._conn.execute(
            "SELECT facts_json FROM parse_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
        if row is None:
            return None
        return _deserialize_facts(str(row[0]))

    def put_many(self, items: list[tuple[str, str, str, str, str, str, ExtractedFacts]]) -> None:
        """Persist batch of (cache_key, rel_path, content_hash, lang, ext_name, ext_ver, facts)."""
        if not items:
            return
        now = datetime.now(tz=UTC).isoformat()
        with self._conn:
            self._conn.executemany(
                """
                INSERT OR REPLACE INTO parse_cache (
                    cache_key, repo_rel_path, content_hash, language,
                    extractor_name, extractor_version, query_hash,
                    schema_version, facts_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        ckey,
                        rel_p,
                        c_hash,
                        lang,
                        ext_n,
                        ext_v,
                        q_hash,
                        CURRENT_SCHEMA_VERSION,
                        _serialize_facts(facts),
                        now,
                    )
                    for ckey, rel_p, c_hash, lang, ext_n, ext_v, q_hash, facts in _expand(items)
                ],
            )


def _expand(
    items: list[tuple[str, str, str, str, str, str, ExtractedFacts]],
) -> list[tuple[str, str, str, str, str, str, str, ExtractedFacts]]:
    qhashes: dict[str, str] = {}
    out: list[tuple[str, str, str, str, str, str, str, ExtractedFacts]] = []
    for ckey, rel_p, c_hash, lang, ext_n, ext_v, facts in items:
        if lang not in qhashes:
            qhashes[lang] = compute_query_hash(lang)
        out.append((ckey, rel_p, c_hash, lang, ext_n, ext_v, qhashes[lang], facts))
    return out


def _serialize_facts(facts: ExtractedFacts) -> str:
    payload: dict[str, Any] = {
        "language": facts.language,
        "tier": int(facts.tier),
        "extractor_name": facts.extractor_name,
        "extractor_version": facts.extractor_version,
        "parse_status": facts.parse_status.value,
        "module_name": facts.module_name,
        "module_qualified_name": facts.module_qualified_name,
        "symbols": [
            {
                "kind": s.kind.value,
                "raw_kind": s.raw_kind,
                "name": s.name,
                "qualified_name": s.qualified_name,
                "parent_qualified_name": s.parent_qualified_name,
                "start_line": s.start_line,
                "start_col": s.start_col,
                "end_line": s.end_line,
                "end_col": s.end_col,
                "start_byte": s.start_byte,
                "end_byte": s.end_byte,
                "signature": s.signature,
                "docstring": s.docstring,
                "visibility": s.visibility.value,
                "is_test": s.is_test,
                "decorators": list(s.decorators),
            }
            for s in facts.symbols
        ],
        "imports": [
            {
                "raw_statement": i.raw_statement,
                "module_specifier": i.module_specifier,
                "imported_names": list(i.imported_names),
                "alias": i.alias,
                "is_relative": i.is_relative,
                "relative_level": i.relative_level,
                "is_dynamic": i.is_dynamic,
                "is_quoted_include": i.is_quoted_include,
                "start_line": i.start_line,
                "start_col": i.start_col,
                "end_line": i.end_line,
                "end_col": i.end_col,
                "start_byte": i.start_byte,
                "end_byte": i.end_byte,
            }
            for i in facts.imports
        ],
        "calls": [
            {
                "caller_qualified_name": c.caller_qualified_name,
                "callee_name": c.callee_name,
                "start_line": c.start_line,
                "start_col": c.start_col,
                "end_line": c.end_line,
                "end_col": c.end_col,
                "start_byte": c.start_byte,
                "end_byte": c.end_byte,
            }
            for c in facts.calls
        ],
        "inheritances": [
            {
                "child_qualified_name": h.child_qualified_name,
                "parent_name": h.parent_name,
                "edge_kind": h.edge_kind.value,
                "start_line": h.start_line,
                "start_col": h.start_col,
                "end_line": h.end_line,
                "end_col": h.end_col,
                "start_byte": h.start_byte,
                "end_byte": h.end_byte,
            }
            for h in facts.inheritances
        ],
        "diagnostics": [
            {
                "id": d.id,
                "file_path": d.file_path,
                "stage": d.stage,
                "severity": d.severity,
                "reason_code": d.reason_code,
                "message": d.message,
            }
            for d in facts.diagnostics
        ],
    }
    return json.dumps(payload, separators=(",", ":"))


def _deserialize_facts(raw: str) -> ExtractedFacts:
    d = json.loads(raw)
    return ExtractedFacts(
        language=str(d["language"]),
        tier=Tier(int(d["tier"])),
        extractor_name=str(d["extractor_name"]),
        extractor_version=str(d["extractor_version"]),
        parse_status=ParseStatus(str(d["parse_status"])),
        module_name=d["module_name"],
        module_qualified_name=d["module_qualified_name"],
        symbols=[
            SymbolFact(
                kind=NodeKind(str(s["kind"])),
                raw_kind=str(s["raw_kind"]),
                name=str(s["name"]),
                qualified_name=str(s["qualified_name"]),
                parent_qualified_name=s["parent_qualified_name"],
                start_line=int(s["start_line"]),
                start_col=int(s["start_col"]),
                end_line=int(s["end_line"]),
                end_col=int(s["end_col"]),
                start_byte=int(s["start_byte"]),
                end_byte=int(s["end_byte"]),
                signature=s["signature"],
                docstring=s["docstring"],
                visibility=Visibility(str(s["visibility"])),
                is_test=bool(s["is_test"]),
                decorators=tuple(s["decorators"]),
            )
            for s in d["symbols"]
        ],
        imports=[
            ImportFact(
                raw_statement=str(i["raw_statement"]),
                module_specifier=str(i["module_specifier"]),
                imported_names=tuple(i["imported_names"]),
                alias=i["alias"],
                is_relative=bool(i["is_relative"]),
                relative_level=int(i["relative_level"]),
                is_dynamic=bool(i["is_dynamic"]),
                is_quoted_include=bool(i["is_quoted_include"]),
                start_line=int(i["start_line"]),
                start_col=int(i["start_col"]),
                end_line=int(i["end_line"]),
                end_col=int(i["end_col"]),
                start_byte=int(i["start_byte"]),
                end_byte=int(i["end_byte"]),
            )
            for i in d["imports"]
        ],
        calls=[
            CallFact(
                caller_qualified_name=c["caller_qualified_name"],
                callee_name=str(c["callee_name"]),
                start_line=int(c["start_line"]),
                start_col=int(c["start_col"]),
                end_line=int(c["end_line"]),
                end_col=int(c["end_col"]),
                start_byte=int(c["start_byte"]),
                end_byte=int(c["end_byte"]),
            )
            for c in d["calls"]
        ],
        inheritances=[
            InheritanceFact(
                child_qualified_name=str(h["child_qualified_name"]),
                parent_name=str(h["parent_name"]),
                edge_kind=EdgeKind(str(h["edge_kind"])),
                start_line=int(h["start_line"]),
                start_col=int(h["start_col"]),
                end_line=int(h["end_line"]),
                end_col=int(h["end_col"]),
                start_byte=int(h["start_byte"]),
                end_byte=int(h["end_byte"]),
            )
            for h in d["inheritances"]
        ],
        diagnostics=[
            DiagnosticRecord(
                id=str(x["id"]),
                file_path=str(x["file_path"]),
                stage=str(x["stage"]),
                severity=str(x["severity"]),
                reason_code=str(x["reason_code"]),
                message=str(x["message"]),
            )
            for x in d["diagnostics"]
        ],
    )
