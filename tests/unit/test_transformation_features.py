"""Unit, CLI & API tests for RepoLens transformation features (Mermaid, Artifacts, Impact, Wiki, UI)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from test_ui import _SyncASGITestClient
from typer.testing import CliRunner

from repolens.ask.ollama_client import check_ollama_health, synthesize_evidence_answer
from repolens.cli import app
from repolens.comprehend.wiki import generate_repo_wiki
from repolens.config import IndexConfig
from repolens.learn.artifacts import analyze_artifacts, classify_artifact
from repolens.learn.impact import (
    analyze_git_impact,
    analyze_target_blast_radius,
    check_workspace_staleness,
    compute_fragile_files,
)
from repolens.learn.mermaid import (
    quote_flowchart_labels,
    sanitize_mermaid_id,
    sanitize_mermaid_label,
    validate_mermaid_basic,
)
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore
from repolens.ui.server import create_ui_app


def _build_rich_repo(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "sample_service"
    (repo / "src").mkdir(parents=True)
    (repo / ".github" / "workflows").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)

    (repo / "pyproject.toml").write_text(
        '[project]\nname = "sample"\n[project.scripts]\nsample-cli = "src.cli:main"\n',
        encoding="utf-8",
    )
    (repo / "Makefile").write_text(
        "test:\n\tpython -m pytest\nbuild:\n\tpython src/app.py\n",
        encoding="utf-8",
    )
    (repo / "Dockerfile").write_text(
        "FROM python:3.12-slim AS runner\nCOPY src/app.py /app/app.py\n",
        encoding="utf-8",
    )
    (repo / ".github" / "workflows" / "ci.yml").write_text(
        "name: CI\non: [push]\njobs:\n  unit-tests:\n    runs-on: ubuntu-latest\n",
        encoding="utf-8",
    )
    (repo / "src" / "core.py").write_text(
        '"""Core helper."""\n\ndef validate_token(tok: str) -> bool:\n    return len(tok) > 3\n',
        encoding="utf-8",
    )
    (repo / "src" / "service.py").write_text(
        "from src.core import validate_token\n\n"
        "def handle_request(tok: str) -> str:\n"
        "    if validate_token(tok):\n"
        "        return 'ok'\n"
        "    return 'deny'\n",
        encoding="utf-8",
    )
    (repo / "src" / "app.py").write_text(
        "from src.service import handle_request\n\n"
        "def main() -> str:\n"
        "    return handle_request('abcd')\n",
        encoding="utf-8",
    )
    (repo / "tests" / "test_core.py").write_text(
        "from src.core import validate_token\n\ndef test_validate() -> None:\n    assert validate_token('abcd')\n",
        encoding="utf-8",
    )

    out = tmp_path / "out"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out, providers=("native",)))
    return repo, res.db_path


def test_mermaid_sanitizer_and_validation() -> None:
    raw = "flowchart TD\n  A[process(data)] --> B[config[key]]\n"
    fixed, changes = quote_flowchart_labels(raw)
    assert len(changes) == 2
    assert 'A["process(data)"]' in fixed
    assert 'B["config[key]"]' in fixed
    assert sanitize_mermaid_id("123-foo.bar") == "n_123_foo_bar"
    assert "#59;" in sanitize_mermaid_label('a; "b"')
    assert validate_mermaid_basic(fixed) == []
    assert validate_mermaid_basic("") == ["Empty Mermaid diagram"]


def test_artifact_analyzer_units_and_links(tmp_path: Path) -> None:
    repo, db_path = _build_rich_repo(tmp_path)
    assert classify_artifact(".github/workflows/ci.yml") == "ci"
    assert classify_artifact("Dockerfile") == "container"
    assert classify_artifact("pyproject.toml") == "manifest"
    assert classify_artifact("Makefile") == "build"

    with SQLiteStore(db_path) as st:
        g = st.load_graph()
    res = analyze_artifacts(g, root_dir=repo)
    assert res["total_artifacts"] >= 4
    by_path = {a["path"]: a for a in res["artifacts"]}
    assert "Dockerfile" in by_path
    assert any(u["kind"] == "docker_stage" for u in by_path["Dockerfile"]["units"])
    assert "src/app.py" in by_path["Dockerfile"]["linked_files"]
    assert any(u["kind"] == "make_target" and u["name"] == "test" for u in by_path["Makefile"]["units"])
    assert any(u["kind"] == "ci_job" and u["name"] == "unit-tests" for u in by_path[".github/workflows/ci.yml"]["units"])


def test_fragile_files_blast_radius_staleness_and_git_impact(tmp_path: Path) -> None:
    repo, db_path = _build_rich_repo(tmp_path)
    with SQLiteStore(db_path) as st:
        g = st.load_graph()

    fragile = compute_fragile_files(g, top_k=10)
    assert fragile["fragile_files"]
    files_ranked = [f["file"] for f in fragile["fragile_files"]]
    assert "src/core.py" in files_ranked
    core_entry = next(f for f in fragile["fragile_files"] if f["file"] == "src/core.py")
    assert core_entry["direct_dependants_count"] >= 1
    assert core_entry["transitive_dependants_count"] >= 2

    br_file = analyze_target_blast_radius(g, target="src/core.py")
    assert br_file["total_impacted_files"] >= 2
    br_sym = analyze_target_blast_radius(g, target="validate_token")
    assert br_sym["total_impacted_symbols"] >= 1

    st_fresh = check_workspace_staleness(g, root_dir=repo)
    assert st_fresh["stale"] is False

    # Modify file on disk -> staleness detects it
    (repo / "src" / "core.py").write_text(
        '"""Core helper."""\n\ndef validate_token(tok: str) -> bool:\n    return len(tok) > 5\n',
        encoding="utf-8",
    )
    st_dirty = check_workspace_staleness(g, root_dir=repo)
    assert st_dirty["stale"] is True
    assert "src/core.py" in st_dirty["modified_files"]

    # If git is installed, verify real git diff impact mapping
    if shutil.which("git"):
        subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Tester"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
        (repo / "src" / "core.py").write_text(
            '"""Core helper."""\n\ndef validate_token(tok: str) -> bool:\n    return len(tok) > 8\n',
            encoding="utf-8",
        )
        gi = analyze_git_impact(g, root_dir=repo)
        assert gi["available"] is True
        assert any(cf["file"] == "src/core.py" for cf in gi["changed_files"])
        assert any(cs["qualified_name"].endswith("validate_token") for cs in gi["changed_symbols"])


def test_wiki_html_viewer_techdocs_and_cli(tmp_path: Path) -> None:
    repo, db_path = _build_rich_repo(tmp_path)
    with SQLiteStore(db_path) as st:
        g = st.load_graph()

    wiki_out = tmp_path / "wiki_out"
    td_out = tmp_path / "techdocs_out"
    res = generate_repo_wiki(g, out_dir=wiki_out, root_dir=repo, include_html=True, techdocs_dir=td_out)
    assert "overview.md" in res.pages
    assert res.html_path is not None and res.html_path.is_file()
    html_txt = res.html_path.read_text(encoding="utf-8")
    assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", html_txt)
    assert "Developer Guide: High-Risk Files (Change Impact)" in (wiki_out / "overview.md").read_text(encoding="utf-8")
    assert (td_out / "mkdocs.yml").is_file()
    assert (td_out / "docs" / "index.md").is_file()

    runner = CliRunner()
    r_imp = runner.invoke(app, ["impact", str(db_path), "--target", "src/core.py"])
    assert r_imp.exit_code == 0, r_imp.output
    imp_data = json.loads(r_imp.stdout)
    assert imp_data["target_blast_radius"]["total_impacted_files"] >= 2

    cli_wiki = tmp_path / "cli_wiki"
    r_wiki = runner.invoke(app, ["wiki", str(db_path), "--out", str(cli_wiki)])
    assert r_wiki.exit_code == 0, r_wiki.output
    assert (cli_wiki / "index.html").is_file()


def test_ui_new_endpoints_and_static_csp_invariants(tmp_path: Path) -> None:
    repo, db_path = _build_rich_repo(tmp_path)
    app_ui = create_ui_app(db_path=db_path, source_path=repo, data_dir=tmp_path / "ui_data")
    client = _SyncASGITestClient(app_ui)

    studio_html = client.get("/app").text
    assert 'data-tab="improve"' in studio_html
    assert 'data-tab="impact"' in studio_html
    assert 'data-tab="cards"' in studio_html
    assert 'id="improve-checklist"' in studio_html
    assert not re.search(r"https?://", studio_html)

    for asset in ("style.css", "graph.js", "app.js", "learn.js", "studio.js"):
        ra = client.get(f"/static/{asset}")
        assert ra.status_code == 200
        assert "innerHTML" not in ra.text
        assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", ra.text)

    h = client.get("/api/v1/health").json()
    assert h["llm"] is False
    assert h["operating_mode"] == "deterministic"
    pid = h["active_project_id"]

    assert client.get(f"/api/v1/projects/{pid}/learn/artifacts").status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/impact").status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/staleness").json()["stale"] is False
    assert client.get(f"/api/v1/projects/{pid}/wiki/tree").json()["modules_count"] >= 1
    wp = client.get(f"/api/v1/projects/{pid}/wiki/page", params={"page": "overview.md"}).json()
    assert wp["page"] == "overview.md" and wp["toc"]
    w_dl = client.get(f"/api/v1/projects/{pid}/wiki/download", params={"format": "html"})
    assert w_dl.status_code == 200 and "RepoLens Documentation" in w_dl.text
    ms = client.get("/api/v1/models/status").json()
    assert ms["llm"] is False
    assert ms["operating_mode"] == "deterministic"
    assert any(s["id"] == "B2" and s["available"] for s in ms["retrieval_systems"])
    assert any(s["id"] == "hybrid" and s["available"] for s in ms["retrieval_systems"])

    # Ollama health gracefully handles unreachable local port
    oh = check_ollama_health(base_url="http://127.0.0.1:19999", timeout_s=0.2)
    assert oh["available"] is False


def test_four_repo_second_stage_engines_and_endpoints(tmp_path: Path) -> None:
    """Verify CodeWiki Diff/Tree, Doc Studio, LocalRAG-Pro Hybrid/Chats, & LocalLLM modes."""
    from fastapi.testclient import TestClient

    from repolens.ask.hybrid_rag import (
        evaluate_retrieval_systems,
        hybrid_search,
        resolve_followup_question,
    )
    from repolens.comprehend.docs_studio import generate_studio_document
    from repolens.comprehend.wiki import build_in_app_wiki_catalog, get_in_app_wiki_page
    from repolens.learn.diff_stale import analyze_workspace_diff_and_stale_docs
    from repolens.retrieve.bm25 import RetrievalIndex
    from repolens.retrieve.systems import FunctionGraphAdj

    repo, db_path = _build_rich_repo(tmp_path)
    with SQLiteStore(db_path) as st:
        g = st.load_graph()

    # 1. CodeWiki hierarchical tree + topo order + in-app page + diff/stale detector
    cat = build_in_app_wiki_catalog(g, root_dir=repo)
    assert cat["modules_count"] >= 2
    assert len(cat["topo_order"]) == cat["modules_count"]
    ov_pg = get_in_app_wiki_page(g, page="overview.md", root_dir=repo)
    assert ov_pg["toc"] and ov_pg["source_refs"]

    (repo / "src" / "core.py").write_text(
        '"""Core helper."""\n\ndef validate_token(tok: str, min_len: int = 4) -> bool:\n    return len(tok) > min_len\n',
        encoding="utf-8",
    )
    diff_res = analyze_workspace_diff_and_stale_docs(g, root_dir=repo)
    assert diff_res["stale"] is True
    assert "src/core.py" in diff_res["modified_files"]
    assert any(ch["change_class"] == "interface" for ch in diff_res["component_changes"])
    assert any(sp["page"] == "overview.md" for sp in diff_res["stale_pages"])

    # 2. Documentation Generator: 5 templates + copyable comment block
    readme_doc = generate_studio_document(g, doc_type="readme", root_dir=repo)
    assert "Developer Guide: High-Risk Files (Change Impact)" in readme_doc["markdown"]
    file_doc = generate_studio_document(g, doc_type="file_block", target="src/core.py", root_dir=repo)
    assert "## 1. SUMMARY" in file_doc["markdown"] and "## 3. ARCHITECTURAL IMPACT" in file_doc["markdown"]
    assert "=== Documentation Start ===" in file_doc["extra"]["copyable_comment_header"]

    # 3. LocalRAG-Pro: metadata filters + RRF hybrid search + retrieval evaluator + follow-up resolver
    idx = RetrievalIndex.build(g)
    adj = FunctionGraphAdj.build(g, idx)
    hr = hybrid_search(g, idx, adj, query="validate_token", system="hybrid", filters={"languages": ["python"], "exclude_tests": True})
    assert hr["hits"] and hr["hits"][0]["file"] == "src/core.py"
    assert "match_explain" in hr["hits"][0]
    ev = evaluate_retrieval_systems(g, idx, adj, top_k=5)
    assert len(ev["systems"]) == 6

    rewritten, note = resolve_followup_question("what tests cover it?", [{"resolved_target": "validate_token"}])
    assert "validate_token" in rewritten and note

    # 4. End-to-end API endpoints for Saved Chats, Mode Switch & Hybrid Search (TestClient + CSRF)
    app_ui = create_ui_app(db_path=db_path, source_path=repo, data_dir=tmp_path / "ui_data2", offline=False)
    tc = TestClient(app_ui, base_url="http://127.0.0.1:8765")
    html_home = tc.get("/").text
    m_csrf = re.search(r'name="repolens-csrf"\s+content="([^"]+)"', html_home)
    assert m_csrf
    hdr = {"X-RepoLens-CSRF": m_csrf.group(1)}

    h_json = tc.get("/api/v1/health").json()
    pid = h_json["active_project_id"]

    # Mode switching between deterministic -> retrieval -> local_llm
    r_cfg = tc.post(
        "/api/v1/models/config",
        headers=hdr,
        json={"operating_mode": "retrieval", "temperature": 0.15, "num_ctx": 8192},
    )
    assert r_cfg.status_code == 200 and r_cfg.json()["operating_mode"] == "retrieval"

    # Saved chat roundtrip
    r_save = tc.post(
        f"/api/v1/projects/{pid}/chats",
        headers=hdr,
        json={"chat_id": "c1", "title": "Token Flow", "messages": [{"question": "Where is validate_token?"}]},
    )
    assert r_save.status_code == 200
    assert len(tc.get(f"/api/v1/projects/{pid}/chats").json()["chats"]) == 1
    assert tc.get(f"/api/v1/projects/{pid}/chats/c1").json()["title"] == "Token Flow"
    assert tc.delete(f"/api/v1/projects/{pid}/chats/c1", headers=hdr).json()["deleted"] is True

    # Docs Studio API + Hybrid RAG API + Retrieval Eval API
    r_docs = tc.post(f"/api/v1/projects/{pid}/docs/generate", headers=hdr, json={"doc_type": "file_block", "target": "src/core.py"})
    assert r_docs.status_code == 200 and "ARCHITECTURAL IMPACT" in r_docs.json()["markdown"]
    r_hs = tc.post(f"/api/v1/projects/{pid}/search/hybrid", headers=hdr, json={"query": "handle_request", "system": "hybrid"})
    assert r_hs.status_code == 200 and r_hs.json()["hits"]
    r_eval = tc.post(f"/api/v1/projects/{pid}/retrieval/evaluate", headers=hdr, json={"top_k": 5})
    assert r_eval.status_code == 200 and r_eval.json()["systems"]


def test_ollama_synthesize_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeResp:
        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, *_a: object) -> None:
            pass

        def read(self) -> bytes:
            return json.dumps({"response": "validate_token checks length in src/core.py:3."}).encode("utf-8")

    monkeypatch.setattr("repolens.ask.ollama_client._open_local_request", lambda _req, timeout=30.0: _FakeResp())
    out = synthesize_evidence_answer(
        question="What does validate_token do?",
        answer_payload={"answer_summary": "Checks token length.", "results": []},
        model="llama3.2",
    )
    assert "validate_token" in out["text"]
    assert out["label"] == "LOCAL_LLM_DRAFT"


def test_public_website_studio_docs_and_github_routes(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from repolens.ui.server import create_ui_app

    app_online = create_ui_app(data_dir=tmp_path / "ui_web_on", offline=False)
    tc = TestClient(app_online, base_url="http://127.0.0.1:8765")

    r_root = tc.get("/")
    assert r_root.status_code == 200
    assert "Your codebase has a story." in r_root.text
    assert 'id="hero-system-svg"' in r_root.text
    assert 'id="showcase"' in r_root.text
    assert 'id="use-cases"' in r_root.text
    assert 'id="privacy"' in r_root.text
    assert 'id="faq"' in r_root.text
    assert "github" not in r_root.text.lower()
    assert "repolens-csrf" in r_root.text
    assert not re.search(r"https?://", r_root.text)

    r_app = tc.get("/app")
    assert r_app.status_code == 200
    assert 'id="view-workspace"' in r_app.text
    assert not re.search(r"https?://", r_app.text)

    r_docs = tc.get("/docs")
    assert r_docs.status_code == 200
    assert "Technical Reference" in r_docs.text
    assert not re.search(r"https?://", r_docs.text)

    for asset in ("tokens.css", "theme.js", "website.css", "website.js"):
        ra = tc.get(f"/static/{asset}")
        assert ra.status_code == 200
        assert "innerHTML" not in ra.text
        assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", ra.text)

    r_studio = tc.get("/studio?tab=wiki", follow_redirects=False)
    assert r_studio.status_code == 307
    assert r_studio.headers["location"] == "/app?tab=wiki"

    r_404_html = tc.get("/nonexistent-page")
    assert r_404_html.status_code == 404
    assert "RepoLens" in r_404_html.text and ("href='/app'" in r_404_html.text or 'href="/app"' in r_404_html.text)

    r_gh = tc.get("/github", follow_redirects=False)
    assert r_gh.status_code == 302
    assert "Revanth-3995/RepoLens" in r_gh.headers["location"]

    app_off = create_ui_app(data_dir=tmp_path / "ui_web_off", offline=True)
    tc_off = TestClient(app_off, base_url="http://127.0.0.1:8765")
    r_gh_off = tc_off.get("/github", follow_redirects=False)
    assert r_gh_off.status_code == 200
    assert "Offline Mode Active" in r_gh_off.text


def test_product_terminology_and_zero_external_branding(tmp_path: Path) -> None:
    """Verify RepoLens-native vocabulary across /, /app, /docs, API payloads, and static assets."""
    from fastapi.testclient import TestClient

    from repolens.ui.server import create_ui_app

    app_ui = create_ui_app(data_dir=tmp_path / "ui_terms", offline=False)
    tc = TestClient(app_ui, base_url="http://127.0.0.1:8765")

    banned = ("codewiki", "localrag", "localrag-pro", "localllm", "local-ai-generate-docs")
    for route in ("/", "/app", "/docs"):
        body = tc.get(route).text.lower()
        for term in banned:
            assert term not in body, f"{term!r} leaked into HTML route {route}"

    for asset in ("website.js", "app.js", "studio.js", "learn.js", "graph.js", "theme.js", "website.css", "style.css"):
        body = tc.get(f"/static/{asset}").text.lower()
        for term in banned:
            assert term not in body, f"{term!r} leaked into static asset {asset}"

    app_html = tc.get("/app").text
    assert "Documentation Explorer" in app_html
    assert "Documentation Generator" in app_html
    assert "Intelligent Code Search" in app_html
    assert "Change Impact Analysis" in app_html
    assert "Local AI Engine" in app_html

    ms = tc.get("/api/v1/models/status").json()
    mode_names = [m["name"] for m in ms["modes"]]
    assert "Deterministic Static" in mode_names
    assert "Hybrid Code Retrieval" in mode_names
    assert any("Local AI Engine" in n for n in mode_names)

