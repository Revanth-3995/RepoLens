"""Unit, security & API tests for Phase 7 Improve, Prepare, Audit, and UI Learning endpoints."""

from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest
from test_ui import _SyncASGITestClient

from repolens.config import IndexConfig
from repolens.learn.audit import (
    build_learn_report,
    export_audit_pack_html,
    sample_explanations,
    sample_findings,
    score_audit_judgments,
)
from repolens.learn.design import build_scale_it_drills, detect_building_blocks, map_design_prompts
from repolens.learn.explain_back import evaluate_explain_back
from repolens.learn.explain_function import build_function_lesson
from repolens.learn.interview import build_mock_session, build_walkthrough, select_project_questions
from repolens.learn.quiz import build_quiz_session, generate_quiz_pool, verify_quiz_generators
from repolens.learn.rules import (
    analyze_findings,
    format_findings_markdown,
    format_findings_sarif,
    redact_secrets,
)
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore
from repolens.ui.server import create_ui_app


def _build_fixture_project(tmp_path: Path) -> tuple[Path, Path]:
    proj = tmp_path / "vibe_app"
    proj.mkdir()
    (proj / "app.py").write_text(
        '''import unused_mod

API_TOKEN = "ghp_supersecret1234567890abcdef"

def bad_handler(x, unused_arg):
    try:
        y = x + 1
    except Exception:
        pass
    if x > 10:
        return 1
        unreachable = 2
    try:
        z = x + 2
    except Exception:  # repolens: ignore ERR-002
        pass
    return y

def helper(n):
    return n * 2

def caller_one():
    return helper(5)

def test_helper_no_assert():
    helper(3)
''',
        encoding="utf-8",
    )
    out = tmp_path / "out"
    res = index_codebase(IndexConfig(target_path=proj, out_dir=out))
    return proj, res.db_path


def test_improve_rules_redaction_suppression_sarif(tmp_path: Path) -> None:
    proj, db_path = _build_fixture_project(tmp_path)
    with SQLiteStore(db_path) as st:
        g = st.load_graph()

    rep = analyze_findings(g, root_dir=proj)
    assert rep["total_findings"] >= 3
    rule_ids = {f["rule_id"] for f in rep["findings"]}
    assert "SEC-001" in rule_ids
    assert "ERR-002" in rule_ids

    # Secret must NEVER leak in raw form
    raw_dump = json.dumps(rep)
    assert "ghp_supersecret1234567890abcdef" not in raw_dump
    assert "[REDACTED]" in redact_secrets('token = "ghp_supersecret1234567890abcdef"')

    # Suppression works (line 16 has `# repolens: ignore ERR-002`)
    err_lines = [f["start_line"] for f in rep["findings"] if f["rule_id"] == "ERR-002"]
    assert 16 not in err_lines

    sarif = json.loads(format_findings_sarif(rep))
    assert sarif["version"] == "2.1.0"
    assert len(sarif["runs"][0]["results"]) == rep["total_findings"]
    assert "Fix-First Findings" in format_findings_markdown(rep)


def test_quiz_interview_explain_back_design_and_audit(tmp_path: Path) -> None:
    proj, db_path = _build_fixture_project(tmp_path)
    with SQLiteStore(db_path) as st:
        g = st.load_graph()

    pool = generate_quiz_pool(g, seed=42, root_dir=proj)
    assert len(pool) >= 4
    chk = verify_quiz_generators(pool)
    assert chk["ok"], chk["errors"]
    sess = build_quiz_session(g, n=4, seed=42, root_dir=proj)
    assert sess["count"] <= 4

    wt = build_walkthrough(g, minutes=5, root_dir=proj)
    assert wt["minutes"] == 5 and len(wt["sections"]) == 4

    # Premise check: no database detected -> no `has_database` questions
    qs = select_project_questions(g, role="backend", level="entry", count=20, root_dir=proj)
    assert "has_database" not in qs["premises_detected"]
    assert all(q["grounded_premise"] != "has_database" for q in qs["questions"])
    mock = build_mock_session(g, count=3, seed=7, root_dir=proj)
    assert mock["count"] <= 3

    fn_lesson = build_function_lesson(g, target="helper", root_dir=proj)
    eb = evaluate_explain_back(fn_lesson, "helper takes n and returns n multiplied by 2")
    assert "not a grade" in eb["notice"].lower()
    assert eb["coverage_ratio"] > 0.0

    blocks = detect_building_blocks(g, root_dir=proj)
    assert isinstance(blocks["blocks"], list)
    drills = build_scale_it_drills(g, root_dir=proj)
    assert len(drills) >= 1
    prompts = map_design_prompts(g, root_dir=proj)
    assert len(prompts["prompts"]) == 10

    # F1-F5 audit helpers
    exp_s = sample_explanations(g, n=4, root_dir=proj)
    sample_findings(g, n=4, root_dir=proj)
    pack_html = export_audit_pack_html(exp_s, kind="explanations", title="<script>alert(1)</script>")
    assert "<script>alert(1)</script>" not in pack_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in pack_html

    jpath = tmp_path / "judgments.jsonl"
    jpath.write_text('{"verdict":"CORRECT"}\n{"verdict":"INCORRECT"}\n', encoding="utf-8")
    scored = score_audit_judgments(jpath)
    assert scored["total"] == 2 and scored["precision"] == 0.5

    lrep = build_learn_report(g, root_dir=proj)
    assert lrep["quiz_integrity"]["ok"] is True


def test_learn_api_endpoints_offline_and_traversal_safe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proj, db_path = _build_fixture_project(tmp_path)
    data_dir = tmp_path / "data_dir"
    app = create_ui_app(db_path=db_path, source_path=proj, data_dir=data_dir)
    client = _SyncASGITestClient(app)

    # Prove zero network at Learning runtime
    def _blocked(*_a, **_kw):
        raise AssertionError("Network call attempted during offline Learn API!")

    monkeypatch.setattr(socket, "socket", _blocked)

    import re

    home_html = client.get("/").text
    m_csrf = re.search(r'name="repolens-csrf"\s+content="([^"]+)"', home_html)
    assert m_csrf is not None
    csrf = m_csrf.group(1)
    h = client.get("/api/v1/health").json()
    pid = h["active_project_id"]
    headers = {"X-RepoLens-CSRF": csrf}

    ov = client.get(f"/api/v1/projects/{pid}/learn/overview")
    assert ov.status_code == 200
    assert "No AI model" in ov.json()["honesty_notice"]

    # Traversal rejection on learn/lines
    trav = client.get(f"/api/v1/projects/{pid}/learn/lines", params={"file": "../../etc/passwd"})
    assert trav.status_code == 403

    ln = client.get(
        f"/api/v1/projects/{pid}/learn/lines",
        params={"file": "app.py", "start_line": 1, "end_line": 10},
    )
    assert ln.status_code == 200 and len(ln.json()["lines"]) == 10

    assert client.get(f"/api/v1/projects/{pid}/learn/function", params={"target": "helper"}).status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/learn/architecture").status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/learn/diagram", params={"kind": "layers"}).status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/learn/findings").status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/learn/quiz").status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/learn/interview").status_code == 200
    assert client.get(f"/api/v1/projects/{pid}/learn/design").status_code == 200

    def _post_sync(path: str, hdrs: dict[str, str], payload: dict | None = None) -> tuple[int, bytes]:
        raw_body = json.dumps(payload or {}).encode("utf-8")
        req_hdrs = [(b"host", b"127.0.0.1:8765"), (b"content-type", b"application/json")]
        for k, v in hdrs.items():
            req_hdrs.append((k.lower().encode("latin-1"), v.encode("latin-1")))
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("latin-1"),
            "query_string": b"",
            "root_path": "",
            "headers": req_hdrs,
            "client": ("127.0.0.1", 12345),
            "server": ("127.0.0.1", 8765),
        }
        status_h = [500]
        chunks: list[bytes] = []
        sent = False

        async def _recv():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": raw_body, "more_body": False}
            return {"type": "http.disconnect"}

        async def _send(msg):
            if msg["type"] == "http.response.start":
                status_h[0] = int(msg["status"])
            elif msg["type"] == "http.response.body":
                chunks.append(bytes(msg.get("body", b"")))

        coro = app(scope, _recv, _send)
        try:
            while True:
                coro.send(None)
        except StopIteration:
            pass
        return status_h[0], b"".join(chunks)

    st_eb, _ = _post_sync(
        f"/api/v1/projects/{pid}/learn/explain-back",
        headers,
        {"level": "function", "target": "helper", "text": "doubles n"},
    )
    assert st_eb == 200

    # CSRF check
    st_bad, _ = _post_sync(
        f"/api/v1/projects/{pid}/learn/progress/reset",
        {"X-RepoLens-CSRF": "wrong"},
    )
    assert st_bad == 403
