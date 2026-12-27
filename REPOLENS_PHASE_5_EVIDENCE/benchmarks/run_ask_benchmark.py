"""Run the Phase 5 development Ask benchmark without accessing research splits.

Run from the repository root with the project virtual environment.
The checks are evidence proxies. Review semantic completeness separately.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import tempfile
import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from repolens.ask.answer import answer_question
from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj
from repolens.ui.server import create_ui_app

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REPOS = {
    "demo_repo": ROOT / "src/repolens/demo_repo",
    "typer": ROOT / "corpus/repos/typer",
    "express": ROOT / "corpus/repos/express",
    "gin": ROOT / "corpus/repos/gin",
    "repolens": ROOT,
}

# Each row records a source file and an independently inspectable source fragment,
# followed by the answer fields that should contain the evidence. Empty target
# means the question is evaluated through its intent and evidence fields.
# These checks measure specific observable facts, not full semantic correctness.
HISTORICAL = [
    ("python/auth.py", "def authorize_request", "DEFINE", "authorize_request"),
    ("python/auth.py", "class TokenVerifier", "DEFINE", "TokenVerifier"),
    ("python/service.py", "authorize_request(token, route)", "CALLERS", "handle_api_call"),
    ("python/auth.py", "digest_payload", "CALLEES", "digest_payload"),
    ("python/auth.py", "digest_payload", "CALLERS", "authorize_request"),
    ("python/service.py", "test_authorize_request_demo", "TESTS", "test_authorize_request_demo"),
    ("python/service.py", "def handle_api_call", "EXPLAIN", "authorize_request"),
    ("python/service.py", "def handle_api_call", "CALLERS", "handle_api_call"),
    ("python/auth.py", 'prefix: str = "rl"', "", ""),
    ("README.md", "", "OVERVIEW", ""),
    ("scripts/docs.py", "verify_readme", "", ""),
    ("typer/utils.py", "def get_params_from_function", "DEFINE", "get_params_from_function"),
    ("typer/core.py", "class TyperArgument", "DEFINE", "TyperArgument"),
    ("typer/main.py", "class Typer", "EXPLAIN", "Typer"),
    ("pyproject.toml", "typer.cli:main", "ENTRYPOINTS", ""),
    ("typer/main.py", "class Typer", "ARCHITECTURE", ""),
    ("typer/cli.py", "def main", "", ""),
    ("typer/main.py", "get_params_from_function", "CALLERS", "get_params_from_function"),
    ("typer/main.py", "def except_hook", "CALLEES", "except_hook"),
    ("typer/main.py", "", "HOTSPOTS", ""),
    ("typer", "", "", ""),
    ("typer/main.py", "class Typer", "OVERVIEW", ""),
    ("lib/express.js", "function createApplication", "DEFINE", "createApplication"),
    ("lib/express.js", "function createApplication", "CALLEES", "createApplication"),
    ("lib/express.js", "function createApplication", "EXPLAIN", "createApplication"),
    ("lib/application.js", "tryRender", "CALLERS", "tryRender"),
    ("index.js", "lib/express", "ENTRYPOINTS", ""),
    ("lib/express.js", "createApplication", "ARCHITECTURE", ""),
    ("lib/express.js", "function createApplication", "CALLEES", "createApplication"),
    ("lib/application.js", "handle", "EXPLAIN", ""),
    ("package.json", "", "", ""),
    ("gin.go", "func New(", "DEFINE", "New"),
    ("gin.go", "func (engine *Engine) Run(", "EXPLAIN", "Run"),
    ("gin.go", "func New(", "CALLERS", "New"),
    ("gin.go", "func (engine *Engine) RunQUIC(", "CALLEES", "RunQUIC"),
    ("tree.go", "", "HOTSPOTS", ""),
    ("gin_test.go", "", "TESTS", ""),
    ("README.md", "", "OVERVIEW", ""),
    ("src/repolens/pipeline.py", "def index_codebase", "DEFINE", "index_codebase"),
    ("src/repolens/pipeline.py", "def index_codebase", "CALLERS", "index_codebase"),
    ("src/repolens/ask/answer.py", "def answer_question", "CALLERS", "answer_question"),
    ("src/repolens/ui/jobs.py", "class IndexJobManager", "DEFINE", "IndexJobManager"),
    ("src/repolens/ui/server.py", "def get_view", "CALLERS", "get_view"),
    ("src/repolens/graph/ir.py", "", "", ""),
    ("src/repolens/retrieve/bm25.py", "class RetrievalIndex", "", ""),
    ("src/repolens/pipeline.py", "def index_codebase", "OVERVIEW", ""),
    ("src/repolens/ask/answer.py", "def answer_question", "", ""),
    ("src/repolens/pipeline.py", "def index_codebase", "CALLEES", "index_codebase"),
]

# Context seeds reflect the intended prior turn in the Phase 4 scenarios.
FOLLOWUPS = {
    "Q08": ("Where is authorize_request defined?", "authorize_request"),
    "Q29": ("Where is createApplication defined?", "createApplication"),
    "Q48": ("Where is index_codebase defined?", "index_codebase"),
    "E33": ("Where is authorize_request defined?", "authorize_request"),
    "E34": ("Where is digest_payload defined?", "digest_payload"),
    "E35": ("Where is createApplication defined?", "createApplication"),
}

MISSING = {"Q21", "Q31", "E08", "E15", "E20"}
AMBIGUOUS = {"Q11", "Q17", "E13", "E14"}
FALSE_PREMISE = {"Q09", "Q47", "E09", "E32"}

# Correct the rubric to the actual router vocabulary. Flow questions ask about
# execution, and repository architecture/entry points are overview requests.
INTENT_OVERRIDES = {
    "Q07": "FLOW", "Q15": "OVERVIEW", "Q16": "OVERVIEW",
    "Q25": "FLOW", "Q27": "OVERVIEW", "Q28": "OVERVIEW", "Q30": "FLOW",
    "Q33": "FLOW", "Q46": "OVERVIEW", "E26": "FLOW",
}

# Representative source facts required in the answer summary. These are
# deliberately conservative completeness checks and do not prove entailment.
# Each nested tuple gives acceptable spellings of one required fact.
FACTS = {
    "Q01": [("authorize_request",), ("python/auth.py",)],
    "Q02": [("TokenVerifier",), ("python/auth.py",)],
    "Q03": [("handle_api_call",), ("python/service.py",)],
    "Q04": [("digest_payload",), ("verify",), ("TokenVerifier",)],
    "Q05": [("authorize_request",), ("handle_api_call",), ("test_authorize_request_demo",)],
    "Q06": [("test_authorize_request_demo",)],
    "Q07": [("authorize_request",), ("deny",)],
    "Q08": [("authorize_request",), ("handle_api_call",)],
    "Q10": [("python",), ("go",), ("javascript",)],
    "Q12": [("get_params_from_function",), ("typer/utils.py",)],
    "Q13": [("TyperArgument",), ("typer/core.py",)],
    "Q14": [("Typer",), ("CLI", "entrypoint", "command")],
    "Q15": [("typer.cli.main",), ("typer/main.py", "typer.main.Typer")],
    "Q16": [("typer/main.py", "typer.main"), ("typer/core.py", "typer.core"), ("tests",)],
    "Q18": [("get_params_from_function",), ("get_callback",)],
    "Q19": [("_original_except_hook",), ("get_traceback",), ("TracebackException",)],
    "Q20": [("typer/main.py", "typer.main"), ("typer/core.py", "typer.core")],
    "Q22": [("CLI",), ("click",)],
    "Q23": [("createApplication",), ("lib/express.js",)],
    "Q24": [("mixin",), ("EventEmitter",), ("Object.create",), ("init",)],
    "Q25": [("app",), ("EventEmitter",), ("init",)],
    "Q26": [("tryRender",), ("lib/application.js",), ("render",)],
    "Q27": [("index.js",), ("lib/express.js", "lib/express")],
    "Q28": [("lib/express.js", "lib/express"), ("application.js", "lib/application"),
             ("request.js", "lib/request"), ("response.js", "lib/response"), ("view.js", "lib/view")],
    "Q29": [("mixin",), ("Object.create",), ("init",)],
    "Q30": [("handle",), ("router",)],
    "Q32": [("gin.go",), ("New",)],
    "Q33": [("Engine",), ("ListenAndServe",)],
    "Q34": [("Default",), ("New",)],
    "Q35": [("ListenAndServeQUIC",)],
    "Q36": [("tree.go",), ("context.go", "binding")],
    "Q37": [("gin_test.go",), ("routes_test.go", "context_test.go")],
    "Q38": [("HTTP",), ("Go",)],
    "Q39": [("index_codebase",), ("src/repolens/pipeline.py",)],
    "Q40": [("ui/server.py", "ui.server"), ("cli.py", "repolens.cli", "ui/jobs.py", "eval/runner.py")],
    "Q41": [("ui/server.py", "ui.server"), ("cli.py", "repolens.cli", "tests/")],
    "Q42": [("IndexJobManager",), ("src/repolens/ui/jobs.py",)],
    "Q44": [("graph/ir.py",), ("adapters",), ("resolve",), ("store",)],
    "Q45": [("BM25", "bm25"), ("RRF", "reciprocal"), ("graph",)],
    "Q46": [("ingest",), ("graph",), ("resolve",), ("retrieve",), ("ask",)],
    "Q48": [("discover_codebase",), ("build_graph",), ("SQLiteStore",)],
    "E33": [("authorize_request",), ("handle_api_call",)],
    "E34": [("digest_payload",), ("authorize_request",)],
    "E35": [("createApplication",), ("init",)],
    "E36": [("graph/ir.py",), ("adapters",), ("resolve",), ("store",)],
    "E37": [("ingest",), ("graph",), ("resolve",), ("retrieve",), ("ask",)],
}


def add_fact_checks(row: dict[str, Any], result: dict[str, Any]) -> None:
    """Apply the same summary checks to newly generated or recorded answers."""
    if "error" in result:
        return
    checks = result["checks"]
    expected_intent = INTENT_OVERRIDES.get(row["id"], row.get("intent", ""))
    if expected_intent:
        checks["intent"] = result.get("intent") == expected_intent
    summary = str(result.get("summary") or "").lower()
    facts = FACTS.get(row["id"], [])
    if facts:
        checks["summary_facts"] = all(
            any(term.lower() in summary for term in alternatives) for alternatives in facts
        )
    result["proxy_pass"] = all(checks.values())


def cases() -> list[dict[str, Any]]:
    historical = json.loads(
        (ROOT / "REPOLENS_PHASE_4_EVIDENCE/data/ask_48q_eval.json").read_text(encoding="utf-8")
    )["items"]
    assert len(historical) == len(HISTORICAL) == 48
    rows = []
    for item, (path, fragment, intent, term) in zip(historical, HISTORICAL, strict=True):
        rows.append({
            "id": item["id"], "set": "original", "repo": item["repo"],
            "question": item["question"], "original_ground_truth": item["expected_ground_truth"],
            "source": path, "fragment": fragment, "intent": intent, "term": term,
        })
    assert len(EXTRA) >= 30
    for n, (repo, question, intent, path, fragment, term) in enumerate(EXTRA, 1):
        rows.append({
            "id": f"E{n:02}", "set": "additional", "repo": repo, "question": question,
            "source": path, "fragment": fragment, "intent": intent, "term": term,
        })
    return rows


def source_check(row: dict[str, Any]) -> bool:
    path = REPOS[row["repo"]] / row["source"]
    return path.exists() and (
        not row["fragment"] or row["fragment"] in path.read_text(encoding="utf-8", errors="replace")
    )


def citation_checks(answer: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    """Verify references actually identify readable lines in the indexed source."""
    refs: set[tuple[str, int]] = set()
    selected = answer.get("selected_symbol") or {}
    if selected.get("file"):
        refs.add((str(selected["file"]), int(selected.get("start_line") or 1)))
    for item in answer.get("answer_statements") or []:
        ref = item.get("source_ref") or {}
        if ref.get("file"):
            refs.add((str(ref["file"]), int(ref.get("line") or ref.get("start_line") or 1)))
    for item in (answer.get("sections") or {}).get("resolved_items") or []:
        if item.get("call_site_file"):
            refs.add((str(item["call_site_file"]), int(item.get("call_site_line") or 1)))
    checks = []
    for filename, line in sorted(refs):
        path = (root / filename).resolve()
        valid = path.is_relative_to(root.resolve()) and path.is_file()
        if valid:
            valid = 1 <= line <= len(path.read_text(encoding="utf-8", errors="replace").splitlines())
        checks.append({"file": filename, "line": line, "opens": valid})
    return checks


def grade(row: dict[str, Any], answer: dict[str, Any], root: Path) -> dict[str, Any]:
    selected = answer.get("selected_symbol") or {}
    summary = str(answer.get("answer_summary") or "")
    # Evidence text excludes query and echoed input fields.
    evidence = " ".join([
        summary, str(selected.get("qualified_name") or ""),
        json.dumps(answer.get("sections") or {}, ensure_ascii=False),
        json.dumps(answer.get("answer_statements") or [], ensure_ascii=False),
    ])
    checks: dict[str, bool] = {"source_anchor_exists": source_check(row)}
    if row["intent"]:
        checks["intent"] = answer.get("intent") == row["intent"]
    if row["term"]:
        checks["evidence_term"] = bool(
            re.search(r"(?<![\w])" + re.escape(row["term"]) + r"(?![\w])", evidence, re.I)
        )
    if row["id"] in MISSING:
        checks["missing_entity"] = not selected and bool(
            re.search(r"not found|no .*found|could not find|no symbol", summary, re.I)
        )
    if row["id"] in AMBIGUOUS:
        checks["clarification"] = bool(answer.get("disambiguation")) or (
            not selected and bool(re.search(r"not found|no .*found|ambiguous", summary, re.I))
        )
    if row["id"] in FALSE_PREMISE:
        checks["premise_caveat"] = bool(
            re.search(r"\b(?:no|not|does not|doesn't|offline|unsupported|cannot|never)\b", summary, re.I)
        )
    if row["id"] in FOLLOWUPS:
        checks["followup_target"] = FOLLOWUPS[row["id"]][1] in str(selected.get("qualified_name") or "")
    refs = citation_checks(answer, root)
    if refs:
        checks["citation_lines_open"] = all(ref["opens"] for ref in refs)
    result = {
        "checks": checks, "proxy_pass": all(checks.values()), "citations": refs,
        "intent": answer.get("intent"), "selected_symbol": selected.get("qualified_name"),
        "disambiguation": bool(answer.get("disambiguation")), "summary": summary[:1600],
    }
    add_fact_checks(row, result)
    return result


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    return values[min(len(values) - 1, int((len(values) - 1) * fraction + 0.5))]


def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    result = {}
    for dataset in ("original", "additional"):
        for mode in ("direct", "asgi"):
            group = [r[mode] for r in records if r["set"] == dataset and mode in r]
            durations = [r["latency_ms"] for r in group]
            checks: dict[str, list[bool]] = {}
            for record in group:
                for name, value in record.get("checks", {}).items():
                    checks.setdefault(name, []).append(value)
            result[f"{dataset}_{mode}"] = {
                "count": len(group), "proxy_pass": sum(bool(r.get("proxy_pass")) for r in group),
                "errors": sum("error" in r for r in group),
                "checks": {k: {"pass": sum(v), "total": len(v)} for k, v in sorted(checks.items())},
                "latency_ms": {
                    "median": round(statistics.median(durations), 2) if durations else 0,
                    "p95": round(percentile(durations, .95), 2),
                },
                "failed_ids": [
                    r["id"] for r in records
                    if r["set"] == dataset and mode in r and not r[mode].get("proxy_pass")
                ],
            }
    return result


def run(repo_names: list[str], output: Path, ids: set[str] | None = None) -> None:
    rows = cases()
    if ids:
        rows = [row for row in rows if row["id"] in ids]
    records: list[dict[str, Any]] = []
    index_info = {}
    with tempfile.TemporaryDirectory(prefix="repolens-p5-bench-", ignore_cleanup_errors=True) as temp:
        temp_root = Path(temp)
        for repo in repo_names:
            root = REPOS[repo].resolve()
            if not root.exists():
                raise FileNotFoundError(f"Missing local development repository {repo}: {root}")
            out = temp_root / repo
            # Never traverse corpus, research artifacts, or previous evidence when indexing RepoLens.
            ignored = frozenset(
                p.name for p in root.iterdir() if p.is_dir() and p.name not in {"src", "tests"}
            ) if repo == "repolens" else frozenset()
            start = time.perf_counter()
            indexed = index_codebase(IndexConfig(
                target_path=root, out_dir=out, jobs=1, extra_ignore_dirs=ignored,
            ))
            graph = indexed.graph
            index = RetrievalIndex.build(graph)
            adjacency = FunctionGraphAdj.build(graph, index)
            index_info[repo] = {
                "files": len(graph.files), "nodes": len(graph.nodes), "edges": len(graph.edges),
                "index_ms": round((time.perf_counter() - start) * 1000, 2),
            }
            print(f"Indexed {repo}: {index_info[repo]}", flush=True)
            app = create_ui_app(
                db_path=indexed.db_path, source_path=root, data_dir=out / "ui-state", offline=True,
            )
            with TestClient(app, base_url="http://127.0.0.1") as client:
                html = client.get("/app")
                html.raise_for_status()
                token = re.search(r'name="repolens-csrf"\s+content="([^"]+)"', html.text)
                if not token:
                    raise RuntimeError("CSRF token missing from app")
                headers = {"X-RepoLens-CSRF": token.group(1)}
                for row in (r for r in rows if r["repo"] == repo):
                    entry = dict(row)
                    seed = FOLLOWUPS.get(row["id"])
                    session = None
                    history = None
                    if seed:
                        prior = answer_question(graph, index, adjacency, seed[0], root_dir=root)
                        session = (prior.get("selected_symbol") or {}).get("qualified_name")
                        history = [{"resolved_target": session, "question": seed[0]}]
                    for mode in ("direct", "asgi"):
                        start = time.perf_counter()
                        try:
                            if mode == "direct":
                                answer = answer_question(
                                    graph, index, adjacency, row["question"], root_dir=root,
                                    session_target=session,
                                )
                            else:
                                response = client.post(
                                    "/api/v1/ask", headers=headers,
                                    json={"question": row["question"], "history": history,
                                          "session_target": session},
                                )
                                response.raise_for_status()
                                answer = response.json()
                            elapsed = (time.perf_counter() - start) * 1000
                            entry[mode] = grade(row, answer, root)
                        except Exception as exc:
                            elapsed = (time.perf_counter() - start) * 1000
                            entry[mode] = {"proxy_pass": False, "error": str(exc)[:500]}
                        entry[mode]["latency_ms"] = round(elapsed, 2)
                    records.append(entry)
            # Save progress after each repository, including failures.
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps({
                "method": "Development evidence proxies; semantic review required. ASGI uses TestClient, not browser.",
                "rubric_version": 2,
                "index_info": index_info, "aggregate": aggregate(records), "records": records,
            }, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Completed {repo}: {len(records)} total questions", flush=True)


# Additional questions use local source as ground truth. A question may have
# multiple required terms, separated by |. The expected intent is checked
# independently from the source/evidence checks.
EXTRA = [
    ("demo_repo", "Find the definition of digest_payload.", "DEFINE", "python/auth.py", "def digest_payload", "digest_payload"),
    ("demo_repo", "Where is handle_api_call defined?", "DEFINE", "python/service.py", "def handle_api_call", "handle_api_call"),
    ("demo_repo", "Which code calls digest_payload?", "CALLERS", "python/auth.py", "digest_payload(", "authorize_request"),
    ("demo_repo", "What functions does authorize_request invoke?", "CALLEES", "python/auth.py", "digest_payload(", "digest_payload"),
    ("demo_repo", "Explain python.auth.TokenVerifier.verify.", "EXPLAIN", "python/auth.py", "def verify", "TokenVerifier.verify"),
    ("demo_repo", "Where is python.auth.TokenVerifier defined?", "DEFINE", "python/auth.py", "class TokenVerifier", "TokenVerifier"),
    ("demo_repo", "Which tests cover authorize_request?", "TESTS", "python/service.py", "def test_authorize_request_demo", "test_authorize_request_demo"),
    ("demo_repo", "Where is MissingPaymentGateway defined?", "", "python/auth.py", "class TokenVerifier", "not found"),
    ("demo_repo", "Why does TokenVerifier use PostgreSQL and Redis?", "", "python/auth.py", "class TokenVerifier", ""),
    ("demo_repo", "Describe the project architecture.", "", "README.md", "", ""),
    ("typer", "Find the definition of get_params_from_function.", "DEFINE", "typer/utils.py", "def get_params_from_function", "get_params_from_function"),
    ("typer", "Where is typer.core.TyperArgument defined?", "DEFINE", "typer/core.py", "class TyperArgument", "TyperArgument"),
    ("typer", "Where is main defined?", "", "typer/cli.py", "def main", ""),
    ("typer", "Who calls verify?", "", "scripts/docs.py", "verify_readme", ""),
    ("typer", "Where is GraphQLSubscriptionResolver defined?", "", "typer/core.py", "class TyperArgument", "not found"),
    ("typer", "What does the Typer class do?", "EXPLAIN", "typer/main.py", "class Typer", "Typer"),
    ("express", "Locate createApplication.", "DEFINE", "lib/express.js", "function createApplication", "createApplication"),
    ("express", "What does createApplication call?", "CALLEES", "lib/express.js", "app.init()", "init"),
    ("express", "Who calls tryRender?", "CALLERS", "lib/application.js", "tryRender", "render"),
    ("express", "Where is DjangoMiddlewareAdapter defined?", "", "lib/express.js", "function createApplication", "not found"),
    ("express", "What are the entry points?", "", "index.js", "lib/express", ""),
    ("express", "How does createApplication work?", "EXPLAIN", "lib/express.js", "function createApplication", "createApplication"),
    ("gin", "Where is New defined?", "DEFINE", "gin.go", "func New(", "New"),
    ("gin", "Who calls New?", "CALLERS", "gin.go", "New()", "Default"),
    ("gin", "What does Engine.Run call?", "CALLEES", "gin.go", "http.ListenAndServe", "ListenAndServe"),
    ("gin", "Explain Engine.Run.", "EXPLAIN", "gin.go", "func (engine *Engine) Run(", "Run"),
    ("gin", "What tests cover gin.go?", "TESTS", "gin_test.go", "", "gin_test.go"),
    ("repolens", "Where is index_codebase defined?", "DEFINE", "src/repolens/pipeline.py", "def index_codebase", "index_codebase"),
    ("repolens", "Who calls answer_question?", "CALLERS", "src/repolens/ui/server.py", "answer_question(", "answer_question"),
    ("repolens", "Locate IndexJobManager.", "DEFINE", "src/repolens/ui/jobs.py", "class IndexJobManager", "IndexJobManager"),
    ("repolens", "What does index_codebase call?", "CALLEES", "src/repolens/pipeline.py", "discover_codebase(", "discover_codebase"),
    ("repolens", "How does RepoLens send all source code to OpenAI by default?", "", "src/repolens/pipeline.py", "offline indexing", ""),
    ("demo_repo", "Who calls it?", "CALLERS", "python/service.py", "authorize_request(token, route)", "handle_api_call"),
    ("demo_repo", "Who calls it?", "CALLERS", "python/auth.py", "digest_payload(", "authorize_request"),
    ("express", "What does it call?", "CALLEES", "lib/express.js", "app.init()", "createApplication"),
    ("repolens", "What breaks if I modify src/repolens/graph/ir.py?", "", "src/repolens/graph/ir.py", "class GraphIR", ""),
    ("repolens", "Describe the architecture of RepoLens.", "OVERVIEW", "src/repolens/pipeline.py", "def index_codebase", ""),
    ("demo_repo", "Where is digest_payload implemented?", "DEFINE", "python/auth.py", "def digest_payload", "digest_payload"),
    ("demo_repo", "Which function invokes TokenVerifier.verify?", "CALLERS", "python/auth.py", "verifier.verify(token)", "authorize_request"),
    ("demo_repo", "Which tests exercise handle_api_call?", "TESTS", "python/service.py", "def test_authorize_request_demo", "test_authorize_request_demo"),
    ("demo_repo", "Where is python.auth.authorize_request implemented?", "DEFINE", "python/auth.py", "def authorize_request", "authorize_request"),
    ("express", "Locate the definition of createApplication in lib/express.js.", "DEFINE", "lib/express.js", "function createApplication", "createApplication"),
    ("gin", "Who invokes gin.New?", "CALLERS", "gin.go", "engine := New(", "Default"),
    ("gin", "Where is Engine.RunQUIC defined?", "DEFINE", "gin.go", "func (engine *Engine) RunQUIC(", "RunQUIC"),
    ("express", "Explain the request handler created by createApplication.", "EXPLAIN", "lib/express.js", "app.handle(req, res, next)", "createApplication"),
]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repos", nargs="+", choices=list(REPOS), default=list(REPOS))
    parser.add_argument("--output", type=Path, default=HERE / "ask_results.json")
    parser.add_argument("--ids", nargs="+", help="Run only the specified question IDs")
    parser.add_argument("--regrade", type=Path, help="Reapply the rubric to recorded results")
    args = parser.parse_args()
    if args.regrade:
        data = json.loads(args.regrade.read_text(encoding="utf-8"))
        for row in data["records"]:
            for mode in ("direct", "asgi"):
                if mode in row:
                    add_fact_checks(row, row[mode])
        data["aggregate"] = aggregate(data["records"])
        data["rubric_version"] = 2
        args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        run(args.repos, args.output, set(args.ids) if args.ids else None)
