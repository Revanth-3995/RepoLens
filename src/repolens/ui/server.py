"""FastAPI backend for RepoLens UI v1: landing, 3 intake paths, jobs, Q&A workspace, security guards."""

from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import json
import os
import secrets
import shutil
import threading
import time
import urllib.parse
from collections import Counter, deque
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import (
    HTMLResponse,
    JSONResponse,
    RedirectResponse,
    Response,
    StreamingResponse,
)
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from repolens import __version__
from repolens.ask import answer_question, generate_example_questions, router_rules_hash
from repolens.ask.hybrid_rag import (
    evaluate_retrieval_systems,
    hybrid_search,
    resolve_followup_question,
)
from repolens.ask.ollama_client import (
    DEFAULT_OLLAMA_URL,
    PROMPT_PRESETS,
    build_grounded_ask_prompt,
    check_ollama_health,
    run_ollama_completion,
    stream_ollama_completion,
    synthesize_document_draft,
    synthesize_evidence_answer,
    validate_ollama_url,
)
from repolens.comprehend import (
    build_file_card,
    build_function_card,
    build_line_card,
    build_module_card,
    build_project_card,
    render_card_markdown,
)
from repolens.comprehend.docs_studio import generate_studio_document
from repolens.comprehend.wiki import (
    build_in_app_wiki_catalog,
    generate_repo_wiki,
    get_in_app_wiki_page,
)
from repolens.config import IndexConfig
from repolens.evidence.builder import build_evidence_bundle
from repolens.evidence.render import render_bundle_markdown
from repolens.features.schema import feature_schema_hash
from repolens.graph.enums import EdgeKind, NodeKind, ParseStatus
from repolens.graph.ir import GraphIR
from repolens.knowledge_roles import file_scope
from repolens.learn.architecture import (
    build_diagram,
    build_guided_learning_path,
    detect_technology_profile,
    infer_layers,
    trace_request_flows,
)
from repolens.learn.artifacts import analyze_artifacts
from repolens.learn.content import compute_learn_content_hash, get_content_stats, load_yaml_pack
from repolens.learn.design import (
    build_scale_it_drills,
    detect_building_blocks,
    list_concept_notes,
    map_design_prompts,
)
from repolens.learn.diff_stale import analyze_workspace_diff_and_stale_docs
from repolens.learn.explain_back import evaluate_explain_back
from repolens.learn.explain_file import build_file_lesson, build_module_lesson
from repolens.learn.explain_function import build_class_lesson, build_function_lesson
from repolens.learn.explain_line import explain_lines
from repolens.learn.impact import (
    analyze_git_impact,
    analyze_target_blast_radius,
    check_workspace_staleness,
    compute_fragile_files,
)
from repolens.learn.interview import (
    build_mock_session,
    build_walkthrough,
    select_project_questions,
)
from repolens.learn.quiz import build_quiz_session
from repolens.learn.rules import analyze_findings, build_vibe_checklist
from repolens.learn.store import LearnStore
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.dense import (
    CANDIDATE_DENSE_MODELS,
    DEFAULT_DENSE_MODEL,
    DenseIndex,
    detect_dense_availability,
)

if TYPE_CHECKING:
    from repolens.rank.learners import TrainedRanker
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.store.sqlite_store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view
from repolens.ui.intake import (
    DEFAULT_UPLOAD_MAX_BYTES,
    DEFAULT_UPLOAD_MAX_FILES,
    GitHubClient,
    IntakeError,
    UploadManager,
    client_filter_config,
    extract_zip_safely,
    parse_github_url,
    pick_local_folder,
    scan_local_path,
)
from repolens.ui.jobs import IndexJobManager
from repolens.ui.security import (
    GitHubTokenStore,
    OAuthStateStore,
    SecretRedactor,
    SlidingWindowRateLimiter,
    is_valid_host_header,
    is_valid_origin,
    parse_multipart_form_data,
    safe_canonical_file,
)
from repolens.ui.storage import ProjectRecord, ProjectStore, default_data_dir

_STATIC_DIR = Path(__file__).resolve().parent / "static"
_DEMO_SOURCE_DIR = Path(__file__).resolve().parent.parent / "demo_repo"

_CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)


class _ProjectCacheEntry:
    """In-memory loaded GraphIR, RetrievalIndex, and FunctionGraphAdj cache per edge view."""

    def __init__(self, project_id: str, db_path: Path, workspace_path: Path | None) -> None:
        self.project_id = project_id
        self.db_path = db_path
        self.workspace_path = workspace_path
        self._lock = threading.RLock()
        self.views: dict[str, tuple[GraphIR, RetrievalIndex, FunctionGraphAdj]] = {}
        self.dense_index: DenseIndex | None = None

    def get_dense_index(self, g: GraphIR, idx: RetrievalIndex) -> DenseIndex | None:
        with self._lock:
            if self.dense_index is not None and self.dense_index.graph_hash == g.snapshot.graph_hash:
                return self.dense_index
            ok, _ = detect_dense_availability()
            if not ok:
                return None
            cache_dir = self.db_path.parent / "retrieval_cache"
            try:
                d_idx, _ = DenseIndex.load_or_build(
                    g.snapshot.graph_hash,
                    idx.docs,
                    cache_dir=cache_dir,
                    model_id=DEFAULT_DENSE_MODEL,
                    local_files_only=True,
                )
                self.dense_index = d_idx
                return d_idx
            except Exception:
                return None

    def get_view(self, edge_view: str = "native") -> tuple[GraphIR, RetrievalIndex, FunctionGraphAdj]:
        ev = (edge_view or "native").strip()
        with self._lock:
            if ev not in self.views:
                if not self.db_path.is_file():
                    raise FileNotFoundError(f"Database missing: {self.db_path}")
                with SQLiteStore(self.db_path) as store:
                    g = load_graph_for_edge_view(store, edge_view=ev)
                if self.workspace_path is not None and not g.snapshot.root_path:
                    object.__setattr__(g.snapshot, "root_path", str(self.workspace_path))
                cache_dir = self.db_path.parent / "retrieval_cache"
                idx, _ = RetrievalIndex.load_or_build(g, cache_dir=cache_dir)
                adj = FunctionGraphAdj.build(g, idx, edge_view=ev)
                self.views[ev] = (g, idx, adj)
            return self.views[ev]


class _ServerState:
    """Coordinates loaded projects, security stores, intake, and background indexing."""

    def __init__(
        self,
        *,
        store: ProjectStore,
        offline_mode: bool,
        bound_host: str,
        allow_remote: bool,
        remote_access_token: str | None,
        ranker_model_path: Path | None,
        github_client: GitHubClient | None,
        intake_rate_limit: int,
        enable_history: bool,
        ollama_url: str | None = None,
        ollama_model: str | None = None,
    ) -> None:
        self.store = store
        self.offline_mode = offline_mode
        self.bound_host = bound_host
        self.allow_remote = allow_remote
        self.remote_access_token = remote_access_token
        self.csrf_token = secrets.token_urlsafe(24)
        self.redactor = SecretRedactor()
        if remote_access_token:
            self.redactor.register(remote_access_token)
        self.token_store = GitHubTokenStore(self.redactor, idle_ttl_seconds=1800)
        self.oauth_states = OAuthStateStore(ttl_seconds=600)
        self.github_client = github_client or GitHubClient(redactor=self.redactor)
        self.upload_manager = UploadManager(self.store.staging_dir)
        self.rate_limiter = SlidingWindowRateLimiter(max_requests=intake_rate_limit, window_seconds=60.0)
        self.lock = threading.RLock()
        self.loaded: dict[str, _ProjectCacheEntry] = {}
        self.active_project_id: str | None = None
        self.enable_history = enable_history
        self.history_by_project: dict[str, list[dict[str, Any]]] = {}
        self.ollama_url = (ollama_url or "").strip() or DEFAULT_OLLAMA_URL
        self.ollama_model = (ollama_model or "").strip() or None
        self.ollama_configured = bool(self.ollama_model and not offline_mode)
        self.operating_mode = "local_llm" if self.ollama_configured else "deterministic"
        self.ollama_temperature = 0.2
        self.ollama_num_ctx = 4096
        self.ollama_max_tokens = 512
        self.ollama_top_k = 5
        self.ollama_timeout_s = 35.0
        self.ollama_system_preset = "architect"
        self.ollama_custom_system_prompt = ""
        self.ranker_model: TrainedRanker | None = None
        if ranker_model_path is not None and ranker_model_path.is_file():
            from repolens.rank.learners import TrainedRanker as _TrainedRanker

            self.ranker_model = _TrainedRanker.load(ranker_model_path)

        self.store.cleanup_orphans(max_staging_age_seconds=3600)
        self.jobs = IndexJobManager(self.store, self.redactor, on_project_ready=self.invalidate_project)

    def invalidate_project(self, project_id: str) -> None:
        with self.lock:
            self.loaded.pop(project_id, None)
            self.active_project_id = project_id

    def resolve_project_id(self, project_id: str | None = None) -> str:
        with self.lock:
            pid = project_id or self.active_project_id
            if not pid:
                projects = self.store.list_projects()
                for item in projects:
                    if item.get("status") == "ready":
                        pid = str(item["id"])
                        self.active_project_id = pid
                        break
            if not pid:
                raise HTTPException(status_code=404, detail="No active indexed project selected.")
            return pid

    def get_view(
        self,
        *,
        project_id: str | None = None,
        edge_view: str = "native",
    ) -> tuple[ProjectRecord, GraphIR, RetrievalIndex, FunctionGraphAdj]:
        pid = self.resolve_project_id(project_id)
        rec = self.store.get_project(pid)
        if rec is None:
            raise HTTPException(status_code=404, detail=f"Project not found: {pid}")
        if not rec.db_path or not Path(rec.db_path).is_file():
            raise HTTPException(status_code=409, detail=f"Project '{rec.name}' is not indexed yet (status={rec.status}).")

        with self.lock:
            entry = self.loaded.get(pid)
            if entry is None or entry.db_path != Path(rec.db_path):
                ws = Path(rec.workspace_path) if rec.workspace_path else None
                entry = _ProjectCacheEntry(pid, Path(rec.db_path), ws)
                self.loaded[pid] = entry
        g, idx, adj = entry.get_view(edge_view)
        return rec, g, idx, adj

    def indexed_root(self, rec: ProjectRecord, g: GraphIR) -> Path | None:
        for cand in (g.snapshot.root_path, rec.workspace_path):
            if cand and Path(cand).exists():
                p = Path(cand)
                return p.parent if g.snapshot.input_kind == "single_file" else p
        return None


_T = TypeVar("_T")


def _build_legacy_startup_project(
    store: ProjectStore,
    *,
    db_path: Path | None,
    source_path: Path | None,
    out_dir: Path | None,
) -> ProjectRecord | None:
    """Register direct `--path` / `--db` startup target cleanly in ProjectStore."""
    if db_path is not None and db_path.is_file():
        with SQLiteStore(db_path) as s:
            snap = s.load_snapshot()
            assert s._conn is not None
            files_cnt = int(
                s._conn.execute(
                    "SELECT COUNT(*) FROM files WHERE snapshot_id = ?", (snap.id,)
                ).fetchone()[0]
            )
            fn_cnt = int(
                s._conn.execute(
                    "SELECT COUNT(*) FROM nodes WHERE snapshot_id = ? AND kind = 'function'",
                    (snap.id,),
                ).fetchone()[0]
            )
            edges_cnt = int(
                s._conn.execute(
                    "SELECT COUNT(*) FROM edges WHERE snapshot_id = ?", (snap.id,)
                ).fetchone()[0]
            )
            lang_rows = s._conn.execute(
                "SELECT DISTINCT language FROM files WHERE snapshot_id = ?", (snap.id,)
            ).fetchall()
            langs = sorted(
                str(r[0]) for r in lang_rows if r[0] and r[0] not in ("unknown", "text")
            )
        ws = str(source_path.resolve()) if source_path else (snap.root_path or "")
        rec = ProjectRecord(
            id=f"startup-{snap.graph_hash[:10]}",
            name=snap.root_name or (source_path.name if source_path else db_path.parent.name),
            source_type="local" if ws else "db",
            source_detail=ws or str(db_path.resolve()),
            workspace_path=ws,
            db_path=str(db_path.resolve()),
            git_commit=snap.git_commit,
            languages=langs,
            files_count=files_cnt,
            functions_count=fn_cnt,
            edges_count=edges_cnt,
            resolved_calls_pct=0.0,
            status="ready",
        )
        store.upsert_project(rec)
        return rec

    if source_path is not None:
        target_out = out_dir or store.project_db_dir("startup-src")
        target_out.mkdir(parents=True, exist_ok=True)
        res = index_codebase(
            IndexConfig(
                target_path=source_path.resolve(),
                out_dir=target_out,
                providers=("native", "naive_name"),
                jobs="auto",
            )
        )
        return _build_legacy_startup_project(
            store, db_path=res.db_path, source_path=source_path, out_dir=target_out
        )
    return None


class _SecurityASGIMiddleware:
    """Pure ASGI security middleware (Host, Origin, Remote token, CSRF, Rate-limit, CSP headers).

    Implemented directly at ASGI layer instead of Starlette BaseHTTPMiddleware so both
    async Uvicorn and synchronous coroutine ASGI harnesses execute cleanly with zero overhead.
    """

    def __init__(self, app: ASGIApp, *, state: _ServerState) -> None:
        self.app = app
        self.state = state

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        hdrs: dict[str, str] = {}
        for k_b, v_b in scope.get("headers", ()):
            hdrs[k_b.decode("latin-1").lower()] = v_b.decode("latin-1")

        host_hdr = hdrs.get("host")
        if not is_valid_host_header(
            host_hdr, bound_host=self.state.bound_host, allow_remote=self.state.allow_remote
        ):
            await JSONResponse(status_code=403, content={"detail": "Forbidden Host header."})(
                scope, receive, send
            )
            return

        path = str(scope.get("path", ""))
        method = str(scope.get("method", "GET")).upper()
        qstr = (scope.get("query_string") or b"").decode("latin-1")

        if self.state.allow_remote and self.state.remote_access_token :
            cookie_hdr = hdrs.get("cookie", "")
            cookie_tok = ""
            for part in cookie_hdr.split(";"):
                kv = part.strip().split("=", 1)
                if len(kv) == 2 and kv[0].strip() == "repolens_access":
                    cookie_tok = kv[1].strip()
                    break
            q_tok = ""
            for pair in qstr.split("&"):
                kv = pair.split("=", 1)
                if len(kv) == 2 and kv[0] == "token":
                    q_tok = kv[1]
                    break
            supplied = hdrs.get("x-repolens-access") or cookie_tok or q_tok
            if not secrets.compare_digest(supplied, self.state.remote_access_token):
                await JSONResponse(
                    status_code=401,
                    content={"detail": "Valid X-RepoLens-Access token required for remote server."},
                )(scope, receive, send)
                return

        if path.startswith("/api"):
            origin = hdrs.get("origin") or hdrs.get("referer")
            if origin and not is_valid_origin(
                origin, bound_host=self.state.bound_host, allow_remote=self.state.allow_remote
            ):
                await JSONResponse(
                    status_code=403,
                    content={"detail": "Cross-origin browser request blocked."},
                )(scope, receive, send)
                return

            if method in ("POST", "PUT", "PATCH", "DELETE"):
                csrf_hdr = hdrs.get("x-repolens-csrf", "")
                if not csrf_hdr or not secrets.compare_digest(csrf_hdr, self.state.csrf_token):
                    await JSONResponse(
                        status_code=403,
                        content={"detail": "Missing or invalid X-RepoLens-CSRF token."},
                    )(scope, receive, send)
                    return

            if path.startswith("/api/v1/intake"):
                client_tuple = scope.get("client")
                client_key = str(client_tuple[0]) if client_tuple else "local"
                ok, retry_after = self.state.rate_limiter.check(client_key)
                if not ok:
                    await JSONResponse(
                        status_code=429,
                        content={
                            "detail": "Rate limit exceeded for intake requests.",
                            "retry_after_s": retry_after,
                        },
                        headers={"Retry-After": str(int(max(1, retry_after)))},
                    )(scope, receive, send)
                    return

        async def _send_with_headers(message: Message) -> None:
            if message.get("type") == "http.response.start":
                raw_hdrs = list(message.get("headers", []))
                present = {k.lower() for k, _ in raw_hdrs}
                sec_headers = [
                    (b"content-security-policy", _CSP_POLICY.encode("latin-1")),
                    (b"referrer-policy", b"no-referrer"),
                    (b"x-content-type-options", b"nosniff"),
                    (b"cache-control", b"no-store"),
                ]
                for hk, hv in sec_headers:
                    if hk not in present:
                        raw_hdrs.append((hk, hv))
                message = {**message, "headers": raw_hdrs}
            await send(message)

        await self.app(scope, receive, _send_with_headers)


def create_ui_app(
    db_path: Path | None = None,
    *,
    source_path: Path | None = None,
    out_dir: Path | None = None,
    background_index: bool = False,
    data_dir: Path | None = None,
    offline: bool | None = None,
    bound_host: str = "127.0.0.1",
    allow_remote: bool = False,
    remote_access_token: str | None = None,
    ranker_model_path: Path | None = None,
    github_client: GitHubClient | None = None,
    intake_rate_limit: int = 180,
    enable_history: bool = False,
    ollama_url: str | None = None,
    ollama_model: str | None = None,
) -> FastAPI:
    """Create the offline-first, security-hardened FastAPI UI application."""
    env_off = os.environ.get("REPOLENS_OFFLINE", "").strip().lower() in ("1", "true", "yes", "on")
    if offline is not None:
        offline_mode = bool(offline) or env_off
    elif db_path is not None or source_path is not None:
        offline_mode = True
    else:
        offline_mode = env_off

    if data_dir is not None:
        resolved_data_dir = data_dir.expanduser().resolve()
    elif db_path is not None or source_path is not None or out_dir is not None:
        base = out_dir or (db_path.parent if db_path else source_path)
        assert base is not None
        resolved_data_dir = (base.parent / ".repolens_ui_state") if base.is_file() else (base / ".repolens_ui_state")
    else:
        resolved_data_dir = default_data_dir()

    store = ProjectStore(resolved_data_dir)
    state = _ServerState(
        store=store,
        offline_mode=offline_mode,
        bound_host=bound_host,
        allow_remote=allow_remote,
        remote_access_token=remote_access_token,
        ranker_model_path=ranker_model_path,
        github_client=github_client,
        intake_rate_limit=intake_rate_limit,
        enable_history=enable_history,
        ollama_url=ollama_url,
        ollama_model=ollama_model,
    )

    startup_proj = _build_legacy_startup_project(
        store, db_path=db_path, source_path=source_path, out_dir=out_dir
    )
    if startup_proj is not None:
        state.active_project_id = startup_proj.id

    app = FastAPI(title="RepoLens", version=__version__, docs_url=None, redoc_url=None)
    app.state.repolens_state = state
    app.add_middleware(_SecurityASGIMiddleware, state=state)

    static_mimes = {
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".html": "text/html; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".json": "application/json",
    }

    @app.get("/static/{asset:path}")
    async def ui_static(asset: str) -> Response:
        if ".." in asset or asset.startswith(("/", "\\")) or ":" in asset:
            raise HTTPException(status_code=403, detail="Path traversal blocked.")
        canon_static = _STATIC_DIR.resolve()
        target = (canon_static / asset).resolve(strict=False)
        try:
            target.relative_to(canon_static)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail="Path traversal blocked.") from exc
        if not target.is_file():
            raise HTTPException(status_code=404, detail="Static asset not found.")
        mime = static_mimes.get(target.suffix.lower(), "application/octet-stream")
        return Response(content=target.read_bytes(), media_type=mime)

    # ------------------------------------------------------------------
    # Marketing Website (/), Studio (/app), Documentation (/docs), GitHub (/github)
    # ------------------------------------------------------------------
    verified_github_url = "https://github.com/Revanth-3995/RepoLens"

    def _serve_html_asset(asset_name: str, request: Request) -> HTMLResponse:
        if state.allow_remote and state.remote_access_token:
            tok_q = request.query_params.get("token")
            tok_h = request.headers.get("x-repolens-access") or request.cookies.get("repolens_access")
            if not secrets.compare_digest(tok_q or tok_h or "", state.remote_access_token):
                return HTMLResponse(
                    "<!doctype html><html><body><h1>401 Access token required</h1>"
                    "<p>Provide ?token=&lt;startup-token&gt; to open remote RepoLens UI.</p></body></html>",
                    status_code=401,
                )

        target_file = _STATIC_DIR / asset_name
        if not target_file.is_file():
            raise HTTPException(status_code=500, detail=f"Missing vendored UI {asset_name}")
        raw_html = target_file.read_text(encoding="utf-8")
        cfg_json = json.dumps(
            {
                "version": __version__,
                "offline": state.offline_mode,
                "initial_project_id": state.active_project_id,
                "has_ranker_model": state.ranker_model is not None,
                "router_rules_hash": router_rules_hash(),
                "feature_schema_hash": feature_schema_hash(),
            }
        )
        # Escape `<` inside attribute/script safety cleanly
        cfg_safe = cfg_json.replace("<", "\\u003c").replace("&", "\\u0026")
        rendered = raw_html.replace("__REPOLENS_CSRF__", state.csrf_token).replace(
            "__REPOLENS_CONFIG__", cfg_safe.replace('"', "&quot;")
        )
        resp = HTMLResponse(rendered)
        if state.allow_remote and state.remote_access_token and secrets.compare_digest(request.query_params.get("token") or "", state.remote_access_token):
            resp.set_cookie(
                key="repolens_access",
                value=state.remote_access_token,
                httponly=True,
                samesite="lax",
            )
        return resp

    @app.get("/", response_class=HTMLResponse)
    async def ui_website_home(request: Request) -> HTMLResponse:
        return _serve_html_asset("website.html", request)

    @app.get("/app", response_class=HTMLResponse)
    async def ui_studio_app(request: Request) -> HTMLResponse:
        return _serve_html_asset("index.html", request)

    @app.get("/studio")
    async def ui_studio_redirect(request: Request) -> Response:
        dest = "/app"
        if request.url.query:
            dest = f"/app?{request.url.query}"
        return Response(status_code=307, headers={"Location": dest})

    @app.get("/docs", response_class=HTMLResponse)
    async def ui_docs_hub(request: Request) -> HTMLResponse:
        return _serve_html_asset("docs.html", request)

    @app.get("/docs.html", include_in_schema=False)
    async def ui_docs_legacy(request: Request) -> Response:
        destination = "/docs" + (f"?{request.url.query}" if request.url.query else "")
        return RedirectResponse(destination, status_code=307)

    @app.get("/github")
    async def ui_github_link() -> Response:
        if state.offline_mode:
            return HTMLResponse(
                "<!doctype html><html lang='en'><head><meta charset='utf-8'/>"
                "<title>RepoLens Source — Offline Mode</title>"
                "<script src='/static/theme.js'></script>"
                "<link rel='stylesheet' href='/static/tokens.css'/>"
                "<link rel='stylesheet' href='/static/website.css'/></head>"
                "<body class='offline-gh-page'><main class='container offline-gh-card'>"
                "<h1>Offline Mode Active</h1>"
                "<p>External redirects are disabled under <code>--offline</code>. "
                "The upstream repository is <code>Revanth-3995/RepoLens</code> on GitHub.</p>"
                "<p><a class='btn btn-primary btn-sm' href='/'>Back to Website</a> "
                "<a class='btn btn-ghost btn-sm' href='/app'>Open Studio</a></p>"
                "</main></body></html>"
            )
        return Response(status_code=302, headers={"Location": verified_github_url})

    @app.exception_handler(404)
    async def ui_not_found_handler(request: Request, exc: HTTPException) -> Response:
        path = request.url.path or ""
        if path.startswith("/api") or path.startswith("/static"):
            return JSONResponse(status_code=404, content={"detail": getattr(exc, "detail", "Not Found")})
        return HTMLResponse(
            "<!doctype html><html lang='en'><head><meta charset='utf-8'/>"
            "<title>Page Not Found — RepoLens</title>"
            "<script src='/static/theme.js'></script>"
            "<link rel='stylesheet' href='/static/tokens.css'/>"
            "<link rel='stylesheet' href='/static/website.css'/></head>"
            "<body class='offline-gh-page'><main class='container offline-gh-card'>"
            "<span class='section-kicker'>404 · ROUTE NOT FOUND</span>"
            "<h1>This RepoLens page does not exist.</h1>"
            "<p>Return to the RepoLens product overview, launch the workspace Studio, or read documentation.</p>"
            "<p class='hero-cta-row'>"
            "<a class='btn btn-primary btn-sm' href='/'>Product Home</a> "
            "<a class='btn btn-secondary btn-sm' href='/app'>Open Studio</a> "
            "<a class='btn btn-ghost btn-sm' href='/docs'>Documentation</a></p>"
            "</main></body></html>",
            status_code=404,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _fast_dense_check() -> tuple[bool, str]:
        missing = [m for m in ("numpy", "torch", "sentence_transformers") if importlib.util.find_spec(m) is None]
        if missing:
            return False, f"optional [dense] unavailable (missing {', '.join(missing)}); install `repolens[dense]`"
        return True, "ok"

    def _health_payload() -> dict[str, Any]:
        dense_ok, dense_msg = _fast_dense_check()
        payload: dict[str, Any] = {
            "status": "landing",
            "version": __version__,
            "offline": state.offline_mode,
            "analysis_offline": True,
            "github_enabled": not state.offline_mode,
            "llm": bool(state.ollama_configured and state.operating_mode == "local_llm"),
            "operating_mode": state.operating_mode,
            "ollama_enabled": bool(state.ollama_configured),
            "ollama_model": state.ollama_model if state.ollama_configured else None,
            "dense_available": dense_ok,
            "dense_status": dense_msg,
            "dense_model": DEFAULT_DENSE_MODEL,
            "active_project_id": state.active_project_id,
            "has_ranker_model": state.ranker_model is not None,
            "router_rules_hash": router_rules_hash(),
            "feature_schema_hash": feature_schema_hash(),
            "projects_count": len(state.store.list_projects()),
        }
        if state.active_project_id:
            rec = state.store.get_project(state.active_project_id)
            if rec is not None and rec.status == "ready" and Path(rec.db_path).is_file():
                try:
                    _, g, _, _ = state.get_view(project_id=rec.id)
                    payload.update(
                        {
                            "status": "ready",
                            "graph_hash": g.snapshot.graph_hash,
                            "root_name": g.snapshot.root_name,
                            "files_total": len(g.files),
                            "nodes_total": len(g.nodes),
                            "edges_total": len(g.edges),
                        }
                    )
                except Exception:
                    payload["status"] = rec.status
        return payload

    def _stats_payload(project_id: str | None, edge_view: str) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        return {
            "project": rec.to_public_dict(),
            "edge_view": edge_view,
            "card": build_project_card(g),
        }

    def _tree_payload(project_id: str | None, edge_view: str) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        syms_by_file: dict[str, list[dict[str, Any]]] = {}
        for n in sorted(g.nodes, key=lambda x: (x.start_line or 0, x.qualified_name)):
            if n.kind in (NodeKind.MODULE, NodeKind.FILE) or not n.file_id:
                continue
            syms_by_file.setdefault(n.file_id, []).append(
                {
                    "id": n.id,
                    "name": n.name,
                    "qualified_name": n.qualified_name,
                    "kind": n.kind.value,
                    "start_line": n.start_line,
                    "end_line": n.end_line,
                    "is_test": n.is_test,
                }
            )
        files_out = [
            {
                "file_id": f.id,
                "path": f.repo_rel_path,
                "language": f.language,
                "parse_status": f.parse_status.value,
                "loc_code": f.loc_code,
                "is_test": f.is_test,
                "symbols": syms_by_file.get(f.id, []),
            }
            for f in sorted(g.files, key=lambda x: x.repo_rel_path)
        ]
        return {
            "project_id": rec.id,
            "root_name": g.snapshot.root_name,
            "files": files_out,
        }

    def _search_payload(
        *,
        project_id: str | None,
        q: str,
        system: str,
        edge_view: str,
        top_k: int,
        evidence: bool,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        _, g, idx, adj = state.get_view(project_id=project_id, edge_view=edge_view)
        sys_up = system.strip().upper()
        dense_idx: DenseIndex | None = None
        if sys_up == "B5":
            pid = state.resolve_project_id(project_id)
            with state.lock:
                entry = state.loaded.get(pid)
            if entry is not None:
                dense_idx = entry.get_dense_index(g, idx)
            if dense_idx is None:
                sys_up = "B3"
        elif sys_up not in ("B0", "B1", "B2", "B3", "B4", "B4A"):
            sys_up = "B2"
        hits, _ = run_system_query(sys_up, idx, adj, "q_ui", q, top_k=top_k, dense_index=dense_idx)
        results: list[dict[str, Any]] = []
        for h in hits:
            d = idx.docs[idx.doc_idx_by_external[h.doc_id]]
            item: dict[str, Any] = {
                "rank": h.rank,
                "score": round(h.score, 6),
                "doc_id": h.doc_id,
                "node_id": d.node_id,
                "name": d.name,
                "qualified_name": d.qualified_name,
                "file": d.repo_rel_path,
                "start_line": d.start_line,
                "end_line": d.end_line,
                "language": d.language,
                "signature": d.signature,
            }
            if evidence:
                b = build_evidence_bundle(
                    g,
                    idx,
                    query_id="q_ui",
                    query_text=q,
                    system=sys_up,
                    edge_view=edge_view,
                    target_doc_id=h.doc_id,
                    rank=h.rank,
                    score=h.score,
                )
                item["evidence"] = b
                item["evidence_markdown"] = render_bundle_markdown(b)
            results.append(item)
        return {
            "query": q,
            "system": sys_up,
            "edge_view": edge_view,
            "wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "hits": results,
        }

    def _bundle_payload(
        *,
        project_id: str | None,
        q: str,
        doc_id: str,
        system: str,
        edge_view: str,
    ) -> dict[str, Any]:
        _, g, idx, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        if doc_id not in idx.doc_idx_by_external:
            raise HTTPException(status_code=404, detail=f"Unknown doc_id: {doc_id}")
        b = build_evidence_bundle(
            g,
            idx,
            query_id="q_ui",
            query_text=q,
            system=system,
            edge_view=edge_view,
            target_doc_id=doc_id,
            rank=1,
            score=1.0,
        )
        return {"bundle": b, "markdown": render_bundle_markdown(b)}

    def _card_payload(
        *,
        project_id: str | None,
        level: str,
        target: str,
        edge_view: str,
    ) -> dict[str, Any]:
        _, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        lvl = level.strip().lower()
        try:
            if lvl == "line":
                card = build_line_card(g, target=target)
            elif lvl == "function":
                card = build_function_card(g, target=target)
            elif lvl == "file":
                card = build_file_card(g, target=target)
            elif lvl == "module":
                card = build_module_card(g, target=target)
            elif lvl == "project":
                card = build_project_card(g)
            else:
                raise HTTPException(status_code=400, detail=f"Unsupported level: {level}")
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"card": card, "markdown": render_card_markdown(card)}

    def _neighbourhood_payload(
        *,
        project_id: str | None,
        node_id: str,
        depth: int,
        max_nodes: int,
        edge_view: str,
        kinds: str,
        statuses: str,
    ) -> dict[str, Any]:
        _, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        nodes_by_id = {n.id: n for n in g.nodes}
        files_by_id = {f.id: f for f in g.files}
        resolutions = {r.edge_id: r for r in g.edge_resolutions}
        if node_id not in nodes_by_id:
            raise HTTPException(status_code=404, detail=f"Node not found: {node_id}")

        kind_filter = {k.strip().lower() for k in kinds.split(",") if k.strip()}
        status_filter = {s.strip().lower() for s in statuses.split(",") if s.strip()}

        adj_map: dict[str, list[Any]] = {}
        for e in g.edges:
            if e.kind == EdgeKind.CONTAINS:
                continue
            if kind_filter and e.kind.value not in kind_filter:
                continue
            if status_filter and e.status.value not in status_filter:
                continue
            adj_map.setdefault(e.src, []).append(e)
            if e.dst:
                adj_map.setdefault(e.dst, []).append(e)
            for cid in e.candidates:
                adj_map.setdefault(cid, []).append(e)

        visited_nodes: set[str] = {node_id}
        kept_edges: dict[str, Any] = {}
        q_bfs: deque[tuple[str, int]] = deque([(node_id, 0)])
        truncated = False

        while q_bfs:
            cur, d = q_bfs.popleft()
            if d >= depth:
                continue
            for e in sorted(adj_map.get(cur, []), key=lambda x: x.id):
                targets = [e.src]
                if e.dst:
                    targets.append(e.dst)
                else:
                    targets.extend(e.candidates[:3])
                kept_edges[e.id] = e
                for nb in targets:
                    if nb not in visited_nodes:
                        if len(visited_nodes) >= max_nodes:
                            truncated = True
                            break
                        visited_nodes.add(nb)
                        q_bfs.append((nb, d + 1))

        out_nodes = []
        for nid in sorted(visited_nodes):
            nd = nodes_by_id.get(nid)
            if not nd:
                continue
            frec = files_by_id.get(nd.file_id or "")
            out_nodes.append(
                {
                    "id": nd.id,
                    "label": nd.name or nd.qualified_name,
                    "qualified_name": nd.qualified_name,
                    "kind": nd.kind.value,
                    "language": nd.language,
                    "file": frec.repo_rel_path if frec else "",
                    "start_line": nd.start_line,
                    "is_center": nd.id == node_id,
                }
            )
        out_edges = []
        for eid, e in sorted(kept_edges.items()):
            res = resolutions.get(eid)
            dst_ids = [e.dst] if e.dst else list(e.candidates[:3])
            for dst_id in dst_ids:
                if e.src in visited_nodes and dst_id in visited_nodes:
                    out_edges.append(
                        {
                            "id": f"{eid}:{dst_id}",
                            "edge_id": eid,
                            "src": e.src,
                            "dst": dst_id,
                            "kind": e.kind.value,
                            "status": e.status.value,
                            "method": res.method if res else (e.method or ""),
                            "confidence": res.confidence.value
                            if (res and res.confidence)
                            else "low",
                        }
                    )
        return {
            "center_node_id": node_id,
            "depth": depth,
            "max_nodes": max_nodes,
            "truncated": truncated,
            "nodes": out_nodes,
            "edges": out_edges,
        }

    def _source_payload(
        *,
        project_id: str | None,
        file: str,
        start_line: int,
        end_line: int,
        edge_view: str,
        full: bool = False,
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        if root_dir is None:
            raise HTTPException(status_code=404, detail="Indexed source root not available on disk.")
        try:
            fp = safe_canonical_file(root_dir, file)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if not fp.is_file():
            raise HTTPException(status_code=404, detail=f"File not found: {file}")

        norm = file.replace("\\", "/")
        while norm.startswith("./"):
            norm = norm[2:]
        norm = norm.lstrip("/")
        frec = next((f for f in g.files if f.repo_rel_path == norm), None)
        if frec is None:
            raise HTTPException(
                status_code=403,
                detail="Requested file is not in indexed repository snapshot.",
            )

        raw = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        if not raw:
            return {
                "file": frec.repo_rel_path,
                "language": frec.language,
                "parse_status": frec.parse_status.value,
                "partial_warning": (
                    "PARTIAL_PARSE WARNING: Syntax errors encountered in this file."
                    if frec.parse_status == ParseStatus.PARTIAL
                    else None
                ),
                "start_line": 1,
                "end_line": 0,
                "total_lines": 0,
                "full": full,
                "lines": [],
            }
        if full:
            lo = 1
            hi = len(raw)
        else:
            lo = max(1, min(start_line, len(raw)))
            hi = min(len(raw), max(lo, end_line))
        return {
            "file": frec.repo_rel_path,
            "language": frec.language,
            "parse_status": frec.parse_status.value,
            "partial_warning": (
                "PARTIAL_PARSE WARNING: Syntax errors encountered in this file."
                if frec.parse_status == ParseStatus.PARTIAL
                else None
            ),
            "start_line": lo,
            "end_line": hi,
            "total_lines": len(raw),
            "full": full,
            "lines": [{"line": ln, "text": raw[ln - 1]} for ln in range(lo, hi + 1)],
        }

    def _ask_payload(project_id: str, body: dict[str, Any]) -> dict[str, Any]:
        question = str(body.get("question", "")).strip()
        if not question:
            raise HTTPException(status_code=400, detail="Question must not be empty.")
        edge_view = str(body.get("edge_view", "native"))
        system = str(body.get("system", "auto"))
        selected_node_id = body.get("selected_node_id")
        search_instead = bool(body.get("search_instead", False))
        top_k = max(1, min(20, int(body.get("top_k", 10))))
        history = body.get("history") if isinstance(body.get("history"), list) else None
        effective_q, followup_note = (
            (question, None)
            if selected_node_id
            else resolve_followup_question(question, history)
        )

        rec, g, idx, adj = state.get_view(project_id=project_id, edge_view=edge_view)
        session_target = body.get("session_target") if history else None
        dense_idx: DenseIndex | None = None
        if system.strip().upper() == "B5":
            with state.lock:
                entry = state.loaded.get(rec.id)
            if entry is not None:
                dense_idx = entry.get_dense_index(g, idx)

        ans = answer_question(
            g,
            idx,
            adj,
            effective_q,
            edge_view=edge_view,
            system=system,
            selected_node_id=(str(selected_node_id) if selected_node_id else None),
            session_target=(str(session_target) if session_target else None),
            search_instead=search_instead,
            dense_index=dense_idx,
            ranker_model=state.ranker_model,
            db_path=Path(rec.db_path),
            top_k=top_k,
        )
        ans["original_question"] = question
        if followup_note:
            ans["followup_note"] = followup_note
        if state.enable_history:
            hist = state.history_by_project.setdefault(rec.id, [])
            hist.append(
                {
                    "question": question,
                    "intent": ans["intent"],
                    "how_i_read_it": ans["how_i_read_it"],
                    "wall_ms": ans["wall_ms"],
                }
            )
            if len(hist) > 50:
                del hist[:-50]
        return ans

    def _require_online_github() -> None:
        if state.offline_mode:
            raise HTTPException(
                status_code=404,
                detail="GitHub intake is disabled in offline mode (--offline or REPOLENS_OFFLINE=1).",
            )

    def _gh_session_id(request: Request) -> str | None:
        return request.headers.get("x-repolens-session") or request.cookies.get("repolens_gh_session")

    def _intake_err(exc: IntakeError) -> HTTPException:
        return HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": state.redactor.redact(exc.message), **exc.detail},
        )

    # ------------------------------------------------------------------
    # v1 Health & Intake Config
    # ------------------------------------------------------------------
    @app.get("/api/v1/health")
    @app.get("/api/health")
    async def api_health() -> dict[str, Any]:
        return _health_payload()

    @app.get("/api/v1/intake/config")
    async def api_intake_config() -> dict[str, Any]:
        cfg = client_filter_config()
        cfg["offline"] = state.offline_mode
        return cfg

    # ------------------------------------------------------------------
    # v1 Projects Registry & Demo
    # ------------------------------------------------------------------
    @app.get("/api/v1/projects")
    async def api_list_projects() -> dict[str, Any]:
        items = state.store.list_projects()
        return {
            "projects": items,
            "active_project_id": state.active_project_id,
            "total_disk_bytes": sum(int(p.get("disk_bytes", 0)) for p in items),
        }

    @app.post("/api/v1/projects/demo")
    async def api_demo_project(sync: bool = Query(False)) -> dict[str, Any]:
        if not _DEMO_SOURCE_DIR.is_dir():
            raise HTTPException(status_code=404, detail="Bundled demo_repo is missing from package.")
        # Reuse existing ready demo project if already indexed cleanly
        for p in state.store.list_projects():
            if p.get("source_type") == "demo" and p.get("status") == "ready" and Path(str(p.get("db_path", ""))).is_file():
                rec = state.store.touch_opened(str(p["id"]))
                assert rec is not None
                state.active_project_id = rec.id
                return {"project": rec.to_public_dict(), "job": None}

        pid = state.store.new_project_id("demo")
        rec = ProjectRecord(
            id=pid,
            name="demo_repo (bundled sample)",
            source_type="demo",
            source_detail="Bundled offline Python/Go/JavaScript sample",
            workspace_path=str(_DEMO_SOURCE_DIR.resolve()),
            db_path="",
            status="queued",
        )
        state.store.upsert_project(rec)
        state.active_project_id = pid
        job = state.jobs.start_job(rec, files_hint=5)
        if sync:
            while not job.finished:
                await asyncio.sleep(0.05)
            refreshed = state.store.get_project(pid)
            return {
                "project": (refreshed.to_public_dict() if refreshed else rec.to_public_dict()),
                "job": state.jobs.get_job(job.job_id),
            }
        return {"project": rec.to_public_dict(), "job": job.to_dict()}

    @app.post("/api/v1/projects/{project_id}/open")
    async def api_open_project(project_id: str) -> dict[str, Any]:
        rec = state.store.touch_opened(project_id)
        if rec is None:
            raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")
        state.active_project_id = project_id
        # Warm cache in background so clicking Open returns immediately
        if rec.db_path and Path(rec.db_path).is_file() and rec.status == "ready":
            def _warm() -> None:
                with contextlib.suppress(Exception):
                    state.get_view(project_id=project_id)

            threading.Thread(target=_warm, daemon=True).start()
        return {"project": rec.to_public_dict()}

    @app.patch("/api/v1/projects/{project_id}")
    async def api_rename_project(project_id: str, request: Request) -> dict[str, Any]:
        body = await request.json()
        new_name = str(body.get("name", "")).strip()
        try:
            rec = state.store.rename_project(project_id, new_name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if rec is None:
            raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")
        return {"project": rec.to_public_dict()}

    @app.delete("/api/v1/projects/{project_id}")
    async def api_delete_project(project_id: str) -> dict[str, Any]:
        if state.jobs.active_job_for_project(project_id) is not None:
            raise HTTPException(status_code=409, detail="Cannot delete a project while indexing is active; cancel job first.")
        ok = state.store.delete_project(project_id)
        if not ok:
            raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")
        with state.lock:
            state.loaded.pop(project_id, None)
            if state.active_project_id == project_id:
                state.active_project_id = None
        return {"deleted": project_id}

    @app.post("/api/v1/projects/clear")
    async def api_clear_projects() -> dict[str, Any]:
        for p in state.store.list_projects():
            if state.jobs.active_job_for_project(str(p["id"])) is not None:
                raise HTTPException(status_code=409, detail="Cancel active indexing jobs before clearing projects.")
        cnt = state.store.clear_all()
        with state.lock:
            state.loaded.clear()
            state.active_project_id = None
        return {"cleared": cnt}

    @app.post("/api/v1/projects/{project_id}/reindex")
    async def api_reindex_project(project_id: str) -> dict[str, Any]:
        rec = state.store.get_project(project_id)
        if rec is None:
            raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")
        if not rec.workspace_path or not Path(rec.workspace_path).exists():
            raise HTTPException(status_code=400, detail="Source workspace path is no longer present on disk.")
        try:
            job = state.jobs.start_job(
                rec,
                incremental=(rec.source_type == "local"),
                files_hint=rec.files_count,
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"project": rec.to_public_dict(), "job": job.to_dict()}

    # ------------------------------------------------------------------
    # v1 Intake 2A: Upload (Folder batches & .zip)
    # ------------------------------------------------------------------
    @app.post("/api/v1/intake/upload/begin")
    async def api_upload_begin(request: Request) -> dict[str, Any]:
        body = await request.json()
        try:
            res = state.upload_manager.begin(
                project_name=str(body.get("project_name", "uploaded-project")),
                max_files=int(body.get("max_files", DEFAULT_UPLOAD_MAX_FILES)),
                max_bytes=int(body.get("max_bytes", DEFAULT_UPLOAD_MAX_BYTES)),
            )
        except (IntakeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return res

    @app.post("/api/v1/intake/upload/batch")
    async def api_upload_batch(request: Request) -> dict[str, Any]:
        ctype = request.headers.get("content-type", "")
        raw_body = await request.body()
        try:
            fields, files = parse_multipart_form_data(ctype, raw_body)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        upload_id = (fields.get("upload_id") or [""])[0].strip()
        rel_overrides = fields.get("rel_paths", [])
        if not upload_id:
            raise HTTPException(status_code=400, detail="Missing upload_id field.")

        batch_pairs: list[tuple[str, bytes]] = []
        for idx_f, mf in enumerate(files):
            rel = rel_overrides[idx_f] if idx_f < len(rel_overrides) else mf.rel_path
            batch_pairs.append((rel, mf.content))
        try:
            return state.upload_manager.add_batch(upload_id, batch_pairs)
        except IntakeError as exc:
            raise _intake_err(exc) from exc

    @app.post("/api/v1/intake/upload/finish")
    async def api_upload_finish(request: Request) -> dict[str, Any]:
        body = await request.json()
        upload_id = str(body.get("upload_id", "")).strip()
        if not upload_id:
            raise HTTPException(status_code=400, detail="Missing upload_id.")
        pid = state.store.new_project_id("upl")
        ws_dir = state.store.project_workspace_dir(pid)
        try:
            meta = state.upload_manager.finalize(upload_id, ws_dir)
        except IntakeError as exc:
            shutil.rmtree(ws_dir, ignore_errors=True)
            raise _intake_err(exc) from exc

        rec = ProjectRecord(
            id=pid,
            name=str(body.get("project_name") or meta["project_name"]),
            source_type="upload",
            source_detail=f"Uploaded folder ({meta['files_count']} files)",
            workspace_path=str(ws_dir),
            db_path="",
            status="queued",
        )
        state.store.upsert_project(rec)
        state.active_project_id = pid
        job = state.jobs.start_job(
            rec,
            files_hint=int(meta["files_count"]),
            bytes_hint=int(meta["bytes_count"]),
        )
        return {"project": rec.to_public_dict(), "job": job.to_dict()}

    @app.post("/api/v1/intake/upload/cancel")
    async def api_upload_cancel(request: Request) -> dict[str, Any]:
        body = await request.json()
        upload_id = str(body.get("upload_id", "")).strip()
        cancelled = state.upload_manager.cancel(upload_id)
        return {"upload_id": upload_id, "cancelled": cancelled}

    @app.post("/api/v1/intake/upload/zip")
    async def api_upload_zip(request: Request) -> dict[str, Any]:
        ctype = request.headers.get("content-type", "")
        raw_body = await request.body()
        try:
            fields, files = parse_multipart_form_data(ctype, raw_body, max_parts=20)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not files:
            raise HTTPException(status_code=400, detail="No .zip archive provided in multipart upload.")
        zfile = files[0]
        raw_name = (fields.get("project_name") or [zfile.filename or "zip-project"])[0]
        base_name = Path(raw_name).stem or "zip-project"
        pid = state.store.new_project_id("zip")
        ws_dir = state.store.project_workspace_dir(pid)
        try:
            ext_res = extract_zip_safely(zfile.content, ws_dir)
        except IntakeError as exc:
            shutil.rmtree(ws_dir, ignore_errors=True)
            raise _intake_err(exc) from exc

        if int(ext_res["files_extracted"]) == 0:
            shutil.rmtree(ws_dir, ignore_errors=True)
            raise HTTPException(status_code=400, detail="Zip archive contained zero extractable source files.")

        disp_name = (
            str(fields["project_name"][0]).strip()
            if fields.get("project_name") and str(fields["project_name"][0]).strip()
            else (ext_res["stripped_root"] or base_name)
        )
        rec = ProjectRecord(
            id=pid,
            name=disp_name,
            source_type="upload",
            source_detail=f"Uploaded archive ({zfile.filename}, {ext_res['files_extracted']} files)",
            workspace_path=str(ws_dir),
            db_path="",
            status="queued",
        )
        state.store.upsert_project(rec)
        state.active_project_id = pid
        job = state.jobs.start_job(
            rec,
            files_hint=int(ext_res["files_extracted"]),
            bytes_hint=int(ext_res["bytes_extracted"]),
        )
        return {"project": rec.to_public_dict(), "job": job.to_dict(), "extract": ext_res}

    # ------------------------------------------------------------------
    # v1 Intake 2B: Local Folder / File
    # ------------------------------------------------------------------
    @app.post("/api/v1/intake/local/pick")
    async def api_local_pick() -> dict[str, Any]:
        return await asyncio.to_thread(pick_local_folder)

    @app.post("/api/v1/intake/local/scan")
    async def api_local_scan(request: Request) -> dict[str, Any]:
        body = await request.json()
        raw_path = str(body.get("path", ""))
        try:
            return scan_local_path(raw_path)
        except IntakeError as exc:
            raise _intake_err(exc) from exc

    @app.post("/api/v1/intake/local/open")
    async def api_local_open(request: Request) -> dict[str, Any]:
        body = await request.json()
        raw_path = str(body.get("path", ""))
        confirmed = bool(body.get("confirmed", False))
        try:
            scan = scan_local_path(raw_path)
        except IntakeError as exc:
            raise _intake_err(exc) from exc

        if scan["requires_confirmation"] and not confirmed:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "CONFIRMATION_REQUIRED",
                    "message": "Large folder exceeds threshold; confirm before indexing.",
                    "scan": scan,
                },
            )

        custom_name = str(body.get("name", "")).strip() or str(scan["name"])
        resolved_p = str(scan["path"])
        # Reuse existing project record if same workspace path already registered cleanly
        existing = next(
            (
                p
                for p in state.store.list_projects()
                if p.get("source_type") == "local" and p.get("workspace_path") == resolved_p
            ),
            None,
        )
        if existing is not None:
            rec = state.store.get_project(str(existing["id"]))
            assert rec is not None
        else:
            pid = state.store.new_project_id("loc")
            rec = ProjectRecord(
                id=pid,
                name=custom_name[:120],
                source_type="local",
                source_detail=resolved_p,
                workspace_path=resolved_p,
                db_path="",
                status="queued",
            )
            state.store.upsert_project(rec)

        state.active_project_id = rec.id
        try:
            job = state.jobs.start_job(
                rec,
                incremental=True,
                files_hint=int(scan["total_files"]),
                bytes_hint=int(scan["total_bytes"]),
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"project": rec.to_public_dict(), "job": job.to_dict(), "scan": scan}

    # ------------------------------------------------------------------
    # v1 Intake 2C: GitHub (Public URL + Optional Session PAT)
    # ------------------------------------------------------------------
    def _github_oauth_creds() -> tuple[str, str]:
        cid = os.environ.get("REPOLENS_GITHUB_CLIENT_ID", "").strip()
        csec = os.environ.get("REPOLENS_GITHUB_CLIENT_SECRET", "").strip()
        if csec:
            state.redactor.register(csec)
        return cid, csec

    @app.get("/api/v1/intake/github/status")
    async def api_github_status(request: Request) -> dict[str, Any]:
        cid, csec = _github_oauth_creds()
        oauth_ok = bool(cid and csec)
        if state.offline_mode:
            return {"offline": True, "signed_in": False, "user_login": None, "oauth_configured": oauth_ok}
        st = state.token_store.status(_gh_session_id(request))
        st["offline"] = False
        st["oauth_configured"] = oauth_ok
        return st

    @app.get("/api/v1/intake/github/oauth/start")
    async def api_github_oauth_start(
        request: Request,
        include_private: int = Query(0, ge=0, le=1),
    ) -> RedirectResponse:
        _require_online_github()
        cid, csec = _github_oauth_creds()
        if not cid or not csec:
            return RedirectResponse(url="/app?gh_error=oauth_not_configured", status_code=302)
        scope = "repo read:user" if include_private else "public_repo read:user"
        oauth_state = state.oauth_states.create(session_id=_gh_session_id(request) or "", scope=scope)
        callback_uri = str(request.url_for("api_github_oauth_callback"))
        params = urllib.parse.urlencode(
            {
                "client_id": cid,
                "redirect_uri": callback_uri,
                "scope": scope,
                "state": oauth_state,
            }
        )
        return RedirectResponse(
            url=f"{state.github_client.web_base}/login/oauth/authorize?{params}",
            status_code=302,
        )

    @app.get("/api/v1/intake/github/oauth/callback")
    async def api_github_oauth_callback(
        request: Request,
        code: str = Query(""),
        oauth_state: str = Query("", alias="state"),
        error: str = Query(""),
    ) -> RedirectResponse:
        _require_online_github()
        if error:
            err_q = urllib.parse.quote(error.strip()[:80])
            return RedirectResponse(url=f"/app?gh_error={err_q}", status_code=302)
        valid, orig_sid, _scope = state.oauth_states.consume(oauth_state)
        if not valid or not code.strip():
            return RedirectResponse(url="/app?gh_error=invalid_state", status_code=302)
        cid, csec = _github_oauth_creds()
        if not cid or not csec:
            return RedirectResponse(url="/app?gh_error=oauth_not_configured", status_code=302)
        callback_uri = str(request.url_for("api_github_oauth_callback"))
        try:
            tok = await asyncio.to_thread(
                state.github_client.exchange_oauth_code,
                client_id=cid,
                client_secret=csec,
                code=code.strip(),
                redirect_uri=callback_uri,
            )
            user = await asyncio.to_thread(state.github_client.verify_token, tok)
        except IntakeError as exc:
            err_q = urllib.parse.quote(exc.code)
            return RedirectResponse(url=f"/app?gh_error={err_q}", status_code=302)
        sid = state.token_store.set_token(
            orig_sid or _gh_session_id(request),
            tok,
            user_login=str(user["login"]),
        )
        resp = RedirectResponse(url="/app?gh_connected=1", status_code=302)
        resp.set_cookie(
            key="repolens_gh_session",
            value=sid,
            httponly=True,
            samesite="lax",
        )
        return resp

    @app.post("/api/v1/intake/github/token")
    async def api_github_set_token(request: Request) -> JSONResponse:
        _require_online_github()
        body = await request.json()
        tok = str(body.get("token", "")).strip()
        if not tok:
            raise HTTPException(status_code=400, detail="Personal access token must not be empty.")
        state.redactor.register(tok)
        try:
            user = await asyncio.to_thread(state.github_client.verify_token, tok)
        except IntakeError as exc:
            raise _intake_err(exc) from exc
        sid = state.token_store.set_token(_gh_session_id(request), tok, user_login=str(user["login"]))
        resp = JSONResponse({"signed_in": True, "user_login": user["login"], "session_id": sid})
        resp.set_cookie(
            key="repolens_gh_session",
            value=sid,
            httponly=True,
            samesite="strict",
        )
        return resp

    @app.delete("/api/v1/intake/github/token")
    @app.post("/api/v1/intake/github/signout")
    async def api_github_signout(request: Request) -> JSONResponse:
        _require_online_github()
        state.token_store.clear_session(_gh_session_id(request))
        resp = JSONResponse({"signed_in": False, "user_login": None})
        resp.delete_cookie("repolens_gh_session")
        return resp

    @app.get("/api/v1/intake/github/repos")
    async def api_github_repos(
        request: Request,
        q: str = Query(""),
        visibility: str = Query("all"),
        page: int = Query(1, ge=1),
        per_page: int = Query(50, ge=1, le=100),
    ) -> dict[str, Any]:
        _require_online_github()
        tok, _ = state.token_store.get_token(_gh_session_id(request))
        if not tok:
            raise HTTPException(status_code=401, detail="Not signed in to GitHub.")
        try:
            return await asyncio.to_thread(
                state.github_client.list_user_repos,
                tok,
                query=q,
                visibility=visibility,
                page=page,
                per_page=per_page,
            )
        except IntakeError as exc:
            raise _intake_err(exc) from exc

    @app.post("/api/v1/intake/github/inspect")
    async def api_github_inspect(request: Request) -> dict[str, Any]:
        _require_online_github()
        body = await request.json()
        tok, _ = state.token_store.get_token(_gh_session_id(request))
        try:
            parsed = parse_github_url(str(body.get("url", "")))
            refs = await asyncio.to_thread(
                state.github_client.inspect_repo_refs, parsed.owner, parsed.repo, token=tok
            )
            return {
                "owner": parsed.owner,
                "repo": parsed.repo,
                "detected_ref": parsed.ref or refs["default_branch"],
                "subpath": parsed.subpath,
                **refs,
            }
        except IntakeError as exc:
            raise _intake_err(exc) from exc

    @app.post("/api/v1/intake/github/tree")
    async def api_github_tree(request: Request) -> dict[str, Any]:
        _require_online_github()
        body = await request.json()
        tok, _ = state.token_store.get_token(_gh_session_id(request))
        owner = str(body.get("owner", "")).strip()
        repo = str(body.get("repo", "")).strip()
        ref = str(body.get("ref", "HEAD")).strip() or "HEAD"
        if not owner or not repo:
            raise HTTPException(status_code=400, detail="Owner and repo are required.")
        try:
            return await asyncio.to_thread(
                state.github_client.preview_tree, owner, repo, ref=ref, token=tok
            )
        except IntakeError as exc:
            raise _intake_err(exc) from exc

    @app.post("/api/v1/intake/github/import")
    async def api_github_import(request: Request) -> dict[str, Any]:
        _require_online_github()
        body = await request.json()
        tok, _ = state.token_store.get_token(_gh_session_id(request))
        use_sys_creds = bool(body.get("use_system_credentials", False))
        try:
            parsed = parse_github_url(str(body.get("url", "")))
        except IntakeError as exc:
            raise _intake_err(exc) from exc

        ref = str(body.get("ref") or parsed.ref or "").strip() or None
        subpath = str(body.get("subpath") or parsed.subpath or "").strip() or None
        pid = state.store.new_project_id(f"gh-{parsed.repo}")
        ws_dir = state.store.project_workspace_dir(pid)

        rec = ProjectRecord(
            id=pid,
            name=f"{parsed.owner}/{parsed.repo}",
            source_type="github",
            source_detail=f"{state.github_client.web_base}/{parsed.owner}/{parsed.repo}",
            workspace_path=str(ws_dir),
            db_path="",
            branch=ref,
            subpath=subpath,
            status="queued",
        )
        state.store.upsert_project(rec)
        state.active_project_id = pid

        def _fetch(job: Any) -> dict[str, Any]:
            return state.github_client.import_repository(
                owner=parsed.owner,
                repo=parsed.repo,
                dest_workspace=ws_dir,
                ref=ref,
                subpath=subpath,
                token=tok,
                use_system_credentials=use_sys_creds,
                cancel_event=job.cancel_event,
            )

        job = state.jobs.start_job(rec, fetch_fn=_fetch)
        return {"project": rec.to_public_dict(), "job": job.to_dict()}

    # ------------------------------------------------------------------
    # v1 Jobs
    # ------------------------------------------------------------------
    @app.get("/api/v1/jobs/{job_id}")
    async def api_job_status(job_id: str) -> dict[str, Any]:
        data = state.jobs.get_job(job_id)
        if data is None:
            raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
        proj = state.store.get_project(str(data["project_id"]))
        return {**data, "job": data, "project": (proj.to_public_dict() if proj else None)}

    @app.post("/api/v1/jobs/{job_id}/cancel")
    async def api_job_cancel(job_id: str) -> dict[str, Any]:
        data = state.jobs.cancel_job(job_id)
        if data is None:
            raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
        return {**data, "job": data}

    # ------------------------------------------------------------------
    # v1 Workspace Q&A + Exploration Endpoints + Legacy /api/* Aliases
    # ------------------------------------------------------------------
    @app.post("/api/v1/projects/{project_id}/ask")
    async def api_v1_project_ask(project_id: str, request: Request) -> dict[str, Any]:
        body = await request.json()
        return _ask_payload(project_id, body)

    @app.post("/api/v1/ask")
    async def api_v1_ask_active(request: Request, project_id: str | None = Query(None)) -> dict[str, Any]:
        body = await request.json()
        pid = state.resolve_project_id(project_id or body.get("project_id"))
        return _ask_payload(pid, body)

    @app.get("/api/v1/projects/{project_id}/examples")
    async def api_v1_examples(project_id: str, edge_view: str = Query("native")) -> dict[str, Any]:
        _, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        return {"project_id": project_id, "examples": generate_example_questions(g)}

    @app.get("/api/v1/projects/{project_id}/history")
    async def api_v1_history(project_id: str) -> dict[str, Any]:
        return {
            "enabled": state.enable_history,
            "items": list(state.history_by_project.get(project_id, [])) if state.enable_history else [],
        }

    @app.post("/api/v1/history/toggle")
    @app.post("/api/v1/projects/{project_id}/history/toggle")
    async def api_v1_history_toggle(request: Request, project_id: str | None = None) -> dict[str, Any]:
        body = await request.json()
        state.enable_history = bool(body.get("enabled", False))
        if not state.enable_history:
            if project_id:
                state.history_by_project.pop(project_id, None)
            else:
                state.history_by_project.clear()
        return {"enabled": state.enable_history}

    @app.get("/api/v1/projects/{project_id}/stats")
    async def api_v1_stats(project_id: str, edge_view: str = Query("native")) -> dict[str, Any]:
        return _stats_payload(project_id, edge_view)

    @app.get("/api/stats")
    async def api_legacy_stats(
        project_id: str | None = Query(None), edge_view: str = Query("native")
    ) -> dict[str, Any]:
        return _stats_payload(project_id, edge_view)

    @app.get("/api/v1/projects/{project_id}/tree")
    async def api_v1_tree(project_id: str, edge_view: str = Query("native")) -> dict[str, Any]:
        return _tree_payload(project_id, edge_view)

    @app.get("/api/tree")
    async def api_legacy_tree(
        project_id: str | None = Query(None), edge_view: str = Query("native")
    ) -> dict[str, Any]:
        return _tree_payload(project_id, edge_view)

    @app.get("/api/v1/projects/{project_id}/search")
    async def api_v1_search(
        project_id: str,
        q: str = Query(..., min_length=1),
        system: str = Query("B2"),
        edge_view: str = Query("native"),
        top_k: int = Query(12, ge=1, le=50),
        evidence: bool = Query(True),
    ) -> dict[str, Any]:
        return _search_payload(
            project_id=project_id, q=q, system=system, edge_view=edge_view, top_k=top_k, evidence=evidence
        )

    @app.get("/api/search")
    async def api_legacy_search(
        project_id: str | None = Query(None),
        q: str = Query(..., min_length=1),
        system: str = Query("B2"),
        edge_view: str = Query("native"),
        top_k: int = Query(12, ge=1, le=50),
        evidence: bool = Query(True),
    ) -> dict[str, Any]:
        return _search_payload(
            project_id=project_id, q=q, system=system, edge_view=edge_view, top_k=top_k, evidence=evidence
        )

    @app.get("/api/v1/projects/{project_id}/bundle")
    async def api_v1_bundle(
        project_id: str,
        q: str = Query(...),
        doc_id: str = Query(...),
        system: str = Query("B2"),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        return _bundle_payload(project_id=project_id, q=q, doc_id=doc_id, system=system, edge_view=edge_view)

    @app.get("/api/bundle")
    async def api_legacy_bundle(
        project_id: str | None = Query(None),
        q: str = Query(...),
        doc_id: str = Query(...),
        system: str = Query("B2"),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        return _bundle_payload(project_id=project_id, q=q, doc_id=doc_id, system=system, edge_view=edge_view)

    @app.get("/api/v1/projects/{project_id}/card")
    async def api_v1_card(
        project_id: str,
        level: str = Query("project"),
        target: str = Query("."),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        return _card_payload(project_id=project_id, level=level, target=target, edge_view=edge_view)

    @app.get("/api/card")
    async def api_legacy_card(
        project_id: str | None = Query(None),
        level: str = Query("project"),
        target: str = Query("."),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        return _card_payload(project_id=project_id, level=level, target=target, edge_view=edge_view)

    @app.get("/api/v1/projects/{project_id}/neighbourhood")
    async def api_v1_neighbourhood(
        project_id: str,
        node_id: str = Query(...),
        depth: int = Query(1, ge=1, le=3),
        max_nodes: int = Query(120, ge=5, le=300),
        edge_view: str = Query("native"),
        kinds: str = Query(""),
        statuses: str = Query(""),
    ) -> dict[str, Any]:
        return _neighbourhood_payload(
            project_id=project_id,
            node_id=node_id,
            depth=depth,
            max_nodes=max_nodes,
            edge_view=edge_view,
            kinds=kinds,
            statuses=statuses,
        )

    @app.get("/api/neighbourhood")
    async def api_legacy_neighbourhood(
        project_id: str | None = Query(None),
        node_id: str = Query(...),
        depth: int = Query(1, ge=1, le=3),
        max_nodes: int = Query(120, ge=5, le=300),
        edge_view: str = Query("native"),
        kinds: str = Query(""),
        statuses: str = Query(""),
    ) -> dict[str, Any]:
        return _neighbourhood_payload(
            project_id=project_id,
            node_id=node_id,
            depth=depth,
            max_nodes=max_nodes,
            edge_view=edge_view,
            kinds=kinds,
            statuses=statuses,
        )

    @app.get("/api/v1/projects/{project_id}/source")
    async def api_v1_source(
        project_id: str,
        file: str = Query(...),
        start_line: int = Query(1, ge=1),
        end_line: int = Query(200, ge=1),
        edge_view: str = Query("native"),
        full: bool = Query(False),
    ) -> dict[str, Any]:
        return _source_payload(
            project_id=project_id,
            file=file,
            start_line=start_line,
            end_line=end_line,
            edge_view=edge_view,
            full=full,
        )

    @app.get("/api/source")
    async def api_legacy_source(
        project_id: str | None = Query(None),
        file: str = Query(...),
        start_line: int = Query(1, ge=1),
        end_line: int = Query(200, ge=1),
        edge_view: str = Query("native"),
        full: bool = Query(False),
    ) -> dict[str, Any]:
        return _source_payload(
            project_id=project_id,
            file=file,
            start_line=start_line,
            end_line=end_line,
            edge_view=edge_view,
            full=full,
        )

    # ------------------------------------------------------------------
    # v1 Phase 7 Learning Workspace endpoints
    # ------------------------------------------------------------------
    async def _run_off_loop(fn: Callable[..., _T], *args: Any, **kwargs: Any) -> _T:
        """Run blocking work in a thread under live asyncio, or directly under sync ASGI test drivers."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return fn(*args, **kwargs)
        return await asyncio.to_thread(fn, *args, **kwargs)

    def _learn_store_for(rec: ProjectRecord, g: GraphIR) -> LearnStore:
        ldb = Path(rec.db_path).parent / "learn.db"
        ls = LearnStore(ldb)
        ls.ensure_cache_epoch(g.snapshot.graph_hash, compute_learn_content_hash())
        return ls

    @app.get("/api/v1/projects/{project_id}/learn/overview")
    async def api_learn_overview(
        project_id: str,
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        def _compute() -> dict[str, Any]:
            rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
            root_dir = state.indexed_root(rec, g)
            chash = compute_learn_content_hash()
            with _learn_store_for(rec, g) as ls:
                progress = ls.get_progress_summary()
                cached = ls.get_cached_explanation("overview", edge_view, graph_hash=g.snapshot.graph_hash, content_hash=chash)
                if cached is None:
                    cached = {
                        "project_id": rec.id,
                        "honesty_notice": "Answered from static analysis and curated rules. No AI model.",
                        "content_stats": get_content_stats(),
                        "technology_profile": detect_technology_profile(g, root_dir=root_dir),
                    }
                    ls.put_cached_explanation("overview", edge_view, cached, graph_hash=g.snapshot.graph_hash, content_hash=chash)
                findings = ls.get_cached_findings(
                    graph_hash=g.snapshot.graph_hash,
                    content_hash=f"{chash}:noise=1:view={edge_view}",
                )
                guided_path = build_guided_learning_path(
                    g,
                    root_dir=root_dir,
                    studied_ids={str(item["item_key"]) for item in progress["studied_items"]},
                    findings=findings["findings"] if findings else None,
                )
            return {**cached, "guided_path": guided_path, "progress": progress}

        return await _run_off_loop(_compute)

    @app.get("/api/v1/projects/{project_id}/learn/lines")
    async def api_learn_lines(
        project_id: str,
        file: str = Query(...),
        start_line: int = Query(1, ge=1),
        end_line: int = Query(50, ge=1),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        if root_dir is None:
            raise HTTPException(status_code=404, detail="Indexed source root not available.")
        try:
            fp = safe_canonical_file(root_dir, file)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if not fp.is_file():
            raise HTTPException(status_code=404, detail=f"File not found: {file}")
        norm = file.replace("\\", "/")
        while norm.startswith("./"):
            norm = norm[2:]
        norm = norm.lstrip("/")
        frec = next((f for f in g.files if f.repo_rel_path == norm), None)
        if frec is None:
            raise HTTPException(status_code=404, detail=f"File not in graph: {file}")
        src_txt = fp.read_text(encoding="utf-8", errors="replace")
        return explain_lines(
            g,
            language=frec.language,
            rel_path=frec.repo_rel_path,
            source_text=src_txt,
            start_line=start_line,
            end_line=end_line,
            file_record=frec,
        )

    @app.get("/api/v1/projects/{project_id}/learn/function")
    async def api_learn_function(
        project_id: str,
        target: str = Query(...),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        with _learn_store_for(rec, g) as ls:
            cached = ls.get_cached_explanation(
            "function",
            target,
            graph_hash=g.snapshot.graph_hash,
            content_hash=compute_learn_content_hash(),
        )
            if cached is not None:
                return cached
            lesson = build_function_lesson(g, target=target, root_dir=root_dir)
            ls.put_cached_explanation(
                "function",
                target,
                lesson,
                graph_hash=g.snapshot.graph_hash,
                content_hash=compute_learn_content_hash(),
            )
            return lesson

    @app.get("/api/v1/projects/{project_id}/learn/class")
    async def api_learn_class(
        project_id: str,
        target: str = Query(...),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return build_class_lesson(g, target=target, root_dir=root_dir)

    @app.get("/api/v1/projects/{project_id}/learn/file")
    async def api_learn_file(
        project_id: str,
        target: str = Query(...),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return build_file_lesson(g, target=target, root_dir=root_dir)

    @app.get("/api/v1/projects/{project_id}/learn/module")
    async def api_learn_module(
        project_id: str,
        target: str = Query("."),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        _, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        return build_module_lesson(g, target=target)

    @app.get("/api/v1/projects/{project_id}/learn/architecture")
    async def api_learn_architecture(
        project_id: str,
        edge_view: str = Query("native"),
        exclude_noise: bool = Query(True),
    ) -> dict[str, Any]:
        def _compute() -> dict[str, Any]:
            rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
            root_dir = state.indexed_root(rec, g)
            chash = compute_learn_content_hash()
            ckey = f"{edge_view}:noise={int(exclude_noise)}"
            with _learn_store_for(rec, g) as ls:
                cached = ls.get_cached_explanation("architecture", ckey, graph_hash=g.snapshot.graph_hash, content_hash=chash)
                if cached is None:
                    cached = {
                        "technology_profile": detect_technology_profile(g, root_dir=root_dir),
                        "layers": infer_layers(g, exclude_noise=exclude_noise),
                        "request_flows": trace_request_flows(g, root_dir=root_dir, exclude_noise=exclude_noise),
                    }
                    ls.put_cached_explanation("architecture", ckey, cached, graph_hash=g.snapshot.graph_hash, content_hash=chash)
            return cached

        return await _run_off_loop(_compute)

    @app.get("/api/v1/projects/{project_id}/learn/diagram")
    async def api_learn_diagram(
        project_id: str,
        kind: str = Query("layers"),
        edge_view: str = Query("native"),
        exclude_noise: bool = Query(True),
    ) -> dict[str, Any]:
        def _compute() -> dict[str, Any]:
            rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
            root_dir = state.indexed_root(rec, g)
            return build_diagram(g, kind=kind, root_dir=root_dir, exclude_noise=exclude_noise)

        return await _run_off_loop(_compute)

    @app.get("/api/v1/projects/{project_id}/learn/findings")
    async def api_learn_findings(
        project_id: str,
        category: str = Query(""),
        severity: str = Query(""),
        edge_view: str = Query("native"),
        exclude_noise: bool = Query(True),
        limit: int | None = Query(None, ge=1, le=500),
        offset: int = Query(0, ge=0),
        scope: str = Query("all", pattern="^(all|production)$"),
        q: str = Query("", max_length=200),
    ) -> dict[str, Any]:
        def _compute() -> dict[str, Any]:
            rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
            root_dir = state.indexed_root(rec, g)
            cats = {c.strip() for c in category.split(",") if c.strip()} or None
            sevs = {s.strip() for s in severity.split(",") if s.strip()} or None
            chash = f"{compute_learn_content_hash()}:noise={int(exclude_noise)}:view={edge_view}"
            with _learn_store_for(rec, g) as ls:
                rep = ls.get_cached_findings(graph_hash=g.snapshot.graph_hash, content_hash=chash)
                if rep is None:
                    rep = analyze_findings(
                        g,
                        root_dir=root_dir,
                        exclude_noise=exclude_noise,
                    )
                    ls.put_cached_findings(rep, graph_hash=g.snapshot.graph_hash, content_hash=chash)
                statuses = ls.get_finding_statuses()
                needle = q.strip().casefold()
                findings = []
                for original in rep["findings"]:
                    f = dict(original)
                    if cats and f["category"] not in cats or sevs and f["severity"] not in sevs:
                        continue
                    if scope == "production" and file_scope(str(f["file"])) != "production":
                        continue
                    if needle and needle not in " ".join(str(f.get(k, "")) for k in ("file", "rule_id", "category", "severity", "title", "message", "symbol")).casefold():
                        continue
                    if f["fingerprint"] in statuses:
                        f["user_status"] = statuses[f["fingerprint"]]["status"]
                        f["user_note"] = statuses[f["fingerprint"]]["note"]
                    findings.append(f)
                total = len(findings)
                result = dict(rep)
                result.update(
                    total_findings=total,
                    by_severity=dict(sorted(Counter(f["severity"] for f in findings).items())),
                    by_category=dict(sorted(Counter(f["category"] for f in findings).items())),
                    vibe_checklist=build_vibe_checklist(g, findings),
                    findings=findings[offset:offset + limit] if limit is not None else findings[offset:],
                )
                if limit is not None:
                    result["pagination"] = {"offset": offset, "limit": limit, "total": total, "has_more": offset + limit < total}
                return result

        return await _run_off_loop(_compute)

    @app.post("/api/v1/projects/{project_id}/learn/findings/{fingerprint}/status")
    async def api_learn_finding_status(
        project_id: str,
        fingerprint: str,
        request: Request,
    ) -> dict[str, Any]:
        body = await request.json()
        status_val = str(body.get("status", "open"))
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            ls.set_finding_status(fingerprint, status_val)
            return {"fingerprint": fingerprint, "status": status_val}

    @app.get("/api/v1/projects/{project_id}/learn/quiz")
    async def api_learn_quiz(
        project_id: str,
        n: int = Query(5, ge=1, le=25),
        mode: str = Query("adaptive"),
        seed: int = Query(42),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        chash = compute_learn_content_hash()
        with _learn_store_for(rec, g) as ls:
            cached = ls.get_cached_explanation("quiz_session", f"{edge_view}:{n}:{mode}:{seed}", graph_hash=g.snapshot.graph_hash, content_hash=chash)
            if cached is not None:
                return cached
            sess = build_quiz_session(g, store=ls, n=n, mode=mode, seed=seed, root_dir=root_dir)
            ls.put_cached_explanation("quiz_session", f"{edge_view}:{n}:{mode}:{seed}", sess, graph_hash=g.snapshot.graph_hash, content_hash=chash)
            return sess

    @app.post("/api/v1/projects/{project_id}/learn/quiz/answer")
    async def api_learn_quiz_answer(
        project_id: str,
        request: Request,
    ) -> dict[str, Any]:
        body = await request.json()
        qid = str(body.get("question_id", ""))
        gen = str(body.get("generator", ""))
        correct = bool(body.get("correct", False))
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            res_q = ls.record_quiz_answer(qid, gen, correct)
            return {"question_id": qid, "correct": correct, "leitner_box": res_q["box"], "progress": ls.get_progress_summary()}

    @app.get("/api/v1/projects/{project_id}/learn/interview")
    async def api_learn_interview(
        project_id: str,
        walkthrough: int = Query(2),
        role: str = Query("backend"),
        level: str = Query("entry"),
        mock: bool = Query(False),
        count: int = Query(8, ge=1, le=30),
        seed: int = Query(42),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return {
            "walkthrough": build_walkthrough(g, minutes=walkthrough, root_dir=root_dir),
            "questions": (
                build_mock_session(g, role=role, level=level, count=count, seed=seed, root_dir=root_dir)
                if mock
                else select_project_questions(g, role=role, level=level, count=count, root_dir=root_dir)
            ),
        }

    @app.post("/api/v1/projects/{project_id}/learn/explain-back")
    async def api_learn_explain_back(
        project_id: str,
        request: Request,
    ) -> dict[str, Any]:
        body = await request.json()
        target = str(body.get("target", ""))
        level = str(body.get("level", "function"))
        text = str(body.get("text", ""))
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        root_dir = state.indexed_root(rec, g)
        facts = (
            build_file_lesson(g, target=target, root_dir=root_dir)
            if level == "file"
            else build_function_lesson(g, target=target, root_dir=root_dir)
        )
        res = evaluate_explain_back(facts, text)
        with _learn_store_for(rec, g) as ls:
            ls.save_user_explanation(f"{level}:{target}", text, res["covered_points"], res["covered_points"])
        return res

    @app.get("/api/v1/projects/{project_id}/learn/design")
    async def api_learn_design(
        project_id: str,
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return {
            "building_blocks": detect_building_blocks(g, root_dir=root_dir),
            "scale_drills": build_scale_it_drills(g, root_dir=root_dir),
            "classic_prompts": map_design_prompts(g, root_dir=root_dir),
            "concepts": list_concept_notes(),
        }

    @app.get("/api/v1/projects/{project_id}/learn/glossary")
    async def api_learn_glossary(project_id: str) -> dict[str, Any]:
        _ = project_id
        return load_yaml_pack("glossary.yaml")

    @app.get("/api/v1/projects/{project_id}/learn/progress/export")
    async def api_learn_progress_export(project_id: str) -> Response:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            return Response(content=ls.export_progress_json(), media_type="application/json")

    @app.post("/api/v1/projects/{project_id}/learn/progress/import")
    async def api_learn_progress_import(project_id: str, request: Request) -> dict[str, Any]:
        raw = (await request.body()).decode("utf-8", errors="replace")
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            try:
                return ls.import_progress_json(raw)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v1/projects/{project_id}/learn/progress/reset")
    async def api_learn_progress_reset(project_id: str) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            ls.reset_progress()
            return {"reset": True}

    @app.get("/api/v1/projects/{project_id}/learn/artifacts")
    async def api_learn_artifacts(
        project_id: str,
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        def _compute() -> dict[str, Any]:
            rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
            root_dir = state.indexed_root(rec, g)
            return analyze_artifacts(g, root_dir=root_dir)

        return await _run_off_loop(_compute)

    @app.get("/api/v1/projects/{project_id}/impact")
    async def api_project_impact(
        project_id: str,
        target: str | None = Query(None),
        git_diff: bool = Query(False),
        staged: bool = Query(False),
        base_ref: str | None = Query(None),
        top: int = Query(30, ge=1, le=200),
        max_hops: int = Query(3, ge=1, le=6),
        exclude_noise: bool = Query(True),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        def _compute() -> dict[str, Any]:
            rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
            root_dir = state.indexed_root(rec, g)
            out: dict[str, Any] = {
                "fragile": compute_fragile_files(
                    g, top_k=top, max_hops=max_hops, exclude_noise=exclude_noise
                )
            }
            if target:
                try:
                    out["target_blast_radius"] = analyze_target_blast_radius(
                        g, target=target, max_hops=max_hops
                    )
                except ValueError as exc:
                    raise HTTPException(status_code=404, detail=str(exc)) from exc
            if git_diff or staged or base_ref:
                out["git_impact"] = analyze_git_impact(
                    g, root_dir=root_dir, base_ref=base_ref, staged=staged
                )
            return out

        return await _run_off_loop(_compute)

    @app.get("/api/v1/projects/{project_id}/diff")
    async def api_project_diff(
        project_id: str,
        max_hops: int = Query(3, ge=1, le=6),
        exclude_noise: bool = Query(True),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return await _run_off_loop(
            analyze_workspace_diff_and_stale_docs,
            g,
            root_dir=root_dir,
            max_hops=max_hops,
            exclude_noise=exclude_noise,
        )

    @app.get("/api/v1/projects/{project_id}/wiki/tree")
    async def api_wiki_tree(
        project_id: str,
        exclude_noise: bool = Query(True),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return await _run_off_loop(
            build_in_app_wiki_catalog,
            g,
            root_dir=root_dir,
            exclude_noise=exclude_noise,
        )

    @app.get("/api/v1/projects/{project_id}/wiki/page")
    async def api_wiki_page(
        project_id: str,
        page: str = Query("overview.md"),
        exclude_noise: bool = Query(True),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return await _run_off_loop(
            get_in_app_wiki_page,
            g,
            page=page,
            root_dir=root_dir,
            exclude_noise=exclude_noise,
        )

    @app.post("/api/v1/projects/{project_id}/docs/generate")
    async def api_docs_generate(project_id: str, request: Request) -> dict[str, Any]:
        body = await request.json()
        doc_type = str(body.get("doc_type", "readme")).strip()
        target = str(body.get("target", ".")).strip()
        exclude_noise = bool(body.get("exclude_noise", True))
        include_diagrams = bool(body.get("include_diagrams", True))
        staged = bool(body.get("staged", False))
        polish_with_llm = bool(body.get("polish_with_llm", False))
        edge_view = str(body.get("edge_view", "native"))

        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        try:
            doc = await _run_off_loop(
                generate_studio_document,
                g,
                doc_type=doc_type,
                target=target,
                root_dir=root_dir,
                exclude_noise=exclude_noise,
                include_diagrams=include_diagrams,
                staged=staged,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        if polish_with_llm:
            if state.offline_mode or state.operating_mode != "local_llm" or not state.ollama_model:
                raise HTTPException(
                    status_code=403,
                    detail="Enable Local LLM mode and select an Ollama model in Models workbench first.",
                )
            try:
                synth = await _run_off_loop(
                    synthesize_document_draft,
                    title=str(doc["title"]),
                    deterministic_markdown=str(doc["markdown"]),
                    base_url=state.ollama_url,
                    model=state.ollama_model,
                    temperature=state.ollama_temperature,
                    num_ctx=state.ollama_num_ctx,
                    max_tokens=max(512, state.ollama_max_tokens),
                    timeout_s=state.ollama_timeout_s,
                )
                doc["llm_polish"] = synth
            except Exception as exc:
                raise HTTPException(status_code=502, detail=f"Local Ollama polish failed: {exc}") from exc
        return doc

    @app.post("/api/v1/projects/{project_id}/search/hybrid")
    async def api_hybrid_search(project_id: str, request: Request) -> dict[str, Any]:
        body = await request.json()
        query = str(body.get("query", "")).strip()
        if not query:
            raise HTTPException(status_code=400, detail="Search query must not be empty.")
        system = str(body.get("system", "hybrid"))
        edge_view = str(body.get("edge_view", "native"))
        top_k = max(1, min(50, int(body.get("top_k", 12))))
        filters = body.get("filters") if isinstance(body.get("filters"), dict) else {}

        rec, g, idx, adj = state.get_view(project_id=project_id, edge_view=edge_view)
        dense_idx: DenseIndex | None = None
        if system.strip().lower() in ("b5", "hybrid", "rrf", "auto"):
            with state.lock:
                entry = state.loaded.get(rec.id)
            if entry is not None:
                dense_idx = entry.get_dense_index(g, idx)
        return await _run_off_loop(
            hybrid_search,
            g,
            idx,
            adj,
            query=query,
            system=system,
            top_k=top_k,
            edge_view=edge_view,
            dense_index=dense_idx,
            filters=filters,
        )

    @app.post("/api/v1/projects/{project_id}/retrieval/evaluate")
    async def api_retrieval_evaluate(project_id: str, request: Request) -> dict[str, Any]:
        body = await request.json() if await request.body() else {}
        custom_cases = body.get("cases") if isinstance(body.get("cases"), list) else None
        top_k = max(1, min(20, int(body.get("top_k", 5))))
        edge_view = str(body.get("edge_view", "native"))
        rec, g, idx, adj = state.get_view(project_id=project_id, edge_view=edge_view)
        dense_idx: DenseIndex | None = None
        with state.lock:
            entry = state.loaded.get(rec.id)
        if entry is not None:
            dense_idx = entry.get_dense_index(g, idx)
        return await _run_off_loop(
            evaluate_retrieval_systems,
            g,
            idx,
            adj,
            custom_cases=custom_cases,
            top_k=top_k,
            dense_index=dense_idx,
        )

    @app.get("/api/v1/projects/{project_id}/chats")
    async def api_list_chats(project_id: str) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            return {"chats": ls.list_chats()}

    @app.get("/api/v1/projects/{project_id}/chats/{chat_id}")
    async def api_get_chat(project_id: str, chat_id: str) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            ch = ls.get_chat(chat_id)
            if ch is None:
                raise HTTPException(status_code=404, detail=f"Chat not found: {chat_id}")
            return ch

    @app.post("/api/v1/projects/{project_id}/chats")
    async def api_save_chat(project_id: str, request: Request) -> dict[str, Any]:
        body = await request.json()
        chat_id = str(body.get("chat_id") or f"chat_{int(time.time() * 1000)}")
        title = str(body.get("title") or "Repository Chat")
        messages = body.get("messages") if isinstance(body.get("messages"), list) else []
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            return ls.save_chat(chat_id, title, messages)

    @app.delete("/api/v1/projects/{project_id}/chats/{chat_id}")
    async def api_delete_chat(project_id: str, chat_id: str) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        with _learn_store_for(rec, g) as ls:
            return {"deleted": ls.delete_chat(chat_id)}

    @app.get("/api/v1/projects/{project_id}/staleness")
    async def api_project_staleness(
        project_id: str,
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view=edge_view)
        root_dir = state.indexed_root(rec, g)
        return await _run_off_loop(check_workspace_staleness, g, root_dir=root_dir)

    @app.post("/api/v1/projects/{project_id}/wiki")
    async def api_generate_wiki(project_id: str) -> dict[str, Any]:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        root_dir = state.indexed_root(rec, g)
        wiki_dir = Path(rec.db_path).parent / "wiki"
        td_dir = Path(rec.db_path).parent / "techdocs"
        res = await _run_off_loop(
            generate_repo_wiki,
            g,
            out_dir=wiki_dir,
            root_dir=root_dir,
            include_html=True,
            techdocs_dir=td_dir,
        )
        return {
            "project_id": rec.id,
            "modules_count": res.modules_count,
            "pages": res.pages,
            "wiki_dir": str(res.out_dir),
            "html_available": bool(res.html_path and res.html_path.is_file()),
            "techdocs_available": bool(res.techdocs_dir and (res.techdocs_dir / "mkdocs.yml").is_file()),
        }

    @app.get("/api/v1/projects/{project_id}/wiki/download")
    async def api_download_wiki(
        project_id: str,
        format: str = Query("html"),
    ) -> Response:
        rec, g, _, _ = state.get_view(project_id=project_id, edge_view="native")
        wiki_dir = Path(rec.db_path).parent / "wiki"
        if not (wiki_dir / "overview.md").is_file():
            root_dir = state.indexed_root(rec, g)
            await _run_off_loop(
                generate_repo_wiki,
                g,
                out_dir=wiki_dir,
                root_dir=root_dir,
                include_html=True,
            )
        fmt = format.strip().lower()
        if fmt == "html":
            hp = wiki_dir / "index.html"
            if not hp.is_file():
                raise HTTPException(status_code=404, detail="HTML wiki viewer not generated.")
            return Response(
                content=hp.read_bytes(),
                media_type="text/html; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{rec.name}-wiki.html"'},
            )
        if fmt == "overview":
            op = wiki_dir / "overview.md"
            return Response(
                content=op.read_bytes(),
                media_type="text/markdown; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{rec.name}-overview.md"'},
            )
        if fmt == "json":
            mt = wiki_dir / "module_tree.json"
            return Response(content=mt.read_bytes(), media_type="application/json")
        raise HTTPException(status_code=400, detail="Unsupported wiki format; expected html|overview|json")

    @app.get("/api/v1/models/status")
    async def api_models_status() -> dict[str, Any]:
        dense_ok, dense_reason = _fast_dense_check()
        ollama_info: dict[str, Any] = {
            "enabled": state.ollama_configured,
            "available": False,
            "base_url": state.ollama_url,
            "selected_model": state.ollama_model,
            "models": [],
            "models_detail": [],
            "temperature": state.ollama_temperature,
            "num_ctx": state.ollama_num_ctx,
            "max_tokens": state.ollama_max_tokens,
            "top_k": state.ollama_top_k,
            "timeout_s": state.ollama_timeout_s,
            "system_preset": state.ollama_system_preset,
            "custom_system_prompt": state.ollama_custom_system_prompt,
        }
        if not state.offline_mode and (state.ollama_configured or state.operating_mode == "local_llm"):
            probe = await _run_off_loop(check_ollama_health, base_url=state.ollama_url)
            ollama_info.update(probe)
        return {
            "offline": state.offline_mode,
            "operating_mode": state.operating_mode,
            "llm": bool(state.ollama_configured and state.operating_mode == "local_llm"),
            "modes": [
                {
                    "id": "deterministic",
                    "name": "Deterministic Static",
                    "description": "Pure AST graph, exact resolution, BM25F & PageRank. Zero AI, reproducible.",
                    "available": True,
                },
                {
                    "id": "retrieval",
                    "name": "Hybrid Code Retrieval",
                    "description": "Search ranking engine combining exact lookup, BM25F, dependency graph, metadata filters, and result explanations. Zero AI.",
                    "available": True,
                },
                {
                    "id": "local_llm",
                    "name": "Local AI Engine (Opt-In Ollama)",
                    "description": "Localhost Ollama narrative synthesis grounded strictly in verified RepoLens evidence.",
                    "available": not state.offline_mode,
                },
            ],
            "prompt_presets": PROMPT_PRESETS,
            "retrieval_systems": [
                {"id": "hybrid", "name": "Search Ranking Engine (Exact + BM25F + Graph)", "available": True},
                {"id": "B0", "name": "Exact / Regex", "available": True},
                {"id": "B1", "name": "Flat BM25", "available": True},
                {"id": "B2", "name": "Fielded BM25F", "available": True},
                {"id": "B3", "name": "BM25F + 1-Hop Graph", "available": True},
                {"id": "B4", "name": "BM25F + Function PageRank", "available": True},
                {"id": "B4A", "name": "BM25F + File PageRank", "available": True},
                {"id": "B5", "name": "Dense Embeddings (Offline)", "available": dense_ok, "reason": dense_reason},
                {
                    "id": "B7",
                    "name": "Supervised Ranker (LightGBM/LR)",
                    "available": state.ranker_model is not None,
                    "model_hash": state.ranker_model.model_hash() if state.ranker_model else None,
                    "learner": state.ranker_model.learner if state.ranker_model else None,
                },
            ],
            "dense": {
                "available": dense_ok,
                "reason": dense_reason,
                "default_model": DEFAULT_DENSE_MODEL,
                "candidates": list(CANDIDATE_DENSE_MODELS),
            },
            "ollama": ollama_info,
        }

    @app.post("/api/v1/models/probe")
    async def api_models_probe(request: Request) -> dict[str, Any]:
        if state.offline_mode:
            raise HTTPException(
                status_code=403,
                detail="Local Ollama probe is blocked in strict --offline mode.",
            )
        body = await request.json() if await request.body() else {}
        base_url = str(body.get("base_url") or state.ollama_url).strip()
        try:
            clean = validate_ollama_url(base_url)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        res = await _run_off_loop(check_ollama_health, base_url=clean, timeout_s=2.5)
        if res.get("available"):
            state.ollama_url = clean
        return res

    @app.post("/api/v1/models/config")
    async def api_models_config(request: Request) -> dict[str, Any]:
        body = await request.json()
        mode = str(body.get("operating_mode") or state.operating_mode).strip().lower()
        if mode not in ("deterministic", "retrieval", "local_llm"):
            raise HTTPException(status_code=400, detail=f"Invalid operating_mode: {mode}")
        if mode == "local_llm" and state.offline_mode:
            raise HTTPException(status_code=403, detail="Cannot enable Local LLM mode when --offline is active.")

        with state.lock:
            state.operating_mode = mode
            if "ollama_url" in body and body["ollama_url"]:
                try:
                    state.ollama_url = validate_ollama_url(str(body["ollama_url"]))
                except ValueError as exc:
                    raise HTTPException(status_code=400, detail=str(exc)) from exc
            if "ollama_model" in body:
                m = str(body["ollama_model"] or "").strip()
                state.ollama_model = m or None
            state.ollama_configured = bool(mode == "local_llm" and state.ollama_model and not state.offline_mode)
            if "temperature" in body:
                state.ollama_temperature = max(0.0, min(1.5, float(body["temperature"])))
            if "num_ctx" in body:
                state.ollama_num_ctx = max(512, min(65536, int(body["num_ctx"])))
            if "max_tokens" in body:
                state.ollama_max_tokens = max(32, min(4096, int(body["max_tokens"])))
            if "top_k" in body:
                state.ollama_top_k = max(1, min(20, int(body["top_k"])))
            if "timeout_s" in body:
                state.ollama_timeout_s = max(5.0, min(180.0, float(body["timeout_s"])))
            if "system_preset" in body and str(body["system_preset"]) in PROMPT_PRESETS:
                state.ollama_system_preset = str(body["system_preset"])
            if "custom_system_prompt" in body:
                state.ollama_custom_system_prompt = str(body["custom_system_prompt"] or "")[:4000]

        return await api_models_status()

    @app.post("/api/v1/models/test")
    async def api_models_test(request: Request) -> dict[str, Any]:
        if state.offline_mode:
            raise HTTPException(status_code=403, detail="Model inference test blocked in --offline mode.")
        body = await request.json() if await request.body() else {}
        model = str(body.get("model") or state.ollama_model or "").strip()
        if not model:
            raise HTTPException(status_code=400, detail="Select or enter a local Ollama model first.")
        base_url = str(body.get("base_url") or state.ollama_url).strip()
        try:
            res = await _run_off_loop(
                run_ollama_completion,
                prompt="Reply concisely with 'RepoLens local runtime ready.' and confirm your model name.",
                model=model,
                base_url=base_url,
                temperature=state.ollama_temperature,
                num_ctx=state.ollama_num_ctx,
                max_tokens=64,
                timeout_s=min(20.0, state.ollama_timeout_s),
            )
            return {"ok": True, **res}
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Ollama test completion failed: {exc}") from exc

    @app.post("/api/v1/projects/{project_id}/ask/synthesize")
    async def api_ask_synthesize(project_id: str, request: Request) -> Any:
        if state.offline_mode or not state.ollama_configured or not state.ollama_model:
            raise HTTPException(
                status_code=403,
                detail="Local Ollama synthesis is disabled (switch to Local LLM mode and select an installed model).",
            )
        body = await request.json()
        question = str(body.get("question", "")).strip()
        if not question:
            raise HTTPException(status_code=400, detail="Question must not be empty.")
        ans = _ask_payload(project_id, body)
        model_override = str(body.get("model") or state.ollama_model).strip()
        history = body.get("history") if isinstance(body.get("history"), list) else None
        temp = float(body.get("temperature", state.ollama_temperature))
        want_stream = bool(body.get("stream", False))

        if want_stream:
            prompt = build_grounded_ask_prompt(question=question, answer_payload=ans, history=history)
            sys_p = (
                state.ollama_custom_system_prompt.strip()
                or PROMPT_PRESETS.get(state.ollama_system_preset, PROMPT_PRESETS["architect"])["system"]
            )

            async def _ndjson_gen() -> Any:
                yield (json.dumps({"type": "deterministic", "data": ans}) + "\n").encode("utf-8")
                try:
                    for ch in stream_ollama_completion(
                        prompt=prompt,
                        model=model_override,
                        base_url=state.ollama_url,
                        system_prompt=sys_p,
                        temperature=temp,
                        num_ctx=state.ollama_num_ctx,
                        max_tokens=state.ollama_max_tokens,
                        timeout_s=state.ollama_timeout_s,
                    ):
                        yield (json.dumps({"type": "token", **ch}) + "\n").encode("utf-8")
                except Exception as exc:
                    yield (json.dumps({"type": "error", "detail": str(exc)}) + "\n").encode("utf-8")

            return StreamingResponse(_ndjson_gen(), media_type="application/x-ndjson")

        try:
            synth = await _run_off_loop(
                synthesize_evidence_answer,
                question=question,
                answer_payload=ans,
                base_url=state.ollama_url,
                model=model_override,
                temperature=temp,
                num_ctx=state.ollama_num_ctx,
                max_tokens=state.ollama_max_tokens,
                timeout_s=state.ollama_timeout_s,
                system_preset=state.ollama_system_preset,
                custom_system_prompt=state.ollama_custom_system_prompt,
                history=history,
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Local Ollama request failed: {exc}") from exc
        return {"deterministic": ans, "synthesis": synth}

    return app
