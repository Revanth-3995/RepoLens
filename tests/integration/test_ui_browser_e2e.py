"""Playwright Chromium end-to-end browser tests for Phase 6 UI flows (with screenshots)."""

from __future__ import annotations

import io
import socket
import threading
import time
import zipfile
from pathlib import Path

import pytest
import uvicorn
from tests.unit.test_ui_github import _FakeGitHubServer

from repolens.ui.intake import GitHubClient
from repolens.ui.server import create_ui_app


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _LiveUvicornThread:
    def __init__(self, app: object) -> None:
        self.port = _free_port()
        cfg = uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="warning")
        self.server = uvicorn.Server(cfg)
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def __enter__(self) -> str:
        self.thread.start()
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if self.server.started:
                return f"http://127.0.0.1:{self.port}"
            time.sleep(0.05)
        raise RuntimeError("Uvicorn server did not start within 10s")

    def __exit__(self, *args: object) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=5.0)


@pytest.mark.slow
def test_phase6_playwright_browser_e2e_and_screenshots(tmp_path: Path) -> None:
    pw_mod = pytest.importorskip("playwright.sync_api")

    docs_img = Path("docs/img")
    docs_img.mkdir(parents=True, exist_ok=True)

    # Create a clean local fixture repo (never a corpus repo)
    local_repo = tmp_path / "student_app"
    local_repo.mkdir()
    (local_repo / "README.md").write_text("# Student Auth App\nDemo project for UI E2E.\n", encoding="utf-8")
    (local_repo / "auth.py").write_text(
        "def verify_user(name: str) -> bool:\n"
        "    \"\"\"Verify non-empty username.\"\"\"\n"
        "    return len(name.strip()) > 2\n\n"
        "def login(name: str) -> str:\n"
        "    if verify_user(name):\n"
        "        return 'ok'\n"
        "    return 'denied'\n",
        encoding="utf-8",
    )

    # Create a 200-file folder & zip for upload testing
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("zipproj/app.py", "def zip_entry():\n    return 123\n")
    zip_path = tmp_path / "sample.zip"
    zip_path.write_bytes(zip_buf.getvalue())

    with _FakeGitHubServer() as gh_stub:
        gh_client = GitHubClient(
            api_base=gh_stub.base_url,
            web_base=gh_stub.base_url,
            git_executable="",
        )
        app = create_ui_app(data_dir=tmp_path / "ui_data", github_client=gh_client)

        with _LiveUvicornThread(app) as base_url, pw_mod.sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 840})

            # 1. Public marketing site + Studio Landing page + screenshot
            page.goto(base_url, wait_until="networkidle")
            assert "Understand the whole system" in page.inner_text("h1")
            page.goto(f"{base_url}/app", wait_until="networkidle")
            assert "Understand any codebase. Offline. No AI model." in page.content()
            page.screenshot(path=str(docs_img / "phase6_landing.png"))

            # 2. Local folder -> Progress -> Ask -> Result -> Evidence
            page.fill("#input-local-path", str(local_repo))
            page.click("#btn-local-open")
            page.wait_for_selector("#btn-start-asking:not(.hidden)", timeout=20_000)
            page.click("#btn-start-asking")
            page.wait_for_selector("#view-workspace:not(.hidden)", timeout=10_000)

            # Keyboard-only Ask submission
            page.focus("#ask-input")
            page.keyboard.type("who calls verify_user?")
            page.keyboard.press("Enter")
            page.wait_for_selector("#ask-answer-area:not(.hidden)", timeout=10_000)
            assert "login" in page.inner_text("#ask-answer-area")
            page.screenshot(path=str(docs_img / "phase6_workspace_ask.png"))

            # 3. Switch back to Landing -> Upload .zip -> Progress -> Workspace
            page.click("#btn-switch-project")
            page.wait_for_selector("#view-landing:not(.hidden)", timeout=5_000)
            page.set_input_files("#input-zip-upload", str(zip_path))
            page.click("#btn-start-upload")
            page.wait_for_selector("#btn-start-asking:not(.hidden)", timeout=20_000)
            page.click("#btn-start-asking")
            page.wait_for_selector("#view-workspace:not(.hidden)", timeout=10_000)

            # 4. Upload 200 files via batched upload endpoint from browser context (fetch + FormData)
            up_result = page.evaluate(
                """async () => {
                    const csrf = document.querySelector('meta[name="repolens-csrf"]').getAttribute('content');
                    const b = await fetch('/api/v1/intake/upload/begin', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json', 'X-RepoLens-CSRF': csrf},
                        body: JSON.stringify({project_name: 'upload-200'})
                    }).then(r => r.json());
                    const fd = new FormData();
                    fd.append('upload_id', b.upload_id);
                    for (let i = 0; i < 200; i++) {
                        fd.append('rel_paths', `pkg/m_${i}.py`);
                        fd.append('files', new Blob([`def f_${i}(): return ${i}\\n`], {type: 'text/plain'}), `m_${i}.py`);
                    }
                    await fetch('/api/v1/intake/upload/batch', {method: 'POST', headers: {'X-RepoLens-CSRF': csrf}, body: fd});
                    const fin = await fetch('/api/v1/intake/upload/finish', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json', 'X-RepoLens-CSRF': csrf},
                        body: JSON.stringify({upload_id: b.upload_id})
                    }).then(r => r.json());
                    return fin.job.job_id;
                }"""
            )
            assert up_result

            # 5. GitHub stub flow in UI
            page.click("#btn-switch-project")
            page.wait_for_selector("#view-landing:not(.hidden)", timeout=5_000)
            page.click("#gh-token-summary")
            page.fill("#input-gh-token", _FakeGitHubServer.VALID_TOKEN)
            page.click("#btn-gh-signin")
            page.wait_for_selector("#gh-signed-in-box:not(.hidden)", timeout=10_000)
            assert "octo_tester" in page.inner_text("#gh-user-login")
            page.fill("#input-gh-url", "acme/secret-repo")
            page.click("#btn-gh-inspect")
            page.wait_for_selector("#gh-ref-panel:not(.hidden)", timeout=10_000)
            page.click("#btn-gh-import")
            page.wait_for_selector("#btn-start-asking:not(.hidden)", timeout=20_000)
            page.screenshot(path=str(docs_img / "phase6_progress_complete.png"))

            # 6. Phase 7 Learning Workspace tabs & screenshots
            page.click("#btn-start-asking")
            page.wait_for_selector("#view-workspace:not(.hidden)", timeout=10_000)
            page.click("button.tab-btn[data-tab='learn']")
            page.wait_for_selector("#learn-guided-path .learn-card", timeout=10_000)
            page.screenshot(path=str(docs_img / "phase7_learn_overview.png"))

            page.click("button.tab-btn[data-tab='arch']")
            page.wait_for_selector("#arch-diagram-svg svg", timeout=10_000)
            page.screenshot(path=str(docs_img / "phase7_architecture.png"))

            page.click("button.tab-btn[data-tab='improve']")
            page.wait_for_selector("#improve-checklist .learn-card", timeout=10_000)

            page.click("button.tab-btn[data-tab='practice']")
            page.click("#btn-quiz-start")
            page.wait_for_selector("#quiz-container .learn-card", timeout=10_000)
            page.screenshot(path=str(docs_img / "phase7_practice.png"))

            page.click("button.tab-btn[data-tab='interview']")
            page.wait_for_selector("#iv-walkthrough .learn-card", timeout=10_000)

            page.click("button.tab-btn[data-tab='design']")
            page.wait_for_selector("#design-output .learn-card", timeout=10_000)

            # Keyboard shortcut 'p' toggles Predict-first on Read tab
            page.click("button.tab-btn[data-tab='read']")
            assert not page.is_checked("#chk-predict-first")
            page.keyboard.press("p")
            assert page.is_checked("#chk-predict-first")

            browser.close()
