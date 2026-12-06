"""Offline localhost FastAPI backend for the RepoLens Explorer UI (Task D)."""

from __future__ import annotations

import ntpath
import os
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any

from repolens import __version__
from repolens.comprehend.cards import (
    build_file_card,
    build_function_card,
    build_line_card,
    build_module_card,
    build_project_card,
)
from repolens.comprehend.render import render_card_markdown
from repolens.config import IndexConfig
from repolens.evidence.builder import build_evidence_bundle
from repolens.evidence.render import render_bundle_markdown
from repolens.graph.enums import EdgeKind, NodeKind, ParseStatus
from repolens.graph.ir import GraphIR
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view

_VALID_EDGE_VIEWS = frozenset({"native", "naive_name", "pycg"})

_STATIC_DIR = Path(__file__).resolve().parent / "static"


class ExplorerState:
    """In-memory cached graph + retrieval state per edge_view with thread-safe indexing status."""

    def __init__(
        self,
        *,
        db_path: Path,
        source_path: Path | None = None,
        out_dir: Path | None = None,
        default_edge_view: str = "native",
    ) -> None:
        self.db_path = db_path
        self.source_path = source_path
        self.out_dir = out_dir or db_path.parent
        self.default_edge_view = default_edge_view
        self.status: str = "indexing" if not db_path.is_file() and source_path else "ready"
        self.error: str | None = None
        self._lock = threading.Lock()
        self._graphs: dict[str, GraphIR] = {}
        self._indices: dict[str, RetrievalIndex] = {}
        self._adjs: dict[str, FunctionGraphAdj] = {}

    def ensure_indexed(self) -> None:
        if self.db_path.is_file():
            self.status = "ready"
            return
        if self.source_path is None:
            self.status = "error"
            self.error = f"Database not found: {self.db_path}"
            return
        with self._lock:
            if self.db_path.is_file():
                self.status = "ready"
                return
            self.status = "indexing"
            try:
                res = index_codebase(
                    IndexConfig(
                        target_path=self.source_path,
                        out_dir=self.out_dir,
                        providers=("native",),
                    )
                )
                self.db_path = Path(res.db_path)
                self.status = "ready"
            except Exception as exc:  # pragma: no cover - surfaced cleanly via API
                self.status = "error"
                self.error = str(exc)

    def get_view(
        self, edge_view: str = "native"
    ) -> tuple[GraphIR, RetrievalIndex, FunctionGraphAdj]:
        self.ensure_indexed()
        if self.status != "ready":
            raise RuntimeError(self.error or "Index unavailable")
        ev = edge_view if edge_view in _VALID_EDGE_VIEWS else self.default_edge_view
        with self._lock:
            if ev not in self._graphs:
                with SQLiteStore(self.db_path) as store:
                    g = load_graph_for_edge_view(store, edge_view=ev)
                idx, _ = RetrievalIndex.load_or_build(
                    g, cache_dir=self.db_path.parent / "retrieval_cache"
                )
                adj = FunctionGraphAdj.build(g, idx, edge_view=ev)
                self._graphs[ev] = g
                self._indices[ev] = idx
                self._adjs[ev] = adj
            return self._graphs[ev], self._indices[ev], self._adjs[ev]

    def indexed_root(self, graph: GraphIR) -> Path | None:
        if graph.snapshot.root_path:
            p = Path(graph.snapshot.root_path)
            if p.exists():
                return p.parent if graph.snapshot.input_kind == "single_file" else p
        if self.source_path and self.source_path.exists():
            return self.source_path.parent if self.source_path.is_file() else self.source_path
        return None


def _safe_canonical_file(root_dir: Path, rel_path: str) -> Path:
    """Resolve `rel_path` strictly inside `root_dir`, refusing any `..` or outside traversal."""
    clean = rel_path.replace("\\", "/")
    if (
        ntpath.splitdrive(rel_path)[0]
        or os.path.isabs(rel_path)
        or clean.startswith("/")
        or ".." in clean.split("/")
    ):
        raise PermissionError("Path traversal outside indexed root is forbidden.")
    root_resolved = root_dir.resolve()
    cand = (root_resolved / clean).resolve()
    if not cand.is_relative_to(root_resolved):
        raise PermissionError("Resolved file escapes indexed repository root.")
    return cand


def create_ui_app(
    *,
    db_path: Path,
    source_path: Path | None = None,
    out_dir: Path | None = None,
    background_index: bool = False,
) -> Any:
    """Build FastAPI application serving offline RepoLens UI & API endpoints cleanly."""
    from fastapi import FastAPI, HTTPException, Query, Response

    state = ExplorerState(
        db_path=db_path,
        source_path=source_path,
        out_dir=out_dir,
    )
    if not state.db_path.is_file() and source_path is not None:
        if background_index:
            threading.Thread(target=state.ensure_indexed, daemon=True).start()
        else:
            state.ensure_indexed()

    app = FastAPI(title="RepoLens Offline Explorer", version=__version__)
    app.state.explorer = state

    class _OfflineCSPMiddleware:
        def __init__(self, inner: Any) -> None:
            self.inner = inner

        async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
            if scope.get("type") != "http":
                await self.inner(scope, receive, send)
                return

            async def _send(message: Any) -> None:
                if message.get("type") == "http.response.start":
                    hdrs = list(message.get("headers", []))
                    hdrs.extend(
                        [
                            (
                                b"content-security-policy",
                                b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none';",
                            ),
                            (b"x-content-type-options", b"nosniff"),
                        ]
                    )
                    message["headers"] = hdrs
                await send(message)

            await self.inner(scope, receive, _send)

    app.add_middleware(_OfflineCSPMiddleware)

    @app.get("/")
    async def root_index() -> Response:
        return Response(
            content=(_STATIC_DIR / "index.html").read_bytes(),
            media_type="text/html; charset=utf-8",
        )

    @app.get("/static/{asset}")
    async def serve_static(asset: str) -> Response:
        if "/" in asset or "\\" in asset or ".." in asset:
            raise HTTPException(status_code=403, detail="Invalid static asset path")
        target = (_STATIC_DIR / asset).resolve()
        if not target.is_relative_to(_STATIC_DIR.resolve()) or not target.is_file():
            raise HTTPException(status_code=404, detail="Static asset not found")
        mime = (
            "application/javascript; charset=utf-8"
            if asset.endswith(".js")
            else (
                "text/css; charset=utf-8" if asset.endswith(".css") else "text/plain; charset=utf-8"
            )
        )
        return Response(content=target.read_bytes(), media_type=mime)

    @app.get("/api/health")
    async def api_health() -> dict[str, Any]:
        if state.status == "indexing":
            return {"status": "indexing", "offline": True, "llm": False, "version": __version__}
        if state.status == "error":
            return {"status": "error", "error": state.error, "offline": True, "llm": False}
        g, _, _ = state.get_view("native")
        return {
            "status": "ready",
            "offline": True,
            "llm": False,
            "version": __version__,
            "root_name": g.snapshot.root_name,
            "graph_hash": g.snapshot.graph_hash,
            "files_total": len(g.files),
            "nodes_total": len(g.nodes),
            "edges_total": len(g.edges),
        }

    @app.get("/api/stats")
    async def api_stats(edge_view: str = Query("native")) -> dict[str, Any]:
        g, _, _ = state.get_view(edge_view)
        card = build_project_card(g)
        return {"card": card, "markdown": render_card_markdown(card)}

    @app.get("/api/tree")
    async def api_tree(edge_view: str = Query("native")) -> dict[str, Any]:
        g, _, _ = state.get_view(edge_view)
        syms_by_file: dict[str, list[dict[str, Any]]] = {}
        for n in sorted(g.nodes, key=lambda x: (x.start_line or 0, x.qualified_name or "")):
            if n.file_id and n.kind != NodeKind.MODULE:
                syms_by_file.setdefault(n.file_id, []).append(
                    {
                        "id": n.id,
                        "name": n.name,
                        "qualified_name": n.qualified_name,
                        "kind": n.kind.value,
                        "start_line": n.start_line,
                        "end_line": n.end_line,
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
        return {"root_name": g.snapshot.root_name, "files": files_out}

    @app.get("/api/search")
    async def api_search(
        q: str = Query(..., min_length=1),
        system: str = Query("B2"),
        edge_view: str = Query("native"),
        top_k: int = Query(12, ge=1, le=50),
        evidence: bool = Query(True),
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        g, idx, adj = state.get_view(edge_view)
        sys_up = system.strip().upper()
        if sys_up not in ("B2", "B3", "B4", "B4A"):
            sys_up = "B2"
        hits, _meta = run_system_query(sys_up, idx, adj, "q_ui", q, top_k=top_k)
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

    @app.get("/api/bundle")
    async def api_bundle(
        q: str = Query(...),
        doc_id: str = Query(...),
        system: str = Query("B2"),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        g, idx, _ = state.get_view(edge_view)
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

    @app.get("/api/card")
    async def api_card(
        level: str = Query("project"),
        target: str = Query("."),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        g, _, _ = state.get_view(edge_view)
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

    @app.get("/api/neighbourhood")
    async def api_neighbourhood(
        node_id: str = Query(...),
        depth: int = Query(1, ge=1, le=3),
        max_nodes: int = Query(120, ge=5, le=300),
        edge_view: str = Query("native"),
        kinds: str = Query(""),
        statuses: str = Query(""),
    ) -> dict[str, Any]:
        g, _, _ = state.get_view(edge_view)
        nodes_by_id = {n.id: n for n in g.nodes}
        files_by_id = {f.id: f for f in g.files}
        resolutions = {r.edge_id: r for r in g.edge_resolutions}
        if node_id not in nodes_by_id:
            raise HTTPException(status_code=404, detail=f"Node not found: {node_id}")

        kind_filter = {k.strip().lower() for k in kinds.split(",") if k.strip()}
        status_filter = {s.strip().lower() for s in statuses.split(",") if s.strip()}

        adj: dict[str, list[Any]] = {}
        for e in g.edges:
            if e.kind == EdgeKind.CONTAINS:
                continue
            if kind_filter and e.kind.value not in kind_filter:
                continue
            if status_filter and e.status.value not in status_filter:
                continue
            adj.setdefault(e.src, []).append(e)
            if e.dst:
                adj.setdefault(e.dst, []).append(e)
            for cid in e.candidates:
                adj.setdefault(cid, []).append(e)

        visited_nodes: set[str] = {node_id}
        kept_edges: dict[str, Any] = {}
        q_bfs: deque[tuple[str, int]] = deque([(node_id, 0)])
        truncated = False

        while q_bfs:
            cur, d = q_bfs.popleft()
            if d >= depth:
                continue
            for e in sorted(adj.get(cur, []), key=lambda x: x.id):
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

    @app.get("/api/source")
    async def api_source(
        file: str = Query(...),
        start_line: int = Query(1, ge=1),
        end_line: int = Query(200, ge=1),
        edge_view: str = Query("native"),
    ) -> dict[str, Any]:
        g, _, _ = state.get_view(edge_view)
        root_dir = state.indexed_root(g)
        if root_dir is None:
            raise HTTPException(
                status_code=404, detail="Indexed source root not available on disk."
            )
        try:
            fp = _safe_canonical_file(root_dir, file)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if not fp.is_file():
            raise HTTPException(status_code=404, detail=f"File not found: {file}")

        norm = file.replace("\\", "/").lstrip("./")
        frec = next((f for f in g.files if f.repo_rel_path == norm), None)
        if frec is None:
            raise HTTPException(
                status_code=403, detail="Requested file is not in indexed repository snapshot."
            )

        raw = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        lo = max(1, start_line)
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
            "lines": [{"line": ln, "text": raw[ln - 1]} for ln in range(lo, hi + 1)],
        }

    return app
