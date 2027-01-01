"""Background indexing job manager with stage progress, ETA, cancellation, and redaction."""

from __future__ import annotations

import shutil
import threading
import time
import uuid
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from repolens.comprehend.cards import build_project_card
from repolens.config import IndexConfig
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj
from repolens.store.sqlite_store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view
from repolens.ui.intake import IntakeError
from repolens.ui.security import SecretRedactor
from repolens.ui.storage import ProjectRecord, ProjectStore

JOB_STAGES: tuple[str, ...] = (
    "queued",
    "fetching",
    "scanning",
    "parsing",
    "resolving",
    "building_search_index",
    "computing_overview",
    "ready",
)


@dataclass
class IndexJob:
    """Mutable progress snapshot for one indexing job (thread-safe reads via manager lock)."""

    job_id: str
    project_id: str
    stage: str = "queued"  # queued | fetching | scanning | parsing | resolving | building_search_index | computing_overview | ready | failed | cancelled
    status_message: str = "Queued for indexing…"
    files_seen: int = 0
    files_parsed: int = 0
    files_partial: int = 0
    files_skipped: int = 0
    functions_count: int = 0
    edges_count: int = 0
    resolved_calls_pct: float = 0.0
    percent: float = 0.0
    elapsed_s: float = 0.0
    eta_s: float | None = None
    summary_text: str = ""
    warnings: list[str] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    created_at_mono: float = field(default_factory=time.monotonic)
    finished: bool = False
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "project_id": self.project_id,
            "stage": self.stage,
            "status_message": self.status_message,
            "files_seen": self.files_seen,
            "files_parsed": self.files_parsed,
            "files_partial": self.files_partial,
            "files_skipped": self.files_skipped,
            "functions_count": self.functions_count,
            "edges_count": self.edges_count,
            "resolved_calls_pct": self.resolved_calls_pct,
            "percent": round(self.percent, 1),
            "elapsed_s": round(self.elapsed_s, 2),
            "eta_s": round(self.eta_s, 1) if self.eta_s is not None else None,
            "summary_text": self.summary_text,
            "warnings": list(self.warnings),
            "logs": list(self.logs[-100:]),
            "error_code": self.error_code,
            "error_message": self.error_message,
            "finished": self.finished,
        }


class IndexJobManager:
    """Manages one active background indexing job per project with cancellation & cleanup."""

    def __init__(
        self,
        store: ProjectStore,
        redactor: SecretRedactor,
        *,
        on_project_ready: Callable[[str], None] | None = None,
    ) -> None:
        self._store = store
        self._redactor = redactor
        self._on_project_ready = on_project_ready
        self._lock = threading.RLock()
        self._jobs: dict[str, IndexJob] = {}
        self._active_by_project: dict[str, str] = {}

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None
            if not job.finished:
                job.elapsed_s = time.monotonic() - job.created_at_mono
            return job.to_dict()

    def active_job_for_project(self, project_id: str) -> dict[str, Any] | None:
        with self._lock:
            jid = self._active_by_project.get(project_id)
            if jid and jid in self._jobs:
                job = self._jobs[jid]
                if not job.finished:
                    job.elapsed_s = time.monotonic() - job.created_at_mono
                    return job.to_dict()
            return None

    def cancel_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None
            if job.finished:
                return job.to_dict()
            job.cancel_event.set()
            job.logs.append("Cancellation requested by user.")
            job.status_message = "Cancelling indexing job…"
            return job.to_dict()

    def _update(
        self,
        job: IndexJob,
        *,
        stage: str | None = None,
        status_message: str | None = None,
        percent: float | None = None,
        eta_s: float | None = None,
        log: str | None = None,
    ) -> None:
        with self._lock:
            job.elapsed_s = time.monotonic() - job.created_at_mono
            if stage is not None:
                job.stage = stage
            if status_message is not None:
                job.status_message = self._redactor.redact(status_message)
            if percent is not None:
                job.percent = percent
            if eta_s is not None:
                job.eta_s = eta_s
            if log:
                job.logs.append(self._redactor.redact(log))

    def start_job(
        self,
        project: ProjectRecord,
        *,
        fetch_fn: Callable[[IndexJob], dict[str, Any]] | None = None,
        incremental: bool = False,
        files_hint: int = 0,
        bytes_hint: int = 0,
    ) -> IndexJob:
        """Start an asynchronous indexing job for `project` (1 active job per project)."""
        with self._lock:
            existing_jid = self._active_by_project.get(project.id)
            if existing_jid and existing_jid in self._jobs and not self._jobs[existing_jid].finished:
                raise RuntimeError(f"Indexing job already active for project '{project.id}'.")

            jid = f"job-{uuid.uuid4().hex[:12]}"
            job = IndexJob(
                job_id=jid,
                project_id=project.id,
                files_seen=max(0, files_hint),
                status_message="Queued for indexing…",
            )
            self._jobs[jid] = job
            self._active_by_project[project.id] = jid
            project.status = "indexing"
            project.error_message = None
            self._store.upsert_project(project)

        th = threading.Thread(
            target=self._run_worker,
            args=(job, project, fetch_fn, incremental, bytes_hint),
            name=f"repolens-{jid}",
            daemon=True,
        )
        th.start()
        return job

    def _run_worker(
        self,
        job: IndexJob,
        project: ProjectRecord,
        fetch_fn: Callable[[IndexJob], dict[str, Any]] | None,
        incremental: bool,
        bytes_hint: int,
    ) -> None:
        db_dir = self._store.project_db_dir(project.id)
        try:
            if fetch_fn is not None:
                self._update(
                    job,
                    stage="fetching",
                    percent=10.0,
                    status_message="Fetching repository files…",
                    log="Starting source intake fetch step.",
                )
                fetch_meta = fetch_fn(job)
                if fetch_meta.get("git_commit"):
                    project.git_commit = str(fetch_meta["git_commit"])
                if fetch_meta.get("ref") and not project.branch:
                    project.branch = str(fetch_meta["ref"])

            if job.cancel_event.is_set():
                raise IntakeError("CANCELLED", "Indexing cancelled by user.", status_code=499)

            ws_path = Path(project.workspace_path)
            if not ws_path.exists():
                raise IntakeError(
                    "WORKSPACE_MISSING",
                    f"Source path no longer exists: {ws_path}",
                    status_code=404,
                )

            self._update(
                job,
                stage="scanning",
                percent=25.0,
                status_message="Scanning workspace and checking ignores…",
                log=f"Scanning source root {ws_path}",
            )
            if job.cancel_event.is_set():
                raise IntakeError("CANCELLED", "Indexing cancelled by user.", status_code=499)

            # Estimate initial ETA conservatively from ~150 KB/s baseline before KLOC/s is observed
            if bytes_hint > 0:
                job.eta_s = max(1.0, bytes_hint / 300_000.0)

            self._update(
                job,
                stage="parsing",
                percent=45.0,
                status_message=(
                    f"Parsing {job.files_seen or 'source'} files and extracting symbols…"
                ),
                log="Running RepoLens index_codebase (providers=native,naive_name, jobs=auto).",
            )

            cfg = IndexConfig(
                target_path=ws_path,
                out_dir=db_dir,
                providers=("native", "naive_name"),
                jobs="auto",
                incremental=incremental,
            )
            res = index_codebase(cfg)
            rpt = res.report

            if job.cancel_event.is_set():
                raise IntakeError("CANCELLED", "Indexing cancelled by user.", status_code=499)

            timings = rpt.get("timings_ms", {})
            files_seen = int(rpt.get("files_seen", 0))
            files_parsed = int(rpt.get("files_parsed", 0))
            files_partial = int(rpt.get("files_partial", 0))
            files_skipped = int(rpt.get("files_skipped", 0))
            kloc_sec = float(rpt.get("throughput", {}).get("kloc_per_sec", 0.0) or 0.0)

            with self._lock:
                job.files_seen = files_seen
                job.files_parsed = files_parsed
                job.files_partial = files_partial
                job.files_skipped = files_skipped

            self._update(
                job,
                stage="resolving",
                percent=70.0,
                eta_s=(1.5 if kloc_sec > 0 else 2.5),
                status_message=(
                    f"Parsed {files_parsed:,} of {files_seen:,} files · resolving relationships…"
                ),
                log=f"Core index finished in {timings.get('total', 0)} ms ({kloc_sec:.2f} KLOC/s).",
            )

            if job.cancel_event.is_set():
                raise IntakeError("CANCELLED", "Indexing cancelled by user.", status_code=499)

            with SQLiteStore(res.db_path) as sql_store:
                graph = load_graph_for_edge_view(sql_store, edge_view="native")

            self._update(
                job,
                stage="building_search_index",
                percent=85.0,
                eta_s=0.8,
                status_message="Building offline BM25F search and graph index…",
                log="Building RetrievalIndex and FunctionGraphAdj cache.",
            )
            cache_dir = db_dir / "retrieval_cache"
            idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=cache_dir)
            FunctionGraphAdj.build(graph, idx, edge_view="native")

            if job.cancel_event.is_set():
                raise IntakeError("CANCELLED", "Indexing cancelled by user.", status_code=499)

            self._update(
                job,
                stage="computing_overview",
                percent=95.0,
                eta_s=0.3,
                status_message="Computing project overview metrics and warnings…",
                log="Computing project card and resolution dashboard.",
            )
            pcard = build_project_card(graph)

            fn_cnt = sum(1 for n in graph.nodes if n.kind == NodeKind.FUNCTION)
            edge_cnt = len(graph.edges)
            call_edges = [e for e in graph.edges if e.kind == EdgeKind.CALLS]
            res_calls = sum(1 for e in call_edges if e.status == EdgeStatus.RESOLVED)
            res_pct = round(100.0 * res_calls / len(call_edges), 1) if call_edges else 0.0

            langs = sorted(
                d for d in pcard.get("languages", {}) if d != "unknown"
            )
            non_text_files = sum(1 for f in graph.files if f.language != "text")
            warnings: list[str] = []
            if files_seen == 0:
                warnings.append("No indexable files remained after ignore rules.")
            elif non_text_files == 0:
                warnings.append(
                    "Only Tier-0 text files found; supported semantic languages are Python, JavaScript, TypeScript, Java, Go, C, and C++."
                )
            if files_partial > 0:
                warnings.append(
                    f"{files_partial} file(s) had syntax errors (partial parse); symbols in those files may be incomplete."
                )
            if any(lg in ("c", "cpp") for lg in langs):
                warnings.append(
                    "C/C++ call resolution is experimental (macros are not expanded)."
                )
            if files_skipped > 0:
                reasons = Counter(d.reason_code for d in graph.diagnostics if d.severity != "error")
                top_reasons = ", ".join(f"{k} ({v})" for k, v in reasons.most_common(3))
                warnings.append(
                    f"{files_skipped} file(s) skipped during ingestion"
                    + (f": {top_reasons}." if top_reasons else ".")
                )

            summary = (
                f"Indexed {files_parsed:,} files · {len(langs)} language(s) · "
                f"{fn_cnt:,} functions · {edge_cnt:,} relationships · "
                f"{res_pct:.0f}% of calls resolved"
            )

            project.db_path = str(res.db_path)
            project.languages = langs
            project.files_count = len(graph.files)
            project.functions_count = fn_cnt
            project.edges_count = edge_cnt
            project.resolved_calls_pct = res_pct
            project.clean_parse_rate = float(pcard.get("clean_parse_rate", 1.0))
            project.warnings = warnings
            project.status = "ready"
            project.error_message = None
            self._store.upsert_project(project)

            if self._on_project_ready is not None:
                self._on_project_ready(project.id)

            with self._lock:
                job.functions_count = fn_cnt
                job.edges_count = edge_cnt
                job.resolved_calls_pct = res_pct
                job.warnings = warnings
                job.summary_text = summary
                job.percent = 100.0
                job.eta_s = 0.0
                job.stage = "ready"
                job.status_message = summary
                job.elapsed_s = time.monotonic() - job.created_at_mono
                job.finished = True
                job.logs.append(summary)

        except IntakeError as exc:
            is_cancel = exc.code == "CANCELLED"
            msg = self._redactor.redact(exc.message)
            self._cleanup_failed_project(project)
            with self._lock:
                job.stage = "cancelled" if is_cancel else "failed"
                job.error_code = exc.code
                job.error_message = msg
                job.status_message = msg
                job.eta_s = None
                job.elapsed_s = time.monotonic() - job.created_at_mono
                job.finished = True
                job.logs.append(f"[{job.stage.upper()}] {msg}")
        except Exception as exc:
            msg = self._redactor.redact(f"Indexing failed: {exc}")
            self._cleanup_failed_project(project)
            with self._lock:
                job.stage = "failed"
                job.error_code = "INDEX_FAILED"
                job.error_message = msg
                job.status_message = msg
                job.eta_s = None
                job.elapsed_s = time.monotonic() - job.created_at_mono
                job.finished = True
                job.logs.append(f"[FAILED] {msg}")
        finally:
            with self._lock:
                if self._active_by_project.get(project.id) == job.job_id:
                    self._active_by_project.pop(project.id, None)

    def _cleanup_failed_project(self, project: ProjectRecord) -> None:
        """Remove partial DB and copied upload/github workspace on cancel or failure."""
        if (
            project.source_type in ("upload", "github")
            and project.status == "indexing"
            and not Path(project.db_path or "").is_file()
        ):
            self._store.delete_project(project.id)
            return
        # Clean partial DB artifacts only if db didn't previously exist cleanly
        db_dir = self._store.dbs_dir / project.id
        if db_dir.exists() and project.status != "ready":
            shutil.rmtree(db_dir, ignore_errors=True)
        project.status = "failed"
        self._store.upsert_project(project)
