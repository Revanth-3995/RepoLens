"""Persistent project metadata registry, data-dir layout, and lifecycle helpers."""

from __future__ import annotations

import json
import os
import platform
import shutil
import sqlite3
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens.store.migrations import CURRENT_SCHEMA_VERSION as SCHEMA_VERSION

PROJECTS_SCHEMA_VERSION = "1.0.0"


def default_data_dir() -> Path:
    """Resolve the cross-platform user data directory for RepoLens projects & DBs."""
    env_override = os.environ.get("REPOLENS_DATA_DIR", "").strip()
    if env_override:
        return Path(env_override).expanduser().resolve()

    system = platform.system()
    if system == "Windows":
        local_app = os.environ.get("LOCALAPPDATA", "").strip()
        if local_app:
            return Path(local_app) / "RepoLens"
        return Path.home() / "AppData" / "Local" / "RepoLens"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "RepoLens"
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    if xdg:
        return Path(xdg).expanduser() / "repolens"
    return Path.home() / ".local" / "share" / "repolens"


def _utc_now() -> str:
    return datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def dir_size_bytes(path: Path) -> int:
    """Compute total regular-file bytes under `path` safely."""
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    total = 0
    for root, _dirs, files in os.walk(path, followlinks=False):
        for fn in files:
            fp = Path(root) / fn
            try:
                if not fp.is_symlink():
                    total += fp.stat().st_size
            except OSError:
                continue
    return total


def check_db_schema_version(db_path: Path) -> tuple[bool, int | None]:
    """Return `(compatible, recorded_version)` for a RepoLens SQLite database."""
    if not db_path.is_file():
        return False, None
    try:
        conn = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            row = conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()
            ver = int(row[0]) if row and row[0] is not None else None
            return (ver == SCHEMA_VERSION), ver
        finally:
            conn.close()
    except Exception:
        return False, None


@dataclass
class ProjectRecord:
    """One indexed or staged RepoLens project."""

    id: str
    name: str
    source_type: str  # "upload" | "local" | "github" | "demo" | "db"
    source_detail: str  # URL (no tokens), local folder path, or upload description
    workspace_path: str  # Folder root for SourceReader / re-index
    db_path: str  # Path to repolens.db
    git_commit: str | None = None
    branch: str | None = None
    subpath: str | None = None
    languages: list[str] = field(default_factory=list)
    files_count: int = 0
    functions_count: int = 0
    edges_count: int = 0
    resolved_calls_pct: float = 0.0
    clean_parse_rate: float = 1.0
    schema_version: int = SCHEMA_VERSION
    status: str = "ready"  # "staged" | "indexing" | "ready" | "failed" | "cancelled" | "needs_reindex"
    error_message: str | None = None
    warnings: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=_utc_now)
    updated_at: str = field(default_factory=_utc_now)
    last_opened_at: str = field(default_factory=_utc_now)
    disk_bytes: int = 0

    def to_public_dict(self) -> dict[str, Any]:
        db_ok, db_ver = (
            check_db_schema_version(Path(self.db_path))
            if self.db_path
            else (self.status != "ready", self.schema_version)
        )
        schema_mismatch = bool(self.db_path and Path(self.db_path).is_file() and not db_ok)
        return {
            "id": self.id,
            "name": self.name,
            "source_type": self.source_type,
            "source_detail": self.source_detail,
            "workspace_path": self.workspace_path,
            "db_path": self.db_path,
            "git_commit": self.git_commit,
            "branch": self.branch,
            "subpath": self.subpath,
            "languages": list(self.languages),
            "files_count": self.files_count,
            "functions_count": self.functions_count,
            "edges_count": self.edges_count,
            "resolved_calls_pct": self.resolved_calls_pct,
            "clean_parse_rate": self.clean_parse_rate,
            "schema_version": self.schema_version,
            "db_schema_version": db_ver,
            "schema_mismatch": schema_mismatch,
            "status": "needs_reindex" if schema_mismatch else self.status,
            "error_message": self.error_message,
            "warnings": list(self.warnings),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_opened_at": self.last_opened_at,
            "disk_bytes": self.disk_bytes,
        }


class ProjectStore:
    """Thread-safe atomic project registry stored under `data_dir/projects.json`."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = (data_dir or default_data_dir()).expanduser().resolve()
        self.workspaces_dir = self.data_dir / "workspaces"
        self.dbs_dir = self.data_dir / "dbs"
        self.staging_dir = self.data_dir / "staging"
        self.registry_path = self.data_dir / "projects.json"
        self._lock = threading.RLock()
        for d in (self.data_dir, self.workspaces_dir, self.dbs_dir, self.staging_dir):
            d.mkdir(parents=True, exist_ok=True)
        self._projects: dict[str, ProjectRecord] = {}
        self._load()

    def _load(self) -> None:
        with self._lock:
            if not self.registry_path.is_file():
                self._projects = {}
                return
            try:
                raw = json.loads(self.registry_path.read_text(encoding="utf-8"))
            except Exception:
                self._projects = {}
                return
            items = raw.get("projects", []) if isinstance(raw, dict) else []
            loaded: dict[str, ProjectRecord] = {}
            for item in items:
                if not isinstance(item, dict) or "id" not in item:
                    continue
                rec = ProjectRecord(
                    id=str(item["id"]),
                    name=str(item.get("name", item["id"])),
                    source_type=str(item.get("source_type", "local")),
                    source_detail=str(item.get("source_detail", "")),
                    workspace_path=str(item.get("workspace_path", "")),
                    db_path=str(item.get("db_path", "")),
                    git_commit=item.get("git_commit"),
                    branch=item.get("branch"),
                    subpath=item.get("subpath"),
                    languages=[str(x) for x in item.get("languages", [])],
                    files_count=int(item.get("files_count", 0)),
                    functions_count=int(item.get("functions_count", 0)),
                    edges_count=int(item.get("edges_count", 0)),
                    resolved_calls_pct=float(item.get("resolved_calls_pct", 0.0)),
                    clean_parse_rate=float(item.get("clean_parse_rate", 1.0)),
                    schema_version=int(item.get("schema_version", SCHEMA_VERSION)),
                    status=str(item.get("status", "ready")),
                    error_message=item.get("error_message"),
                    warnings=[str(w) for w in item.get("warnings", [])],
                    created_at=str(item.get("created_at", _utc_now())),
                    updated_at=str(item.get("updated_at", _utc_now())),
                    last_opened_at=str(item.get("last_opened_at", _utc_now())),
                    disk_bytes=int(item.get("disk_bytes", 0)),
                )
                loaded[rec.id] = rec
            self._projects = loaded

    def _save_locked(self) -> None:
        payload = {
            "schema_version": PROJECTS_SCHEMA_VERSION,
            "updated_at": _utc_now(),
            "projects": [
                asdict(p)
                for p in sorted(
                    self._projects.values(),
                    key=lambda x: (x.last_opened_at, x.id),
                    reverse=True,
                )
            ],
        }
        tmp = self.registry_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, self.registry_path)

    def new_project_id(self, prefix: str = "prj") -> str:
        clean = "".join(ch for ch in prefix.lower() if ch.isalnum() or ch in ("-", "_"))[:18] or "prj"
        return f"{clean}-{uuid.uuid4().hex[:10]}"

    def project_db_dir(self, project_id: str) -> Path:
        d = self.dbs_dir / project_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def project_workspace_dir(self, project_id: str) -> Path:
        d = self.workspaces_dir / project_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def list_projects(self) -> list[dict[str, Any]]:
        with self._lock:
            items = sorted(
                self._projects.values(),
                key=lambda p: (p.last_opened_at, p.created_at, p.id),
                reverse=True,
            )
            return [p.to_public_dict() for p in items]

    def get_project(self, project_id: str) -> ProjectRecord | None:
        with self._lock:
            return self._projects.get(project_id)

    def upsert_project(self, rec: ProjectRecord) -> ProjectRecord:
        with self._lock:
            rec.updated_at = _utc_now()
            rec.disk_bytes = self._compute_managed_bytes(rec)
            self._projects[rec.id] = rec
            self._save_locked()
            return rec

    def touch_opened(self, project_id: str) -> ProjectRecord | None:
        with self._lock:
            rec = self._projects.get(project_id)
            if rec is None:
                return None
            rec.last_opened_at = _utc_now()
            self._save_locked()
            return rec

    def rename_project(self, project_id: str, new_name: str) -> ProjectRecord | None:
        clean = " ".join((new_name or "").split()).strip()
        if not clean:
            raise ValueError("Project name must not be empty.")
        with self._lock:
            rec = self._projects.get(project_id)
            if rec is None:
                return None
            rec.name = clean[:120]
            rec.updated_at = _utc_now()
            self._save_locked()
            return rec

    def _is_under(self, candidate: Path, parent: Path) -> bool:
        try:
            candidate.resolve(strict=False).relative_to(parent.resolve(strict=False))
            return True
        except ValueError:
            return False

    def _compute_managed_bytes(self, rec: ProjectRecord) -> int:
        total = 0
        if rec.db_path:
            db_dir = Path(rec.db_path).parent
            if self._is_under(db_dir, self.dbs_dir):
                total += dir_size_bytes(db_dir)
            elif Path(rec.db_path).is_file():
                total += Path(rec.db_path).stat().st_size
        if rec.workspace_path and rec.source_type in ("upload", "github"):
            ws = Path(rec.workspace_path)
            if self._is_under(ws, self.workspaces_dir):
                total += dir_size_bytes(ws)
        return total

    def delete_project(self, project_id: str) -> bool:
        """Delete managed DB and copied workspace (never deletes user local folders)."""
        with self._lock:
            rec = self._projects.pop(project_id, None)
            if rec is None:
                return False
            self._save_locked()

        managed_db = self.dbs_dir / project_id
        if managed_db.exists():
            shutil.rmtree(managed_db, ignore_errors=True)
        managed_ws = self.workspaces_dir / project_id
        if managed_ws.exists() and rec.source_type != "local":
            shutil.rmtree(managed_ws, ignore_errors=True)
        return True

    def clear_all(self) -> int:
        with self._lock:
            ids = list(self._projects.keys())
        removed = 0
        for pid in ids:
            if self.delete_project(pid):
                removed += 1
        return removed

    def cleanup_orphans(self, *, max_staging_age_seconds: int = 3600) -> int:
        """Remove abandoned staging uploads older than threshold."""
        if not self.staging_dir.is_dir():
            return 0
        now = time.time()
        removed = 0
        for child in list(self.staging_dir.iterdir()):
            try:
                age = now - child.stat().st_mtime
                if age >= max_staging_age_seconds:
                    shutil.rmtree(child, ignore_errors=True)
                    removed += 1
            except OSError:
                continue
        return removed

