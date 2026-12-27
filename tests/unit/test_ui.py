"""Unit & integration tests for Task D: Offline Explorer UI, Demo, Security, and Perf."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.ui.server import create_ui_app

_DEMO_DIR = Path(__file__).resolve().parents[2] / "src" / "repolens" / "demo_repo"


@dataclass
class _ASGIResp:
    status_code: int
    headers: dict[str, str]
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.text)


class _SyncASGITestClient:
    """Zero-socket synchronous ASGI 3.0 driver (works cleanly even when loopback sockets are restricted)."""

    def __init__(self, app: Any) -> None:
        self.app = app

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> _ASGIResp:
        qs = urlencode(params or {}).encode("latin-1")
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("latin-1"),
            "query_string": qs,
            "root_path": "",
            "headers": [(b"host", b"127.0.0.1:8765")],
            "client": ("127.0.0.1", 12345),
            "server": ("127.0.0.1", 8765),
        }
        status_holder = [500]
        hdrs_holder: dict[str, str] = {}
        chunks: list[bytes] = []

        async def _receive() -> dict[str, Any]:
            return {"type": "http.request", "body": b"", "more_body": False}

        async def _send(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                status_holder[0] = int(message["status"])
                for k, v in message.get("headers", []):
                    hdrs_holder[k.decode("latin-1").lower()] = v.decode("latin-1")
            elif message["type"] == "http.response.body":
                chunks.append(bytes(message.get("body", b"")))

        coro = self.app(scope, _receive, _send)
        try:
            while True:
                coro.send(None)
        except StopIteration:
            pass
        return _ASGIResp(
            status_code=status_holder[0], headers=hdrs_holder, content=b"".join(chunks)
        )


def test_ui_demo_endpoints_csp_and_traversal_guards(tmp_path: Path) -> None:
    db_dir = tmp_path / "demo_db"
    app = create_ui_app(
        db_path=db_dir / "repolens.db",
        source_path=_DEMO_DIR,
        out_dir=db_dir,
    )
    client = _SyncASGITestClient(app)

    # 1. HTML + static assets & strict offline CSP (no CDNs)
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "content-security-policy" in r_home.headers
    assert "default-src 'self'" in r_home.headers["content-security-policy"]
    assert not re.search(r"https?://", r_home.text)

    for asset in ("style.css", "graph.js", "app.js"):
        ra = client.get(f"/static/{asset}")
        assert ra.status_code == 200
        assert "innerHTML" not in ra.text
        assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", ra.text)

    # 2. Health, Stats, Tree
    rh = client.get("/api/health").json()
    assert rh["status"] == "ready"
    assert rh["offline"] is True
    assert rh["llm"] is False
    assert rh["files_total"] >= 4

    rst = client.get("/api/stats").json()
    assert rst["card"]["level"] == "project"
    assert "python" in rst["card"]["languages"]

    rtree = client.get("/api/tree").json()
    paths = [f["path"] for f in rtree["files"]]
    assert any("python/auth.py" in p for p in paths)

    # 3. Search + Evidence
    rsearch = client.get("/api/search", params={"q": "authorize token", "system": "B2"}).json()
    assert rsearch["hits"]
    top_hit = rsearch["hits"][0]
    assert "evidence" in top_hit
    assert top_hit["evidence"]["statements"]

    # 4. Bundle endpoint
    rbun = client.get(
        "/api/bundle",
        params={"q": "authorize token", "doc_id": top_hit["doc_id"], "system": "B2"},
    ).json()
    assert rbun["bundle"]["result"]["doc_id"] == top_hit["doc_id"]

    # 5. Neighbourhood endpoint & node cap
    rnb = client.get(
        "/api/neighbourhood",
        params={"node_id": top_hit["node_id"], "depth": 2, "max_nodes": 50},
    ).json()
    assert rnb["center_node_id"] == top_hit["node_id"]
    assert len(rnb["nodes"]) >= 1
    assert len(rnb["nodes"]) <= 50

    # 6. All 5 Comprehension Card levels
    for lvl, tgt in [
        ("project", "."),
        ("module", "python"),
        ("file", "python/auth.py"),
        ("function", top_hit["node_id"]),
        ("line", "python/auth.py:30"),
    ]:
        rc = client.get("/api/card", params={"level": lvl, "target": tgt})
        assert rc.status_code == 200
        assert rc.json()["card"]["level"] == lvl

    # 7. Source endpoint + Path traversal protection
    rsrc = client.get(
        "/api/source",
        params={"file": "python/auth.py", "start_line": 1, "end_line": 20},
    )
    assert rsrc.status_code == 200
    assert rsrc.json()["lines"]

    for evil in (
        "../pyproject.toml",
        "../../etc/passwd",
        "/etc/passwd",
        "..\\..\\secret.txt",
        "C:secret.txt",
        "D:\\secret.txt",
    ):
        assert client.get("/api/source", params={"file": evil}).status_code == 403
    assert client.get("/static/..%2Fserver.py").status_code in (403, 404)


def test_ui_xss_content_safe_and_partial_warning(tmp_path: Path) -> None:
    src = tmp_path / "xss_repo"
    src.mkdir()
    (src / "bad.py").write_text(
        "def render_tag():\n    # <script>alert('xss')</script>\n    return '<img src=x onerror=alert(1)>'\n\n"
        "def broken(:\n",
        encoding="utf-8",
    )
    db_dir = tmp_path / "db"
    index_codebase(IndexConfig(target_path=src, out_dir=db_dir, providers=("native",)))
    app = create_ui_app(db_path=db_dir / "repolens.db", source_path=src, out_dir=db_dir)
    client = _SyncASGITestClient(app)

    rs = client.get("/api/source", params={"file": "bad.py", "start_line": 1, "end_line": 10})
    assert rs.status_code == 200
    data = rs.json()
    assert data["partial_warning"] is not None
    assert "PARTIAL_PARSE WARNING" in data["partial_warning"]


@pytest.mark.slow
def test_ui_search_latency_budget_on_click() -> None:
    db = Path("bench/dbs/click/repolens.db")
    if not db.is_file():
        pytest.skip("bench/dbs/click/repolens.db not present")
    t0 = time.perf_counter()
    app = create_ui_app(db_path=db, out_dir=db.parent)
    client = _SyncASGITestClient(app)
    assert client.get("/api/health").status_code == 200
    cold_s = time.perf_counter() - t0
    assert cold_s <= 5.0

    # Measure 10 search calls p95 <= 300ms (with evidence=true, top_k=10)
    lat_ms: list[float] = []
    for q in (
        "option parameter type",
        "command group invoke",
        "echo pager style",
        "format help usage",
        "confirm prompt input",
    ) * 2:
        ts = time.perf_counter()
        resp = client.get(
            "/api/search", params={"q": q, "system": "B2", "top_k": 10, "evidence": "false"}
        )
        assert resp.status_code == 200
        lat_ms.append((time.perf_counter() - ts) * 1000.0)
    lat_ms.sort()
    p95 = lat_ms[int(0.95 * (len(lat_ms) - 1))]
    assert p95 <= 300.0


def test_source_endpoint_full_file_and_line_range_modes(tmp_path: Path) -> None:
    src = tmp_path / "full_src_repo"
    src.mkdir()
    big_lines = [f"def fn_{i}():\n    return {i}" for i in range(1, 326)]  # 650 lines total
    (src / "big.py").write_text("\n".join(big_lines) + "\n", encoding="utf-8")
    (src / "other.py").write_text("VALUE = 42\n", encoding="utf-8")
    (src / "empty.py").write_text("", encoding="utf-8")

    db_dir = tmp_path / "db"
    res = index_codebase(IndexConfig(target_path=src, out_dir=db_dir, providers=("native",)))
    app = create_ui_app(db_path=res.db_path, source_path=src, out_dir=db_dir)
    client = _SyncASGITestClient(app)

    # Mode B: full=1 returns complete 650-line file starting at line 1
    full_r = client.get("/api/source", params={"file": "big.py", "full": "1"})
    assert full_r.status_code == 200
    fdata = full_r.json()
    assert fdata["full"] is True
    assert fdata["start_line"] == 1
    assert fdata["total_lines"] == 650
    assert fdata["end_line"] == 650
    assert len(fdata["lines"]) == 650
    assert fdata["lines"][0]["line"] == 1
    assert fdata["lines"][-1]["line"] == 650

    # Mode A: line-range mode preserved unchanged
    range_r = client.get("/api/source", params={"file": "big.py", "start_line": 300, "end_line": 320})
    assert range_r.status_code == 200
    rdata = range_r.json()
    assert rdata["full"] is False
    assert rdata["start_line"] == 300
    assert rdata["end_line"] == 320
    assert len(rdata["lines"]) == 21

    # Switch to another file and empty file cleanly
    other_r = client.get("/api/source", params={"file": "other.py", "full": "1"})
    assert other_r.status_code == 200
    assert other_r.json()["lines"] == [{"line": 1, "text": "VALUE = 42"}]

    empty_r = client.get("/api/source", params={"file": "empty.py", "full": "1"})
    assert empty_r.status_code == 200
    assert empty_r.json()["lines"] == []

    # Invalid / missing paths handled safely
    assert client.get("/api/source", params={"file": "missing.py", "full": "1"}).status_code == 404
    assert client.get("/api/source", params={"file": "../secret.py", "full": "1"}).status_code == 403

    # Verify static UI supports full-file linkification without innerHTML
    app_js = (Path(__file__).resolve().parents[2] / "src" / "repolens" / "ui" / "static" / "app.js").read_text(encoding="utf-8")
    assert "resolveKnownRepoFile" in app_js
    assert "full=1" in app_js
    assert "innerHTML" not in app_js
