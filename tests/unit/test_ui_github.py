"""Unit and local-stub integration tests for GitHub intake, security redaction, hook blocking, and zipball fallback."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import threading
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from tests.unit.test_ui_intake_security import (
    _AsyncClientSyncBridge,
    _fetch_csrf,
    _wait_for_job,
)

from repolens.ui.intake import GitHubClient, IntakeError, parse_github_url
from repolens.ui.security import GitHubTokenStore, OAuthStateStore, SecretRedactor
from repolens.ui.server import create_ui_app


def test_parse_github_url_variants_and_rejections() -> None:
    t1 = parse_github_url("octocat/hello-world")
    assert (t1.owner, t1.repo, t1.ref, t1.subpath) == ("octocat", "hello-world", None, None)

    t2 = parse_github_url("https://github.com/octocat/hello-world.git")
    assert (t2.owner, t2.repo) == ("octocat", "hello-world")

    t3 = parse_github_url("https://github.com/octocat/hello-world/tree/main/pkg/core")
    assert (t3.owner, t3.repo, t3.ref, t3.subpath) == ("octocat", "hello-world", "main", "pkg/core")

    sha = "a" * 40
    t4 = parse_github_url(f"https://github.com/octocat/hello-world/commit/{sha}")
    assert (t4.ref, t4.subpath) == (sha, None)

    for bad in (
        "",
        "http://github.com/octocat/hello",
        "https://gitlab.com/octocat/hello",
        "https://user:ghp_secret@github.com/octocat/hello",
        "--upload-pack=evil/repo",
        "https://github.com/octocat/hello/tree/main/../../etc/passwd",
        "https://github.com/octocat/hello/tree/-evilflag",
    ):
        with pytest.raises(IntakeError):
            parse_github_url(bad)


def test_real_git_shallow_clone_blocks_post_checkout_hooks(tmp_path: Path) -> None:
    if shutil.which("git") is None:
        pytest.skip("git executable not present on PATH")

    work_src = tmp_path / "upstream_work"
    work_src.mkdir()
    (work_src / "service.py").write_text("def handle_req():\n    return 'ok'\n", encoding="utf-8")
    (work_src / "sub").mkdir()
    (work_src / "sub" / "mod.py").write_text("def helper():\n    return 2\n", encoding="utf-8")

    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    subprocess.run(["git", "-C", str(work_src), "init"], check=True, env=env, capture_output=True)
    subprocess.run(["git", "-C", str(work_src), "add", "."], check=True, env=env, capture_output=True)
    subprocess.run(["git", "-C", str(work_src), "commit", "-m", "init"], check=True, env=env, capture_output=True)
    commit_sha = subprocess.run(
        ["git", "-C", str(work_src), "rev-parse", "HEAD"],
        check=True,
        env=env,
        capture_output=True,
        text=True,
    ).stdout.strip()

    bare = tmp_path / "bare.git"
    subprocess.run(["git", "clone", "--bare", str(work_src), str(bare)], check=True, capture_output=True)

    # Even if attacker ships hook templates or local hooks, empty hooksPath blocks execution
    canary_hook_file = tmp_path / "HOOK_EXECUTED.txt"
    hooks_dir = work_src / ".git" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_cmd = (
        f"@echo off\r\necho PWNED > \"{canary_hook_file}\"\r\n"
        if os.name == "nt"
        else f"#!/bin/sh\necho PWNED > \"{canary_hook_file}\"\n"
    )
    hook_path = hooks_dir / "post-checkout"
    hook_path.write_text(hook_cmd, encoding="utf-8")
    if os.name != "nt":
        os.chmod(hook_path, 0o755)

    dest = tmp_path / "cloned_ws"
    client = GitHubClient()
    res = client.import_repository(
        owner="local",
        repo="testrepo",
        dest_workspace=dest,
        clone_url_override=bare.as_uri(),
        allow_file_scheme=True,
    )
    assert res["git_commit"] == commit_sha
    assert (dest / "service.py").is_file()
    assert not canary_hook_file.exists()

    # Subpath + exact SHA checkout also blocks hooks and scopes files cleanly
    dest_sub = tmp_path / "cloned_sub"
    res_sub = client.import_repository(
        owner="local",
        repo="testrepo",
        dest_workspace=dest_sub,
        ref=commit_sha,
        subpath="sub",
        clone_url_override=work_src.as_uri(),
        allow_file_scheme=True,
    )
    assert res_sub["git_commit"] == commit_sha
    assert (dest_sub / "mod.py").is_file()
    assert not (dest_sub / "service.py").exists()
    assert not canary_hook_file.exists()


def _build_stub_zipball() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("acme-demo-1234567/app.py", "def run_server():\n    return True\n")
        zf.writestr("acme-demo-1234567/README.md", "# Acme Demo\nVia zipball fallback.\n")
    return buf.getvalue()


class _FakeGitHubServer:
    """Thread-safe local HTTP stub simulating GitHub REST API and zipball delivery."""

    VALID_TOKEN = "github_pat_CANARY9876543210SECRET"

    def __init__(self) -> None:
        self.zip_bytes = _build_stub_zipball()
        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

            def _send_json(self, code: int, payload: Any, headers: dict[str, str] | None = None) -> None:
                raw = json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                for hk, hv in (headers or {}).items():
                    self.send_header(hk, hv)
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:
                auth = self.headers.get("Authorization", "")
                path = self.path.split("?", 1)[0]
                if path == "/user":
                    if auth != f"Bearer {outer.VALID_TOKEN}":
                        self._send_json(401, {"message": "Bad credentials"})
                        return
                    self._send_json(200, {"login": "octo_tester", "name": "Octo Tester"})
                    return
                if path == "/user/repos":
                    if auth != f"Bearer {outer.VALID_TOKEN}":
                        self._send_json(401, {"message": "Unauthorized"})
                        return
                    self._send_json(
                        200,
                        [
                            {
                                "full_name": "acme/secret-repo",
                                "owner": {"login": "acme"},
                                "name": "secret-repo",
                                "private": True,
                                "default_branch": "main",
                                "size": 42,
                                "updated_at": "2026-03-01T00:00:00Z",
                                "language": "Python",
                            }
                        ],
                    )
                    return
                if path == "/repos/acme/secret-repo":
                    if auth != f"Bearer {outer.VALID_TOKEN}":
                        self._send_json(404, {"message": "Not Found"})
                        return
                    self._send_json(
                        200,
                        {
                            "full_name": "acme/secret-repo",
                            "private": True,
                            "default_branch": "main",
                            "size": 42,
                        },
                    )
                    return
                if path == "/repos/acme/secret-repo/branches":
                    self._send_json(200, [{"name": "main"}, {"name": "dev"}])
                    return
                if path == "/repos/acme/secret-repo/tags":
                    self._send_json(200, [{"name": "v1.0.0"}])
                    return
                if path.startswith("/repos/acme/secret-repo/git/trees/"):
                    self._send_json(
                        200,
                        {
                            "truncated": False,
                            "tree": [{"path": "app.py", "type": "blob", "size": 32}],
                        },
                    )
                    return
                if path.startswith("/repos/acme/secret-repo/zipball/"):
                    if auth != f"Bearer {outer.VALID_TOKEN}":
                        self._send_json(404, {"message": "Not Found"})
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Length", str(len(outer.zip_bytes)))
                    self.end_headers()
                    self.wfile.write(outer.zip_bytes)
                    return
                if path == "/repos/acme/ratelimited":
                    self._send_json(
                        403,
                        {"message": "API rate limit exceeded"},
                        headers={"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1799999999"},
                    )
                    return
                if path == "/repos/acme/failing-clone":
                    # Causes clone error even with secret registered in auth
                    self._send_json(500, {"message": f"Server error for {outer.VALID_TOKEN}"})
                    return
                self._send_json(404, {"message": "Not Found"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> _FakeGitHubServer:
        self.thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.server.shutdown()
        self.server.server_close()


def test_github_api_zipball_fallback_and_zero_token_leakage(tmp_path: Path) -> None:
    canary = _FakeGitHubServer.VALID_TOKEN
    redactor = SecretRedactor()

    with _FakeGitHubServer() as stub:
        gh = GitHubClient(
            api_base=stub.base_url,
            web_base=stub.base_url,
            git_executable="",  # Force stdlib zipball fallback!
            redactor=redactor,
        )
        data_dir = tmp_path / "gh_data"
        app = create_ui_app(data_dir=data_dir, github_client=gh)
        client = _AsyncClientSyncBridge(app)
        csrf = _fetch_csrf(client)
        hdrs = {"X-RepoLens-CSRF": csrf}

        # 1. Invalid token fails cleanly with 401
        r_bad = client.post(
            "/api/v1/intake/github/token",
            headers=hdrs,
            json={"token": "github_pat_WRONG_000000000"},
        )
        assert r_bad.status_code == 401

        # 2. Rate-limit error reports reset timestamp
        r_rl = client.post(
            "/api/v1/intake/github/inspect",
            headers=hdrs,
            json={"url": "https://github.com/acme/ratelimited"},
        )
        assert r_rl.status_code == 429
        assert "1799999999" in str(r_rl.json())

        # 3. Valid token sign-in stored ONLY in server memory
        r_ok = client.post(
            "/api/v1/intake/github/token",
            headers=hdrs,
            json={"token": canary},
        )
        assert r_ok.status_code == 200
        assert r_ok.json()["signed_in"] is True
        assert canary not in r_ok.text

        # 4. List private repos, inspect branches, preview tree
        r_repos = client.get("/api/v1/intake/github/repos")
        assert r_repos.status_code == 200
        assert r_repos.json()["repos"][0]["full_name"] == "acme/secret-repo"

        r_ins = client.post(
            "/api/v1/intake/github/inspect",
            headers=hdrs,
            json={"url": "acme/secret-repo"},
        )
        assert r_ins.status_code == 200
        assert "dev" in r_ins.json()["branches"]

        r_tree = client.post(
            "/api/v1/intake/github/tree",
            headers=hdrs,
            json={"owner": "acme", "repo": "secret-repo", "ref": "main"},
        )
        assert r_tree.status_code == 200
        assert r_tree.json()["entries"][0]["path"] == "app.py"

        # 5. Zipball import + index + /ask end-to-end
        r_imp = client.post(
            "/api/v1/intake/github/import",
            headers=hdrs,
            json={"url": "acme/secret-repo", "ref": "main"},
        )
        assert r_imp.status_code == 200
        job = _wait_for_job(client, r_imp.json()["job"]["job_id"])
        assert job["stage"] == "ready", job
        pid = r_imp.json()["project"]["id"]

        r_ask = client.post(
            f"/api/v1/projects/{pid}/ask",
            headers=hdrs,
            json={"question": "where is run_server defined?"},
        )
        assert r_ask.status_code == 200
        assert r_ask.json()["results"][0]["name"] == "run_server"

        # 6. Sign out wipes token
        r_out = client.post("/api/v1/intake/github/signout", headers=hdrs)
        assert r_out.status_code == 200
        assert client.get("/api/v1/intake/github/status").json()["signed_in"] is False

        # 7. Even if upstream echoes token inside error body, Redactor strips it completely!
        with pytest.raises(IntakeError) as exc_err:
            gh.inspect_repo_refs("acme", "failing-clone", token=canary)
        assert canary not in exc_err.value.message

        # 8. Sweep EVERY file in data_dir + HTML + logs for canary token leakage
        assert canary not in client.get("/").text
        assert canary not in client.get(f"/api/v1/jobs/{job['job_id']}").text
        for fp in data_dir.rglob("*"):
            if fp.is_file():
                blob = fp.read_bytes()
                assert canary.encode("utf-8") not in blob, f"Canary token leaked into {fp}"


def test_token_store_idle_ttl_expiry() -> None:
    red = SecretRedactor()
    store = GitHubTokenStore(red, idle_ttl_seconds=1)
    sid = store.set_token(None, "ghp_TTL_TEST_99999999", user_login="ttl_user")
    assert store.get_token(sid)[0] == "ghp_TTL_TEST_99999999"
    time.sleep(1.15)
    assert store.get_token(sid) == (None, None)


def test_oauth_state_store_single_use_and_expiry() -> None:
    st_store = OAuthStateStore(ttl_seconds=60)
    tok = st_store.create(session_id="sess_1", scope="public_repo read:user")
    ok, sid, scope = st_store.consume(tok)
    assert ok is True
    assert sid == "sess_1"
    assert scope == "public_repo read:user"
    # Replay is rejected
    ok2, _, _ = st_store.consume(tok)
    assert ok2 is False
    # Unknown state is rejected
    ok3, _, _ = st_store.consume("forged-state")
    assert ok3 is False


def test_github_oauth_flow_and_card3_ui(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    oauth_token = "gho_OAUTH_EXCHANGE_TOKEN_987654"

    class _OAuthStubHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            if self.path == "/login/oauth/access_token":
                body = json.dumps({"access_token": oauth_token, "token_type": "bearer"}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()

        def do_GET(self) -> None:
            auth = self.headers.get("Authorization", "")
            if self.path == "/user" and auth == f"Bearer {oauth_token}":
                body = json.dumps({"login": "oauth_alice", "name": "Alice"}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/user/repos") and auth == f"Bearer {oauth_token}":
                body = json.dumps(
                    [
                        {
                            "full_name": "oauth_alice/pub-app",
                            "owner": {"login": "oauth_alice"},
                            "name": "pub-app",
                            "description": "Public sample",
                            "private": False,
                            "default_branch": "main",
                            "size": 100,
                            "updated_at": "2026-01-10T00:00:00Z",
                            "language": "Python",
                        },
                        {
                            "full_name": "oauth_alice/priv-core",
                            "owner": {"login": "oauth_alice"},
                            "name": "priv-core",
                            "description": "Private service",
                            "private": True,
                            "default_branch": "main",
                            "size": 250,
                            "updated_at": "2026-01-11T00:00:00Z",
                            "language": "TypeScript",
                        },
                    ]
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            self.send_response(404)
            self.end_headers()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _OAuthStubHandler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        app = create_ui_app(data_dir=tmp_path / "ui_data", offline=False)
        for _route in app.routes:
            pass
        # Access GitHubClient on app state via status/import stubbing
        monkeypatch.delenv("REPOLENS_GITHUB_CLIENT_ID", raising=False)
        monkeypatch.delenv("REPOLENS_GITHUB_CLIENT_SECRET", raising=False)
        client = _AsyncClientSyncBridge(app)

        # Card 3 is present in Studio HTML
        home_html = client.get("/app").text
        assert 'id="card-github"' in home_html
        assert "GitHub" in home_html
        assert 'id="btn-gh-connect"' in home_html

        # Without env vars, status reports oauth_configured=False and /oauth/start redirects with gh_error
        st0 = client.get("/api/v1/intake/github/status").json()
        assert st0["oauth_configured"] is False
        r_unconf = client.get("/api/v1/intake/github/oauth/start")
        assert r_unconf.status_code == 302
        assert "gh_error=oauth_not_configured" in r_unconf.headers["location"]

        # Configure OAuth env vars & point GitHubClient to stub server
        monkeypatch.setenv("REPOLENS_GITHUB_CLIENT_ID", "test_client_id")
        monkeypatch.setenv("REPOLENS_GITHUB_CLIENT_SECRET", "test_client_secret")
        st1 = client.get("/api/v1/intake/github/status").json()
        assert st1["oauth_configured"] is True

        # Swap github_client endpoints to local stub
        # (UIState is captured in app closure; find it via app.state or rebuild with monkeypatched GitHubClient)
        from repolens.ui import server as srv_mod

        orig_gh = srv_mod.GitHubClient
        monkeypatch.setattr(
            srv_mod,
            "GitHubClient",
            lambda *a, **kw: orig_gh(api_base=base, web_base=base, redactor=kw.get("redactor")),
        )
        app2 = create_ui_app(data_dir=tmp_path / "ui_data2", offline=False)
        c2 = _AsyncClientSyncBridge(app2)

        # 1. Start OAuth -> redirects to stub authorize URL with state and least-privilege scope
        r_start = c2.get("/api/v1/intake/github/oauth/start", params={"include_private": 0})
        assert r_start.status_code == 302
        loc = r_start.headers["location"]
        assert loc.startswith(f"{base}/login/oauth/authorize?")
        assert "scope=public_repo+read%3Auser" in loc
        state_val = [p.split("=", 1)[1] for p in loc.split("?", 1)[1].split("&") if p.startswith("state=")][0]

        # 2. User cancellation redirects cleanly
        r_cancel = c2.get("/api/v1/intake/github/oauth/callback", params={"error": "access_denied"})
        assert r_cancel.status_code == 302
        assert "gh_error=access_denied" in r_cancel.headers["location"]

        # 3. Forged state rejected
        r_bad = c2.get("/api/v1/intake/github/oauth/callback", params={"code": "abc", "state": "forged"})
        assert r_bad.status_code == 302
        assert "gh_error=invalid_state" in r_bad.headers["location"]

        # 4. Valid callback exchanges code, sets session cookie, and lists repos with visibility filter
        r_cb = c2.get("/api/v1/intake/github/oauth/callback", params={"code": "good_code", "state": state_val})
        assert r_cb.status_code == 302
        assert "gh_connected=1" in r_cb.headers["location"]
        assert "repolens_gh_session=" in r_cb.headers.get("set-cookie", "")

        st2 = c2.get("/api/v1/intake/github/status").json()
        assert st2["signed_in"] is True
        assert st2["user_login"] == "oauth_alice"

        all_repos = c2.get("/api/v1/intake/github/repos").json()
        assert len(all_repos["repos"]) == 2
        assert all_repos["repos"][0]["description"] == "Public sample"
        pub_repos = c2.get("/api/v1/intake/github/repos", params={"visibility": "public"}).json()
        assert [r["full_name"] for r in pub_repos["repos"]] == ["oauth_alice/pub-app"]
        priv_repos = c2.get("/api/v1/intake/github/repos", params={"visibility": "private"}).json()
        assert [r["full_name"] for r in priv_repos["repos"]] == ["oauth_alice/priv-core"]
    finally:
        srv.shutdown()
