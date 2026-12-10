"""Tests for UI intake pipelines (2A upload/zip, 2B local), security guards, lifecycle, and offline proof."""

from __future__ import annotations

import asyncio
import contextlib
import io
import re
import socket
import sqlite3
import subprocess
import time
import zipfile
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from repolens.cli import app as cli_app
from repolens.ui.intake import IntakeError, extract_zip_safely, pick_local_folder, scan_local_path
from repolens.ui.security import safe_canonical_file
from repolens.ui.server import create_ui_app
from repolens.ui.storage import ProjectStore


class _AsyncClientSyncBridge:
    """Synchronous wrapper over `httpx.AsyncClient(ASGITransport)` with zero real sockets."""

    def __init__(self, app: Any, *, headers: dict[str, str] | None = None) -> None:
        self.app = app
        self.default_headers = dict(headers or {})
        self.cookies: dict[str, str] = {}

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        cookies: dict[str, str] | None = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        async def _go() -> httpx.Response:
            merged_hdrs = {**self.default_headers, **(headers or {})}
            merged_cookies = {**self.cookies, **(cookies or {})}
            transport = httpx.ASGITransport(app=self.app)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://127.0.0.1:8765",
                headers=merged_hdrs,
                cookies=merged_cookies,
            ) as client:
                resp = await client.request(
                    method, url, json=json, data=data, files=files, params=params
                )
                for k, v in resp.cookies.items():
                    self.cookies[k] = v
                return resp

        return asyncio.run(_go())

    def get(self, url: str, **kw: Any) -> httpx.Response:
        return self.request("GET", url, **kw)

    def post(self, url: str, **kw: Any) -> httpx.Response:
        return self.request("POST", url, **kw)

    def patch(self, url: str, **kw: Any) -> httpx.Response:
        return self.request("PATCH", url, **kw)

    def delete(self, url: str, **kw: Any) -> httpx.Response:
        return self.request("DELETE", url, **kw)


def _fetch_csrf(client: _AsyncClientSyncBridge) -> str:
    r = client.get("/")
    assert r.status_code == 200
    m = re.search(r'<meta name="repolens-csrf" content="([^"]+)"', r.text)
    assert m is not None
    return m.group(1)


def _wait_for_job(client: _AsyncClientSyncBridge, job_id: str, timeout_s: float = 20.0) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        rj = client.get(f"/api/v1/jobs/{job_id}")
        assert rj.status_code == 200
        data = rj.json()
        if data.get("finished"):
            return dict(data)
        time.sleep(0.05)
    raise AssertionError(f"Indexing job {job_id} did not finish within {timeout_s}s")


# ---------------------------------------------------------------------------
# 2A. Hostile Zip & Batched Upload Tests
# ---------------------------------------------------------------------------


def _make_zip_bytes(entries: list[tuple[str, bytes, int | None]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content, ext_attr in entries:
            zi = zipfile.ZipInfo(name)
            zi.compress_type = zipfile.ZIP_DEFLATED
            if ext_attr is not None:
                zi.external_attr = ext_attr
            zf.writestr(zi, content)
    return buf.getvalue()


@pytest.mark.parametrize(
    ("evil_name", "payload", "ext_attr", "expected_code"),
    [
        ("../../evil.py", b"x=1\n", None, "ZIP_UNSAFE_PATH"),
        ("/etc/passwd", b"root:x:0\n", None, "ZIP_UNSAFE_PATH"),
        ("C:\\windows\\win.ini", b"[win]\n", None, "ZIP_UNSAFE_PATH"),
        ("sub/PROGRA~1/a.py", b"x=1\n", None, "ZIP_UNSAFE_PATH"),
        ("sub/stream.py:hidden", b"x=1\n", None, "ZIP_UNSAFE_PATH"),
        ("link.py", b"/etc/passwd", (0o120777 << 16), "ZIP_SYMLINK_REJECTED"),
        ("devnull", b"", (0o060666 << 16), "ZIP_SPECIAL_FILE_REJECTED"),
    ],
)
def test_extract_zip_rejects_hostile_entries(
    tmp_path: Path,
    evil_name: str,
    payload: bytes,
    ext_attr: int | None,
    expected_code: str,
) -> None:
    zbytes = _make_zip_bytes([(evil_name, payload, ext_attr)])
    with pytest.raises(IntakeError) as exc_info:
        extract_zip_safely(zbytes, tmp_path / "dest")
    assert exc_info.value.code == expected_code


def test_extract_zip_bomb_and_nested_archives(tmp_path: Path) -> None:
    # 1. Ratio / streaming bomb with tiny max_extracted_bytes threshold
    repetitive = b"A" * 1_500_000
    bomb_bytes = _make_zip_bytes([("proj/huge.py", repetitive, None)])
    with pytest.raises(IntakeError) as exc_info:
        extract_zip_safely(bomb_bytes, tmp_path / "bomb", max_ratio=5.0)
    assert exc_info.value.code == "ZIP_BOMB_RATIO"

    # 2. Nested archives are NOT unpacked; __MACOSX/.DS_Store are ignored; single root stripped; unicode works
    nested = _make_zip_bytes([("evil.txt", b"boom", None)])
    good_zip = _make_zip_bytes(
        [
            ("__MACOSX/._app.py", b"appledouble", None),
            ("myproj/.DS_Store", b"dsstore", None),
            ("myproj/café dir/app main.py", "def café_fn():\n    return 7\n".encode(), None),
            ("myproj/bundle.zip", nested, None),
        ]
    )
    out = tmp_path / "ok"
    res = extract_zip_safely(good_zip, out)
    assert res["stripped_root"] == "myproj"
    assert res["skipped_metadata"] == 2
    assert res["skipped_nested_archives"] == 1
    assert (out / "café dir" / "app main.py").is_file()
    assert not (out / "bundle.zip").exists()
    assert not (out / "evil.txt").exists()


def test_upload_batched_unicode_and_cancel_cleanup(tmp_path: Path) -> None:
    data_dir = tmp_path / "ui_data"
    app = create_ui_app(data_dir=data_dir)
    client = _AsyncClientSyncBridge(app)
    csrf = _fetch_csrf(client)
    hdrs = {"X-RepoLens-CSRF": csrf}

    # Cancel flow cleans up staging directory
    rb0 = client.post(
        "/api/v1/intake/upload/begin",
        headers=hdrs,
        json={"project_name": "temp-cancel"},
    )
    assert rb0.status_code == 200
    uid0 = rb0.json()["upload_id"]
    assert (data_dir / "staging" / uid0).is_dir()
    rc0 = client.post("/api/v1/intake/upload/cancel", headers=hdrs, json={"upload_id": uid0})
    assert rc0.status_code == 200 and rc0.json()["cancelled"] is True
    assert not (data_dir / "staging" / uid0).exists()

    # Successful batched upload with spaces & non-ASCII names + retry overwrite
    rb = client.post(
        "/api/v1/intake/upload/begin",
        headers=hdrs,
        json={"project_name": "Café App"},
    )
    uid = rb.json()["upload_id"]
    files_payload = [
        ("rel_paths", (None, "Café Repo/src module/app logic.py")),
        (
            "files",
            (
                "app logic.py",
                b"def greet_user(name: str) -> str:\n    return f'Hello {name}'\n",
                "text/x-python",
            ),
        ),
        ("rel_paths", (None, "Café Repo/README.md")),
        ("files", ("README.md", b"# Cafe Repo\nUploaded fixture.\n", "text/markdown")),
    ]
    rbatch1 = client.post(
        "/api/v1/intake/upload/batch",
        headers=hdrs,
        data={"upload_id": uid},
        files=files_payload,
    )
    assert rbatch1.status_code == 200
    # Retrying identical batch stays idempotent
    rbatch2 = client.post(
        "/api/v1/intake/upload/batch",
        headers=hdrs,
        data={"upload_id": uid},
        files=files_payload,
    )
    assert rbatch2.json()["total_files"] == 2

    rfin = client.post("/api/v1/intake/upload/finish", headers=hdrs, json={"upload_id": uid})
    assert rfin.status_code == 200
    job = _wait_for_job(client, rfin.json()["job"]["job_id"])
    assert job["stage"] == "ready", job
    pid = rfin.json()["project"]["id"]

    rask = client.post(
        f"/api/v1/projects/{pid}/ask",
        headers=hdrs,
        json={"question": "where is greet_user defined?"},
    )
    assert rask.status_code == 200
    assert rask.json()["intent"] == "DEFINE"
    assert rask.json()["results"][0]["file"] == "src module/app logic.py"


# ---------------------------------------------------------------------------
# 2B. Local Folder, Confirmation, Picker Fallback & Lifecycle + Offline Proof
# ---------------------------------------------------------------------------


def test_local_intake_single_file_confirmation_and_lifecycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "my space repo" / "répertoire"
    src.mkdir(parents=True)
    for i in range(4):
        (src / f"mod_{i}.py").write_text(f"def fn_{i}():\n    return {i}\n", encoding="utf-8")

    # Threshold confirmation unit check
    scan_small = scan_local_path(str(src), warn_files=2)
    assert scan_small["requires_confirmation"] is True
    assert scan_small["languages"]["python"] == 4

    # Single-file scan check
    single_scan = scan_local_path(str(src / "mod_0.py"))
    assert single_scan["input_kind"] == "single_file"
    assert single_scan["total_files"] == 1

    # Picker graceful fallback when subprocess fails/times out
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: (_ for _ in ()).throw(subprocess.TimeoutExpired("python", 1)),
    )
    pick_res = pick_local_folder(timeout_seconds=1)
    assert pick_res["status"] == "unavailable"
    assert "full path" in pick_res["reason"].lower()

    # Full app local folder open -> index -> rename -> schema mismatch -> reindex -> delete preserves local source!
    data_dir = tmp_path / "data"
    app = create_ui_app(data_dir=data_dir)
    client = _AsyncClientSyncBridge(app)
    csrf = _fetch_csrf(client)
    hdrs = {"X-RepoLens-CSRF": csrf}

    r_open = client.post(
        "/api/v1/intake/local/open",
        headers=hdrs,
        json={"path": str(src)},
    )
    assert r_open.status_code == 200
    pid = r_open.json()["project"]["id"]
    job = _wait_for_job(client, r_open.json()["job"]["job_id"])
    assert job["stage"] == "ready", job

    # Rename project
    r_ren = client.patch(f"/api/v1/projects/{pid}", headers=hdrs, json={"name": "Renamed Local"})
    assert r_ren.status_code == 200
    assert r_ren.json()["project"]["name"] == "Renamed Local"

    # Simulate old DB schema mismatch
    db_file = Path(r_ren.json()["project"]["db_path"])
    conn = sqlite3.connect(db_file)
    try:
        conn.execute("DELETE FROM schema_migrations WHERE version > 1")
        conn.commit()
    finally:
        conn.close()

    r_list = client.get("/api/v1/projects").json()["projects"]
    assert r_list[0]["schema_mismatch"] is True
    assert r_list[0]["status"] == "needs_reindex"

    # Delete local project: DB removed, USER SOURCE FOLDER KEPT INTACT!
    r_del = client.delete(f"/api/v1/projects/{pid}", headers=hdrs)
    assert r_del.status_code == 200
    assert not db_file.exists()
    assert (src / "mod_0.py").is_file()


def test_security_csrf_host_origin_remote_traversal_and_rate_limit(tmp_path: Path) -> None:
    repo = tmp_path / "sec_repo"
    repo.mkdir()
    (repo / "app.py").write_text("def hello():\n    return 1\n", encoding="utf-8")
    outside = tmp_path / "secret.txt"
    outside.write_text("TOP_SECRET", encoding="utf-8")
    with contextlib.suppress(OSError, NotImplementedError):
        (repo / "escape_link.py").symlink_to(outside)

    app = create_ui_app(
        data_dir=tmp_path / "data",
        allow_remote=True,
        remote_access_token="tok_remote_ok",
        intake_rate_limit=3,
    )
    client = _AsyncClientSyncBridge(app)

    # 1. Remote token required on / and /api
    assert client.get("/").status_code == 401
    assert client.get("/api/v1/health").status_code == 401

    r_auth = client.get("/?token=tok_remote_ok")
    assert r_auth.status_code == 200
    m = re.search(r'<meta name="repolens-csrf" content="([^"]+)"', r_auth.text)
    assert m is not None
    csrf = m.group(1)

    # 2. Bad Host rejected with 403 when allow_remote=False
    local_app = create_ui_app(source_path=repo, out_dir=tmp_path / "out", intake_rate_limit=2)
    lc = _AsyncClientSyncBridge(local_app)
    l_csrf = _fetch_csrf(lc)
    assert lc.get("/api/health", headers={"Host": "evil.attacker.com"}).status_code == 403
    assert (
        lc.get("/api/health", headers={"Origin": "https://evil.attacker.com"}).status_code == 403
    )

    # 3. Missing/wrong CSRF rejected on mutations
    assert lc.post("/api/v1/projects/demo").status_code == 403
    assert lc.post("/api/v1/projects/demo", headers={"X-RepoLens-CSRF": "wrong"}).status_code == 403

    # 4. Path traversal / Windows ADS / 8.3 shortname / trailing dot-space rejected
    evil_paths = [
        "../secret.txt",
        "%2e%2e%2fsecret.txt",
        "%252e%252e%252fsecret.txt",
        "PROGRA~1/app.py",
        "app.py:ads",
        "app.py.",
        "app.py ",
    ]
    if (repo / "escape_link.py").is_symlink():
        evil_paths.append("escape_link.py")
    for evil in evil_paths:
        assert lc.get("/api/source", params={"file": evil}).status_code == 403
        with pytest.raises(PermissionError):
            safe_canonical_file(repo, evil)

    # 5. Rate limiter blocks burst above intake_rate_limit=2
    for _i in range(2):
        ok_r = lc.post(
            "/api/v1/intake/local/scan",
            headers={"X-RepoLens-CSRF": l_csrf},
            json={"path": str(repo)},
        )
        assert ok_r.status_code == 200
    rate_r = lc.post(
        "/api/v1/intake/local/scan",
        headers={"X-RepoLens-CSRF": l_csrf},
        json={"path": str(repo)},
    )
    assert rate_r.status_code == 429

    # Keep flake8/ruff happy using remote csrf var
    assert client.get("/api/v1/health", headers={"X-RepoLens-CSRF": csrf}).status_code == 200


def test_offline_socket_blocked_and_cli_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = tmp_path / "offline_repo"
    repo.mkdir()
    (repo / "main.py").write_text("def compute():\n    return 99\n", encoding="utf-8")

    # Hard-block outbound network connections (allow only asyncio internal loopback self-pipe on Windows)
    orig_connect = socket.socket.connect

    def _no_remote_connect(sock_self: socket.socket, address: Any) -> Any:
        host = address[0] if isinstance(address, tuple) and address else ""
        if host == "127.0.0.1":
            return orig_connect(sock_self, address)
        raise AssertionError(f"Outbound network connection forbidden in offline UI/Q&A path: {address}")

    import urllib.request

    monkeypatch.setattr(socket.socket, "connect", _no_remote_connect)
    monkeypatch.setattr(
        socket,
        "create_connection",
        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("Outbound create_connection forbidden")),
    )
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("Outbound urlopen forbidden")),
    )

    data_dir = tmp_path / "offline_data"
    app = create_ui_app(data_dir=data_dir, offline=True)
    client = _AsyncClientSyncBridge(app)
    csrf = _fetch_csrf(client)
    hdrs = {"X-RepoLens-CSRF": csrf}

    # Offline disables GitHub cleanly (404)
    assert client.get("/api/v1/intake/github/status").json()["offline"] is True
    assert client.post("/api/v1/intake/github/inspect", headers=hdrs, json={"url": "a/b"}).status_code == 404

    # Local open + index + ask work cleanly with sockets blocked!
    ro = client.post("/api/v1/intake/local/open", headers=hdrs, json={"path": str(repo)})
    assert ro.status_code == 200
    job = _wait_for_job(client, ro.json()["job"]["job_id"])
    assert job["stage"] == "ready"
    pid = ro.json()["project"]["id"]
    ra = client.post(
        f"/api/v1/projects/{pid}/ask",
        headers=hdrs,
        json={"question": "where is compute defined?"},
    )
    assert ra.status_code == 200
    assert ra.json()["results"][0]["name"] == "compute"

    # CLI checks: projects list/delete/clear & remote refusal without --allow-remote
    runner = CliRunner()
    res_list = runner.invoke(cli_app, ["projects", "list", "--data-dir", str(data_dir)])
    assert res_list.exit_code == 0
    assert pid in res_list.output

    res_del = runner.invoke(cli_app, ["projects", "delete", pid, "--data-dir", str(data_dir)])
    assert res_del.exit_code == 0

    res_clear = runner.invoke(cli_app, ["projects", "clear", "--data-dir", str(data_dir)])
    assert res_clear.exit_code == 0

    # Non-loopback bind without --allow-remote exits code 2 immediately
    res_rem = runner.invoke(cli_app, ["ui", "--host", "0.0.0.0", "--no-browser"])
    assert res_rem.exit_code == 2

    # Check Store persistence sanity
    st = ProjectStore(data_dir)
    assert st.list_projects() == []
