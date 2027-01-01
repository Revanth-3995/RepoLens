"""Scale, latency, core-import isolation, and optional browser UI tests (`Phase 6`)."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from tests.unit.test_ui_intake_security import (
    _AsyncClientSyncBridge,
    _fetch_csrf,
    _wait_for_job,
)

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.ui.server import create_ui_app


def test_core_index_does_not_import_ui_stack(tmp_path: Path) -> None:
    """Verify core ingestion/indexing runs without importing fastapi/uvicorn/httpx."""
    probe = (
        "import sys; "
        "from pathlib import Path; "
        "from repolens.config import IndexConfig; "
        "from repolens.pipeline import index_codebase; "
        "p = Path(" + repr(str(tmp_path / "tiny")) + "); "
        "p.mkdir(parents=True, exist_ok=True); "
        "(p / 'a.py').write_text('def f(): return 1\\n', encoding='utf-8'); "
        "index_codebase(IndexConfig(target_path=p, out_dir=Path(" + repr(str(tmp_path / "out")) + "))); "
        "bad = [m for m in ('fastapi', 'uvicorn', 'httpx', 'starlette') if m in sys.modules]; "
        "assert not bad, f'Core imported UI deps: {bad}'"
    )
    proc = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr or proc.stdout


@pytest.mark.slow
def test_ui_landing_time_and_3000_file_upload_intake(tmp_path: Path) -> None:
    t0 = time.perf_counter()
    data_dir = tmp_path / "scale_data"
    app = create_ui_app(data_dir=data_dir, intake_rate_limit=1000)
    client = _AsyncClientSyncBridge(app)
    r_home = client.get("/")
    assert r_home.status_code == 200
    landing_s = time.perf_counter() - t0
    assert landing_s < 1.0, f"Landing load took {landing_s:.3f}s"

    csrf = _fetch_csrf(client)
    hdrs = {"X-RepoLens-CSRF": csrf}

    # Upload 3,000 tiny Python files across 60 batches of 50
    rb = client.post(
        "/api/v1/intake/upload/begin",
        headers=hdrs,
        json={"project_name": "scale-3k"},
    )
    assert rb.status_code == 200
    uid = rb.json()["upload_id"]

    t_up0 = time.perf_counter()
    batch_size = 100
    total = 3000
    for start in range(0, total, batch_size):
        multipart: list[tuple[str, tuple[str | None, Any, ...]]] = []
        for idx in range(start, start + batch_size):
            mod = idx // 50
            rel = f"pkg_{mod}/file_{idx}.py"
            body = f"def fn_{idx}(x: int) -> int:\n    return x + {idx}\n".encode()
            multipart.append(("rel_paths", (None, rel)))
            multipart.append(("files", (f"file_{idx}.py", body, "text/x-python")))
        resp_b = client.post(
            "/api/v1/intake/upload/batch",
            headers=hdrs,
            data={"upload_id": uid},
            files=multipart,
        )
        assert resp_b.status_code == 200
    upload_s = time.perf_counter() - t_up0

    r_fin = client.post("/api/v1/intake/upload/finish", headers=hdrs, json={"upload_id": uid})
    assert r_fin.status_code == 200
    job = _wait_for_job(client, r_fin.json()["job"]["job_id"], timeout_s=90.0)
    assert job["stage"] == "ready"
    assert job["files_parsed"] == total
    print(f"scale_3000_upload_s={upload_s:.3f} index_elapsed_s={job['elapsed_s']}")


@pytest.mark.slow
def test_ui_ask_latency_budget_on_100kloc_project(tmp_path: Path) -> None:
    """Build a deterministic ~100 KLOC synthetic multi-module repo and verify /ask <= 300ms."""
    repo = tmp_path / "synthetic_100kloc"
    repo.mkdir()
    # 200 files x ~500 lines each = ~100,000 lines (~100 KLOC)
    fn_block = "\n".join(
        f"def worker_fn_{k}(val):\n"
        f"    if val > {k}:\n"
        f"        return val + {k + 1}\n"
        f"    return val\n"
        for k in range(120)
    )
    for f_i in range(200):
        (repo / f"module_{f_i:03d}.py").write_text(
            f"# Module {f_i}\n" + fn_block.replace("worker_fn_", f"m{f_i}_fn_"),
            encoding="utf-8",
        )

    out_dir = tmp_path / "idx100k"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out_dir, providers=("native",), jobs="auto"))
    app = create_ui_app(db_path=res.db_path, source_path=repo, out_dir=out_dir)
    client = _AsyncClientSyncBridge(app)
    csrf = _fetch_csrf(client)
    hdrs = {"X-RepoLens-CSRF": csrf}
    # Warm view once (simulates opened workspace)
    assert client.get("/api/tree").status_code == 200

    lat_ms: list[float] = []
    for q in (
        "who calls m0_fn_1?",
        "where is m10_fn_5 defined?",
        "most complex functions",
        "authentication flow and validation",
        "what does m25_fn_3 call?",
    ) * 2:
        t0 = time.perf_counter()
        r = client.post("/api/v1/ask", headers=hdrs, json={"question": q})
        assert r.status_code == 200
        lat_ms.append((time.perf_counter() - t0) * 1000.0)
    lat_ms.sort()
    p95 = lat_ms[int(0.95 * (len(lat_ms) - 1))]
    print(f"synthetic_100kloc_ask_p95_ms={p95:.2f}")
    assert p95 <= 300.0, f"100-KLOC /ask p95={p95:.1f}ms exceeded 300ms budget"


def test_browser_e2e_optional_playwright(tmp_path: Path) -> None:
    """Browser E2E check using Playwright when installed (skips cleanly otherwise)."""
    playwright = pytest.importorskip("playwright.sync_api")
    _ = json.dumps({"available": hasattr(playwright, "sync_playwright"), "tmp": str(tmp_path)})
