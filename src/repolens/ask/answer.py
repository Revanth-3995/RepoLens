"""Deterministic rule-and-template Q&A answer engine (`Phase 6 §4`)."""

from __future__ import annotations

import difflib
import heapq
import re
import time
from collections import Counter, defaultdict, deque
from dataclasses import replace
from pathlib import Path
from typing import Any

from repolens.ask.explainer import (
    _complexity_summary_dict,
    build_execution_flow,
    explain_function_implementation,
    read_line_context,
    read_node_source,
    summarize_test_function,
)
from repolens.ask.router import _PRONOUN_TARGETS, RoutedQuestion, route_question
from repolens.comprehend.cards import (
    build_file_card,
    build_function_card,
    build_project_card,
)
from repolens.evidence.builder import _read_verified_excerpt, build_evidence_bundle
from repolens.evidence.paths import node_display_label
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind, ParseStatus
from repolens.graph.ir import EdgeRecord, FileRecord, GraphIR, NodeRecord
from repolens.knowledge_roles import file_scope
from repolens.learn.impact import analyze_target_blast_radius
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, _run_power_ppr, run_system_query
from repolens.retrieve.tokenizer import split_code_identifier, tokenize_code_text

DISCLAIMER_TEXT = (
    "Answered from static analysis. No AI model. "
    "Every statement links to source files/lines or static-inference rules."
)

PLAIN_LABELS: dict[str, dict[str, str]] = {
    "EXTRACTED_FACT": {
        "plain": "Observed in source",
        "tooltip": "EXTRACTED_FACT: Read directly from parsed AST coordinates and source bytes.",
    },
    "STATIC_INFERENCE": {
        "plain": "Inferred by static analysis",
        "tooltip": "STATIC_INFERENCE: Derived statically by name/type resolution rules without running code.",
    },
    "ML_PREDICTION": {
        "plain": "Ranked by learned model",
        "tooltip": "ML_PREDICTION: Ordered by deterministic ranking features (never generative AI).",
    },
}


def _node_file_path(node: NodeRecord, files_by_id: dict[str, FileRecord]) -> str:
    frec = files_by_id.get(node.file_id or "")
    return frec.repo_rel_path if frec is not None else ""


def _resolve_symbol_matches(
    graph: GraphIR,
    target_expr: str | None,
    *,
    selected_node_id: str | None = None,
    allowed_kinds: tuple[NodeKind, ...] = (NodeKind.FUNCTION, NodeKind.CLASS),
) -> tuple[list[NodeRecord], int]:
    """Deterministically rank symbol matches and return `(matches, best_tier)`."""
    nodes_by_id = {n.id: n for n in graph.nodes}
    if selected_node_id and selected_node_id in nodes_by_id:
        nd = nodes_by_id[selected_node_id]
        return [nd], 0

    if not target_expr:
        return [], 99

    q = target_expr.strip()
    q_low = q.lower()
    q_norm = q.replace("::", ".").replace("/", ".").lower()

    scored: list[tuple[int, int, int, str, NodeRecord]] = []
    kind_set = set(allowed_kinds)
    for nd in graph.nodes:
        if nd.kind not in kind_set:
            continue
        name = (nd.name or "").strip()
        qname = (nd.qualified_name or "").strip()
        tier: int | None = None
        # Most queries are bare identifiers. Avoid normalizing every qualified
        # name in the graph for the common nonmatching case.
        if qname and (qname == q or (len(qname) == len(q) and qname.lower() == q_low)):
            tier = 0
        elif name and name == q:
            tier = 1
        elif qname:
            tail = qname.rsplit(".", 1)[-1].rsplit("::", 1)[-1].rsplit("/", 1)[-1]
            if "." in q_norm or tail.lower() == q_low:
                qname_norm = qname.replace("::", ".").replace("/", ".").lower()
                if qname_norm == q_norm:
                    tier = 0
                elif qname_norm.endswith("." + q_norm):
                    tier = 2
        if tier is None and name and name.lower() == q_low:
            tier = 3

        if tier is not None:
            kind_pref = 0 if nd.kind == NodeKind.FUNCTION else 1
            test_pref = 1 if nd.is_test else 0
            scored.append((tier, test_pref, kind_pref, qname or name or nd.id, nd))

    if not scored:
        return [], 99
    scored.sort(key=lambda item: (item[0], item[1], item[2], item[3], item[4].id))
    best_tier = scored[0][0]
    return [item[4] for item in scored], best_tier


def _resolve_file_matches(graph: GraphIR, target_expr: str | None) -> list[FileRecord]:
    """Deterministically match indexed files by exact path, suffix, or stem."""
    if not target_expr:
        return []
    raw = target_expr.strip().replace("\\", "/").lstrip("./")
    low = raw.lower()
    exact: list[FileRecord] = []
    suffix: list[FileRecord] = []
    partial: list[FileRecord] = []
    for frec in sorted(graph.files, key=lambda f: f.repo_rel_path):
        p = frec.repo_rel_path
        plow = p.lower()
        stem = p.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()
        if plow == low or p.rsplit("/", 1)[-1].lower() == low or stem == low:
            exact.append(frec)
        elif plow.endswith("/" + low) or plow.endswith(low):
            suffix.append(frec)
        elif low in plow:
            partial.append(frec)
    return exact or suffix or partial


def _symbol_summary(nd: NodeRecord, files_by_id: dict[str, FileRecord]) -> dict[str, Any]:
    return {
        "node_id": nd.id,
        "name": nd.name or nd.qualified_name,
        "qualified_name": nd.qualified_name or nd.name,
        "kind": nd.kind.value,
        "language": nd.language,
        "file": _node_file_path(nd, files_by_id),
        "start_line": nd.start_line,
        "end_line": nd.end_line,
        "is_test": nd.is_test,
    }


def _build_hit_item(
    *,
    graph: GraphIR,
    index: RetrievalIndex,
    node: NodeRecord | None,
    doc_id: str | None,
    rank: int,
    score: float,
    query_text: str,
    system_used: str,
    edge_view: str,
    include_evidence: bool = True,
    model_hash: str | None = None,
    feature_contributions: dict[str, float] | None = None,
    learner_name: str | None = None,
    b2_seeds_override: list[tuple[str, float]] | None = None,
) -> dict[str, Any]:
    files_by_id = {f.id: f for f in graph.files}
    if doc_id is not None and doc_id in index.doc_idx_by_external:
        d = index.docs[index.doc_idx_by_external[doc_id]]
        frec = files_by_id.get((node.file_id if node else None) or "")
        if frec is None:
            frec = next((f for f in graph.files if f.repo_rel_path == d.repo_rel_path), None)
        sb = int(node.start_byte or 0) if node else 0
        eb = int(node.end_byte or 0) if node else 0
        excerpt, line_cnt, truncated, verified = _read_verified_excerpt(
            graph, frec, sb, eb, d.body, max_lines=40
        )
        bundle = (
            build_evidence_bundle(
                graph,
                index,
                query_id="q_ask",
                query_text=query_text,
                system=system_used,
                edge_view=edge_view,
                target_doc_id=d.doc_id,
                rank=rank,
                score=score,
                model_hash=model_hash,
                feature_contributions=feature_contributions,
                learner_name=learner_name,
                b2_seeds_override=b2_seeds_override,
            )
            if include_evidence
            else None
        )
        return {
            "rank": rank,
            "score": round(float(score), 6),
            "doc_id": d.doc_id,
            "node_id": d.node_id,
            "name": d.name,
            "qualified_name": d.qualified_name,
            "kind": (node.kind.value if node else "function"),
            "file": d.repo_rel_path,
            "start_line": d.start_line,
            "end_line": d.end_line,
            "language": d.language,
            "signature": d.signature,
            "body_excerpt": excerpt,
            "body_line_count": line_cnt,
            "excerpt_truncated": truncated,
            "content_verified": verified,
            "parse_status": (frec.parse_status.value if frec else ParseStatus.PARSED.value),
            "evidence": bundle,
        }

    assert node is not None
    frec = files_by_id.get(node.file_id or "")
    rel_file = frec.repo_rel_path if frec is not None else ""
    sb = int(node.start_byte or 0)
    eb = int(node.end_byte or 0)
    excerpt, line_cnt, truncated, verified = _read_verified_excerpt(
        graph, frec, sb, eb, node.signature or node.qualified_name, max_lines=40
    )
    return {
        "rank": rank,
        "score": round(float(score), 6),
        "doc_id": None,
        "node_id": node.id,
        "name": node.name or node.qualified_name,
        "qualified_name": node.qualified_name or node.name,
        "kind": node.kind.value,
        "file": rel_file,
        "start_line": node.start_line,
        "end_line": node.end_line,
        "language": node.language,
        "signature": node.signature,
        "body_excerpt": excerpt,
        "body_line_count": line_cnt,
        "excerpt_truncated": truncated,
        "content_verified": verified,
        "parse_status": (frec.parse_status.value if frec else ParseStatus.PARSED.value),
        "evidence": None,
    }


def _find_doc_id_for_node(index: RetrievalIndex, node_id: str) -> str | None:
    idx = index.doc_idx_by_node.get(node_id)
    if idx is not None and 0 <= idx < len(index.docs):
        return index.docs[idx].doc_id
    return None


def _read_readme_opening(graph: GraphIR, root_dir: Path | None) -> dict[str, Any] | None:
    """Read up to 25 verbatim lines from top-level README* if present on disk."""
    base = root_dir
    if base is None and graph.snapshot.root_path:
        base = Path(graph.snapshot.root_path)
    if base is None or not base.is_dir():
        return None
    for name in ("README.md", "README.rst", "README.txt", "README"):
        fp = base / name
        if fp.is_file():
            try:
                raw_lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            excerpt_lines = raw_lines[:25]
            return {
                "file": name,
                "lines": excerpt_lines,
                "truncated": len(raw_lines) > 25,
            }
    return None


def _repo_unresolved_call_count(graph: GraphIR) -> int:
    return sum(
        1
        for e in graph.edges
        if e.kind == EdgeKind.CALLS
        and e.status in (EdgeStatus.UNRESOLVED, EdgeStatus.DYNAMIC)
    )


def _repo_caveats(graph: GraphIR, extra: list[str] | None = None) -> list[str]:
    out: list[str] = []
    partial_files = [f for f in graph.files if f.parse_status == ParseStatus.PARTIAL]
    if partial_files:
        out.append(
            f"{len(partial_files)} file(s) had syntax errors (partial parse); symbols or edges in those files may be incomplete."
        )
    langs = {f.language.lower() for f in graph.files}
    if langs & {"c", "cpp"}:
        out.append(
            "C/C++ resolution does not run a full preprocessor; macros and complex templates remain experimental/unresolved."
        )
    if "text" in langs:
        out.append(
            "Files at Tier 0 ('text') are indexed for lexical search only without call-graph resolution."
        )
    if extra:
        for item in extra:
            if item and item not in out:
                out.append(item)
    return out


def _followups_for_symbol(
    sym: NodeRecord | None,
    *,
    intent: str,
    graph: GraphIR,
) -> list[str]:
    if sym is None:
        return generate_example_questions(graph)[:4]
    nodes_by_id = {n.id: n for n in graph.nodes}
    nm = sym.name or sym.qualified_name
    callers = sorted(
        {
            nodes_by_id[e.src].name or nodes_by_id[e.src].qualified_name
            for e in graph.edges
            if e.dst == sym.id and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.src in nodes_by_id and not nodes_by_id[e.src].is_test
        }
    )
    callees = sorted(
        {
            nodes_by_id[e.dst].name or nodes_by_id[e.dst].qualified_name
            for e in graph.edges
            if e.src == sym.id and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst in nodes_by_id
        }
    )
    chips: list[str] = []
    if intent != "CALLERS":
        chips.append(f"Who calls {nm}?")
    if callers and callers[0] != nm and intent in ("EXPLAIN", "FLOW", "DEFINE", "CONCEPT"):
        chips.append(f"What does {callers[0]} do?")
    if intent != "CALLEES" and (callees or intent != "CALLERS"):
        chips.append(f"What does {nm} call?")
    if intent != "FLOW":
        chips.append(f"How does {nm} work?")
    if intent != "TESTS":
        chips.append(f"What tests cover {nm}?")
    if intent != "EXPLAIN":
        chips.append(f"What does {nm} do?")
    if len(chips) < 4:
        chips.append(f"Where is {nm} defined?")
    return list(dict.fromkeys(chips))[:4]


def generate_example_questions(graph: GraphIR) -> list[str]:
    """Generate deterministic clickable example questions grounded in THIS repo's symbols."""
    nodes_by_id = {n.id: n for n in graph.nodes}
    in_calls: Counter[str] = Counter()
    tested_targets: Counter[str] = Counter()

    for e in graph.edges:
        if e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst in nodes_by_id:
            in_calls[e.dst] += 1
        elif e.kind == EdgeKind.TESTS and e.dst in nodes_by_id:
            tested_targets[e.dst] += 1

    fn_nodes = heapq.nsmallest(
        2,
        (n for n in graph.nodes if n.kind == NodeKind.FUNCTION and (n.name or n.qualified_name)),
        key=lambda n: (1 if n.is_test else 0, -(in_calls.get(n.id, 0)), n.qualified_name, n.id),
    )

    questions: list[str] = []
    if in_calls:
        top_called_id = min(
            in_calls.items(),
            key=lambda kv: (-kv[1], nodes_by_id[kv[0]].qualified_name, kv[0]),
        )[0]
        nd = nodes_by_id[top_called_id]
        questions.append(f"Who calls {nd.name or nd.qualified_name}?")
    elif fn_nodes:
        questions.append(f"Who calls {fn_nodes[0].name or fn_nodes[0].qualified_name}?")

    if fn_nodes:
        def_nd = fn_nodes[1] if len(fn_nodes) > 1 else fn_nodes[0]
        questions.append(f"Where is {def_nd.name or def_nd.qualified_name} defined?")

    if tested_targets:
        t_id = min(
            tested_targets.items(),
            key=lambda kv: (-kv[1], nodes_by_id[kv[0]].qualified_name, kv[0]),
        )[0]
        t_nd = nodes_by_id[t_id]
        questions.append(f"What tests cover {t_nd.name or t_nd.qualified_name}?")
    elif fn_nodes:
        questions.append(f"What tests cover {fn_nodes[0].name or fn_nodes[0].qualified_name}?")

    questions.append("Which functions are the most complex?")
    questions.append("What does this project do?")

    seen: set[str] = set()
    uniq: list[str] = []
    for q in questions:
        if q not in seen:
            seen.add(q)
            uniq.append(q)
    return uniq[:5]


def _disambiguation_payload(
    matches: list[NodeRecord],
    best_tier: int,
    target_expr: str | None,
    files_by_id: dict[str, FileRecord],
    *,
    selected_node_id: str | None,
) -> dict[str, Any] | None:
    if selected_node_id or best_tier == 0 or len(matches) < 2:
        return None
    top_tier_matches = matches[:6]
    distinct_same_name = [
        m for m in top_tier_matches if (m.name or "").lower() == (matches[0].name or "").lower()
    ]
    cands = distinct_same_name if len(distinct_same_name) > 1 else top_tier_matches[:5]
    if len(cands) <= 1:
        return None
    label_txt = target_expr or (matches[0].name or "symbol")
    return {
        "prompt": f"Which `{label_txt}` did you mean?",
        "candidates": [_symbol_summary(m, files_by_id) for m in cands],
    }


def _hotspot_items(
    graph: GraphIR,
    *,
    subkind: str,
    limit: int = 10,
) -> tuple[str, list[dict[str, Any]], str]:
    files_by_id = {f.id: f for f in graph.files}
    metrics = {m.node_id: m for m in graph.function_metrics}

    res_in_calls: Counter[str] = Counter()
    amb_in_calls: Counter[str] = Counter()
    tested_ids: set[str] = set()
    pr_adj: dict[str, list[str]] = {}

    for e in graph.edges:
        if e.kind == EdgeKind.CALLS:
            if e.status == EdgeStatus.RESOLVED and e.dst:
                res_in_calls[e.dst] += 1
            elif e.status == EdgeStatus.AMBIGUOUS:
                for cid in e.candidates:
                    amb_in_calls[cid] += 1
        elif e.kind == EdgeKind.TESTS and e.status == EdgeStatus.RESOLVED and e.dst:
            tested_ids.add(e.dst)
        if e.kind != EdgeKind.CONTAINS and e.status == EdgeStatus.RESOLVED and e.dst:
            pr_adj.setdefault(e.src, []).append(e.dst)

    fn_nodes = [n for n in graph.nodes if n.kind == NodeKind.FUNCTION]
    rows: list[tuple[tuple[Any, ...], NodeRecord, dict[str, Any]]] = []

    if subkind == "dead_candidates":
        rule = (
            "Non-test functions with 0 resolved and 0 ambiguous static callers; "
            "ordered by (-loc, qualified_name). No resolved callers found (may be called dynamically)."
        )
        for n in fn_nodes:
            if n.is_test:
                continue
            if res_in_calls.get(n.id, 0) == 0 and amb_in_calls.get(n.id, 0) == 0:
                m = metrics.get(n.id)
                loc = m.loc_code if m else max(1, (n.end_line or n.start_line or 1) - (n.start_line or 1) + 1)
                rows.append(
                    (
                        (-loc, n.qualified_name, n.id),
                        n,
                        {
                            "resolved_callers": 0,
                            "ambiguous_callers": 0,
                            "loc": loc,
                            "cyclomatic": m.cyclomatic if m else 1,
                            "note": "no resolved callers found (may be called dynamically)",
                        },
                    )
                )
    elif subkind == "untested":
        rule = "Non-test functions with 0 static TESTS edges (not runtime coverage), ordered by (-cyclomatic, -resolved_callers, qualified_name)."
        for n in fn_nodes:
            if n.is_test or n.id in tested_ids:
                continue
            m = metrics.get(n.id)
            ccn = m.cyclomatic if m else 1
            rows.append(
                (
                    (-ccn, -res_in_calls.get(n.id, 0), n.qualified_name, n.id),
                    n,
                    {
                        "cyclomatic": ccn,
                        "resolved_callers": res_in_calls.get(n.id, 0),
                        "static_tests": 0,
                    },
                )
            )
    elif subkind == "called":
        all_fn_ids = sorted(n.id for n in fn_nodes)
        fn_idx = {nid: i for i, nid in enumerate(all_fn_ids)}
        n_fn = len(all_fn_ids)
        adj_l: list[list[tuple[int, float]]] = [[] for _ in range(n_fn)]
        deg = [0.0] * n_fn
        for u_id, nbrs in pr_adj.items():
            if u_id not in fn_idx:
                continue
            ui = fn_idx[u_id]
            for v_id in nbrs:
                if v_id in fn_idx and v_id != u_id:
                    vi = fn_idx[v_id]
                    adj_l[ui].append((vi, 1.0))
                    adj_l[vi].append((ui, 1.0))
                    deg[ui] += 1.0
                    deg[vi] += 1.0
        pr_vec = (
            _run_power_ppr(n_fn, adj_l, deg, [1.0 / n_fn] * n_fn, alpha=0.85, max_iter=40, tol=1e-7)
            if n_fn
            else []
        )
        pr_map = {nid: pr_vec[fn_idx[nid]] for nid in all_fn_ids}
        rule = "Functions ranked by (-resolved_in_callers, -pagerank, qualified_name) on resolved static edges."
        for n in fn_nodes:
            rc = res_in_calls.get(n.id, 0)
            pr = round(pr_map.get(n.id, 0.0), 6)
            m = metrics.get(n.id)
            rows.append(
                (
                    (-rc, -pr, n.qualified_name, n.id),
                    n,
                    {
                        "resolved_callers": rc,
                        "pagerank": pr,
                        "cyclomatic": m.cyclomatic if m else 1,
                    },
                )
            )
    elif subkind == "largest":
        rule = "Functions ordered by (-loc, -cyclomatic, qualified_name) from AST span LOC."
        for n in fn_nodes:
            m = metrics.get(n.id)
            loc = m.loc_code if m else max(1, (n.end_line or n.start_line or 1) - (n.start_line or 1) + 1)
            ccn = m.cyclomatic if m else 1
            rows.append(
                (
                    (-loc, -ccn, n.qualified_name, n.id),
                    n,
                    {"loc": loc, "cyclomatic": ccn, "max_nesting": m.max_nesting if m else 0},
                )
            )
    else:  # complex
        rule = "Functions ordered by (-cyclomatic, -max_nesting, -loc, qualified_name) using RepoLens AST decision_points rules."
        for n in fn_nodes:
            m = metrics.get(n.id)
            c_info = _complexity_summary_dict(m, n)
            rows.append(
                (
                    (-c_info["cyclomatic"], -c_info["max_nesting"], -c_info["loc"], n.qualified_name, n.id),
                    n,
                    c_info,
                )
            )

    top_rows = heapq.nsmallest(limit, rows, key=lambda r: r[0])
    items: list[dict[str, Any]] = []
    for rk, (_key, nd, extra) in enumerate(top_rows, start=1):
        items.append(
            {
                "rank": rk,
                "node_id": nd.id,
                "name": nd.name or nd.qualified_name,
                "qualified_name": nd.qualified_name,
                "file": _node_file_path(nd, files_by_id),
                "start_line": nd.start_line,
                "end_line": nd.end_line,
                "is_test": nd.is_test,
                **extra,
            }
        )
    summary = (
        f"Top {len(items)} `{subkind}` hotspot candidate(s) computed over {len(fn_nodes)} indexed function(s)."
    )
    return summary, items, rule


_GENERIC_ACTION_STEMS: frozenset[str] = frozenset(
    {
        "gener", "creat", "handl", "manag", "process", "build", "mak",
        "run", "load", "sav", "comput", "perform", "provid", "control",
        "execut", "init", "setup",
    }
)


def _is_test_path(rel_path: str) -> bool:
    rel = rel_path.replace("\\", "/").lower()
    return (
        rel.startswith("tests/")
        or "/tests/" in rel
        or rel.startswith("test/")
        or "/test_" in rel
        or rel.endswith("_test.py")
        or ".test." in rel
        or ".spec." in rel
    )


def _rerank_concept_hits(
    question: str,
    hits_tuples: list[tuple[str, float]],
    index: RetrievalIndex,
    *,
    top_k: int,
) -> list[tuple[str, float]]:
    """Rerank Q&A concept hits to prioritize non-test code and subject-stem matches."""
    if not hits_tuples:
        return []
    q_stems = list(
        dict.fromkeys(
            t for t in tokenize_code_text(question, language=None, is_query=True)
            if not t.startswith("__exact_")
        )
    )
    if not q_stems:
        return hits_tuples[:top_k]

    subject_stems = [s for s in q_stems if s not in _GENERIC_ACTION_STEMS] or q_stems
    q_low = question.lower()
    wants_tests = any(w in q_low for w in ("test", "pytest", "spec", "mock", "fixture"))

    reranked: list[tuple[float, str]] = []
    for did, base_score in hits_tuples:
        d_i = index.doc_idx_by_external.get(did)
        if d_i is None:
            reranked.append((float(base_score), did))
            continue
        d_obj = index.docs[d_i]
        id_stems = set(tokenize_code_text(d_obj.identifier_text, language=d_obj.language, is_query=False))
        path_stems = set(tokenize_code_text(d_obj.repo_rel_path, language=d_obj.language, is_query=False))
        doc_stems = set(tokenize_code_text(d_obj.docstring, language=d_obj.language, is_query=False))
        meta_stems = id_stems | path_stems | doc_stems

        subj_in_id = sum(1 for s in subject_stems if s in id_stems)
        subj_in_meta = sum(1 for s in subject_stems if s in meta_stems)

        mult = 1.0
        if not wants_tests and _is_test_path(d_obj.repo_rel_path):
            mult *= 0.35
        if subj_in_id > 0:
            mult *= 1.0 + 0.35 * (subj_in_id / len(subject_stems))
        elif subj_in_meta > 0:
            mult *= 1.0 + 0.20 * (subj_in_meta / len(subject_stems))
        elif len(q_stems) > len(subject_stems):
            # Query has a subject noun + generic action verb, but doc has zero subject match in metadata
            mult *= 0.55

        reranked.append((float(base_score) * mult, did))

    reranked.sort(key=lambda item: (-round(item[0], 12), item[1]))
    return [(did, sc) for sc, did in reranked[:top_k]]


def _linked_test_paths(graph: GraphIR, target_id: str, *, max_hops: int = 3) -> list[dict[str, Any]]:
    """Find shortest resolved call paths from tests to a target."""
    nodes = {n.id: n for n in graph.nodes}
    files = {f.id: f for f in graph.files}
    incoming: dict[str, list[str]] = defaultdict(list)
    for edge in graph.edges:
        if (
            edge.kind == EdgeKind.CALLS and edge.status == EdgeStatus.RESOLVED
            and edge.src in nodes and edge.dst in nodes
        ):
            incoming[edge.dst].append(edge.src)
    queue = deque([(target_id, [target_id])])
    seen = {target_id}
    found: list[dict[str, Any]] = []
    while queue:
        current, path = queue.popleft()
        if len(path) > max_hops:
            continue
        for source in sorted(set(incoming.get(current, [])), key=lambda nid: (nodes[nid].qualified_name, nid)):
            if source in seen:
                continue
            seen.add(source)
            node = nodes[source]
            new_path = [source, *path]
            if node.is_test and node.kind == NodeKind.FUNCTION:
                found.append({
                    "node_id": source, "qualified_name": node.qualified_name,
                    "file": files[node.file_id].repo_rel_path if node.file_id in files else "",
                    "start_line": node.start_line, "hops": len(new_path) - 1,
                    "path": [nodes[nid].qualified_name for nid in new_path],
                })
            else:
                queue.append((source, new_path))
    return sorted(found, key=lambda x: (x["hops"], x["qualified_name"], x["node_id"]))


def _architecture_dependencies(graph: GraphIR) -> list[dict[str, Any]]:
    """Summarize resolved production dependencies between source directories."""
    files = {f.id: f for f in graph.files}
    production = {f.id for f in graph.files if file_scope(f.repo_rel_path, f.is_test) == "production"}
    nodes = {n.id: n for n in graph.nodes}
    pairs: dict[tuple[str, str], dict[tuple[str, str], tuple[int, str]]] = defaultdict(dict)
    for edge in graph.edges:
        if edge.kind not in (EdgeKind.IMPORTS, EdgeKind.CALLS) or edge.status != EdgeStatus.RESOLVED:
            continue
        src, dst = nodes.get(edge.src), nodes.get(edge.dst or "")
        if not src or not dst or src.file_id not in files or dst.file_id not in files:
            continue
        sf, df = files[src.file_id], files[dst.file_id]
        if sf.id not in production or df.id not in production:
            continue
        sp, dp = sf.repo_rel_path, df.repo_rel_path
        src_dir, dst_dir = sp.rpartition("/")[0] or ".", dp.rpartition("/")[0] or "."
        if src_dir == dst_dir:
            continue
        line = edge.call_site.start_line if edge.call_site else src.start_line
        pair = pairs[(src_dir, dst_dir)]
        candidate = (max(1, int(line or 1)), edge.kind.value)
        if (sp, dp) not in pair or candidate < pair[(sp, dp)]:
            pair[(sp, dp)] = candidate
    result: list[dict[str, Any]] = []
    for (src_dir, dst_dir), file_pairs in pairs.items():
        (src_file, dst_file), (line, kind) = min(file_pairs.items())
        result.append({
            "source_directory": src_dir, "target_directory": dst_dir,
            "file_pairs": len(file_pairs), "source_file": src_file, "target_file": dst_file,
            "source_line": line, "kind": kind,
        })
    return sorted(result, key=lambda x: (-x["file_pairs"], x["source_directory"], x["target_directory"]))[:8]


def _ranking_source_evidence(
    graph: GraphIR, index: RetrievalIndex, node: NodeRecord, root_dir: Path | None
) -> list[dict[str, Any]]:
    """Return source lines showing scoring and ordering operations in a function."""
    source, verified, path = read_node_source(graph, index, node, root_dir=root_dir)
    if not verified:
        return []
    pattern = re.compile(r"(?i)\b(?:run_system_query|\w*(?:rank|score|sort|bm25|rrf|fusion)\w*)\b")
    rows: list[dict[str, Any]] = []
    for offset, line in enumerate(source.splitlines()):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or not pattern.search(stripped):
            continue
        if stripped.startswith(('"""', "'''")):
            continue
        if re.search(r"(?i)(?:\bsorted\s*\(|\.sort\s*\()", stripped):
            priority = 0
        elif "+=" in stripped:
            priority = 1
        elif re.search(r"(?i)\b(?:run_system_query|\w*score\w*)\s*\(", stripped):
            priority = 2
        elif "rrf_k" in stripped:
            priority = 3
        else:
            priority = 4
        rows.append({"file": path, "line": (node.start_line or 1) + offset, "text": stripped[:240],
                     "priority": priority})
    return sorted(rows, key=lambda r: (r["priority"], r["line"]))[:12]


def answer_question(
    graph: GraphIR,
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    question: str,
    *,
    root_dir: Path | None = None,
    edge_view: str = "native",
    system: str = "auto",
    selected_node_id: str | None = None,
    session_target: str | None = None,
    search_instead: bool = False,
    ranker_model: Any | None = None,
    db_path: Path | None = None,
    dense_index: Any | None = None,
    top_k: int = 10,
) -> dict[str, Any]:
    """Answer a plain-English user question deterministically with verified source evidence."""
    t0 = time.perf_counter()
    decision: RoutedQuestion = route_question(
        question,
        force_intent=("CONCEPT" if search_instead else None),
        session_target=session_target,
    )
    target_expr = decision.target
    eff_selected_id = selected_node_id
    # The UI may carry a node ID across turns. Resolve it only against this
    # graph, and retain the ID so identically named symbols stay unambiguous.
    if session_target and target_expr == session_target.strip():
        session_node = next((n for n in graph.nodes if n.id == target_expr), None)
        if session_node is not None:
            target_expr = session_node.qualified_name or session_node.name or session_node.id
            decision = replace(decision, target=target_expr)
            eff_selected_id = eff_selected_id or session_node.id
    if (
        decision.intent in ("DEFINE", "CALLERS", "CALLEES", "TESTS", "EXPLAIN", "FLOW")
        and target_expr.lower() in _PRONOUN_TARGETS
        and not eff_selected_id
        and not session_target
    ):
        decision = route_question(question, force_intent="CONCEPT")
        target_expr = decision.target

    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    resolutions = {r.edge_id: r for r in graph.edge_resolutions}
    fn_total = len(index.docs)
    unresolved_calls = _repo_unresolved_call_count(graph)

    statements: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    sections: dict[str, Any] = {}
    extra_caveats: list[str] = []
    disambiguation: dict[str, Any] | None = None
    selected_symbol_meta: dict[str, Any] | None = None
    follow_ups: list[str] = []
    answer_summary = ""
    how_i_read = f"How I read your question: {decision.intent.lower()} lookup for `{target_expr}`"
    system_used = system

    def _add_stmt(label: str, text: str, source_ref: dict[str, Any] | None = None) -> None:
        meta = PLAIN_LABELS.get(label, PLAIN_LABELS["EXTRACTED_FACT"])
        statements.append(
            {
                "statement_id": f"ans_{len(statements) + 1:03d}",
                "label": label,
                "plain_label": meta["plain"],
                "tooltip": meta["tooltip"],
                "text": text,
                "source_ref": source_ref,
            }
        )

    def _edge_entry(e: EdgeRecord, *, direction: str) -> dict[str, Any]:
        res = resolutions.get(e.id)
        src_nd = nodes_by_id.get(e.src)
        dst_nd = nodes_by_id.get(e.dst or "")
        cs = e.call_site
        cs_file = ""
        if cs and cs.file_id in files_by_id:
            cs_file = files_by_id[cs.file_id].repo_rel_path
        elif src_nd and src_nd.file_id in files_by_id:
            cs_file = files_by_id[src_nd.file_id].repo_rel_path
        cands = [node_display_label(cid, nodes_by_id) for cid in e.candidates[:5]]
        return {
            "edge_id": e.id,
            "kind": e.kind.value,
            "direction": direction,
            "status": e.status.value,
            "method": (res.method if res else e.method) or "syntax",
            "confidence": (res.confidence.value if (res and res.confidence) else "low"),
            "src_id": e.src,
            "src_label": node_display_label(e.src, nodes_by_id),
            "src_file": _node_file_path(src_nd, files_by_id) if src_nd else "",
            "src_line": src_nd.start_line if src_nd else None,
            "dst_id": e.dst,
            "dst_label": node_display_label(e.dst, nodes_by_id)
            if e.dst
            else (e.target_name or "(external/unresolved)"),
            "dst_file": _node_file_path(dst_nd, files_by_id) if dst_nd else "",
            "dst_line": dst_nd.start_line if dst_nd else None,
            "candidates": cands,
            "candidate_count": e.candidate_count,
            "call_site_file": cs_file,
            "call_site_line": cs.start_line if cs else None,
        }

    # --- INTENT DISPATCH ---
    # A question can assert a dependency that the source does not establish.
    # Treat a lexical source match as a lead, never proof of runtime behaviour.
    premise = re.match(
        r"(?i)^\s*why\s+does\s+([\w.:]+)\s+use\s+([\w.-]+)", question
    )
    if not premise:
        premise = re.match(
            r"(?i)^\s*how\s+does\s+([\w.:]+)\s+send\b.+?\bto\s+([\w.-]+)", question
        )
    if premise:
        subject, dependency = premise.groups()
        candidates, tier = _resolve_symbol_matches(graph, subject)
        sources = [
            read_node_source(graph, index, n, root_dir=root_dir)[0]
            for n in candidates[:6]
        ] if tier <= 3 else []
        if not sources or not any(
            re.search(r"(?i)\b" + re.escape(dependency) + r"\b", source) for source in sources
        ):
            message = (
                f"Could not verify that {subject} uses {dependency} from the indexed source. "
                "The question's premise may be unsupported."
            )
            _add_stmt("STATIC_INFERENCE", message)
            return {
                "query": question, "intent": "CONCEPT", "sub_intent": "",
                "matched_rule": "premise:unverified", "rules_hash": decision.rules_hash,
                "how_i_read_it": "How I read your question: checking the stated dependency.",
                "can_search_instead": True, "system_used": system_used, "edge_view": edge_view,
                "disclaimer": DISCLAIMER_TEXT, "plain_labels": PLAIN_LABELS,
                "answer_summary": message, "structured_fields": [], "answer_statements": statements,
                "disambiguation": None, "selected_symbol": None, "session_symbol": None,
                "sections": {}, "results": [], "caveats": [], "follow_up_chips": [],
                "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
            }

    if decision.intent == "IMPACT":
        system_used = "GRAPH_IMPACT"
        normalized = target_expr.replace("\\", "/").removeprefix("./")
        matched_file = next((f for f in graph.files if f.repo_rel_path == normalized), None)
        matches, tier = _resolve_symbol_matches(graph, target_expr) if not matched_file else ([], 99)
        how_i_read = f"How I read your question: static change impact for `{target_expr}`"
        if not matched_file and (not matches or tier > 3):
            answer_summary = f"Target `{target_expr}` was not found as an indexed file or symbol."
        elif not matched_file and len(matches) > 1:
            answer_summary = f"Multiple symbols match `{target_expr}`. Specify a qualified name or file."
            sections = {"candidates": [_symbol_summary(n, files_by_id) for n in matches[:top_k]]}
        else:
            resolved_target = matched_file.repo_rel_path if matched_file else matches[0].id
            impact = analyze_target_blast_radius(graph, target=resolved_target, max_hops=3)
            sections = {"impact": impact}
            direct = impact["direct_dependants"]
            names = [
                str(item.get("qualified_name") or item.get("file")) if isinstance(item, dict) else str(item)
                for item in direct
            ]
            # Show examples across directories before repeating one subsystem.
            groups: dict[str, list[str]] = defaultdict(list)
            for name in names:
                groups[name.rpartition("/")[0] if "/" in name else name.rpartition(".")[0]].append(name)
            names = []
            while groups and len(names) < 6:
                for group in list(groups):
                    names.append(groups[group].pop(0))
                    if not groups[group]:
                        del groups[group]
                    if len(names) >= 6:
                        break
            examples = ", ".join(f"`{name}`" for name in names[:6]) or "none resolved"
            total = impact.get("total_impacted_files")
            answer_summary = (
                f"Static impact for `{impact['target']}` within 3 dependency hops. "
                f"Direct dependants: {examples}."
                + (f" {total} other file(s) are reachable through reverse dependencies." if total is not None else "")
                + " Changes may affect these dependants; runtime effects require verification."
            )
            impact_file = matched_file.repo_rel_path if matched_file else str(impact.get("file") or "")
            if impact_file:
                _add_stmt("STATIC_INFERENCE", answer_summary, {
                    "file": impact_file, "start_line": int(impact.get("start_line") or 1),
                    "end_line": int(impact.get("start_line") or 1),
                })
            extra_caveats.append("Impact uses resolved static dependencies within three hops.")

    elif decision.intent == "OVERVIEW":
        system_used = "GRAPH_OVERVIEW"
        pcard = build_project_card(graph)
        readme = _read_readme_opening(graph, root_dir)
        langs = ", ".join(
            f"{lg} ({d['files']} files)" for lg, d in sorted(pcard["languages"].items())
        ) or "none"
        how_i_read = f"How I read your question: project overview across {pcard['files_total']} file(s) and {fn_total} function(s)"
        readme_intro = ""
        if readme is not None:
            for rln in readme.get("lines", []):
                s = rln.strip()
                if s and not s.startswith("#") and not s.startswith("```") and not s.startswith("- "):
                    readme_intro = s.replace("**", "")
                    break

        def _is_aux_path(fp: str) -> bool:
            low = fp.lower()
            return low.startswith(("docs/", "bench/", "corpus/", "paper/", "scripts/", "tests/", "test/"))

        # Summarize core source packages dynamically from graph files and module docstrings
        mod_docs_by_file: dict[str, str] = {}
        for nd in graph.nodes:
            if nd.kind == NodeKind.MODULE and nd.file_id and (nd.docstring or "").strip():
                mod_docs_by_file[nd.file_id] = (nd.docstring or "").strip().splitlines()[0].rstrip(".")

        pkg_stats: dict[str, dict[str, Any]] = {}
        code_langs = {"python", "javascript", "typescript", "java", "go", "c", "cpp"}
        for frec in graph.files:
            rel = frec.repo_rel_path
            if _is_aux_path(rel) or frec.language.lower() not in code_langs:
                continue
            path_parts = rel.split("/")
            if len(path_parts) >= 3 and path_parts[0] in ("src", "lib", "app", "pkg", "packages"):
                pkg_key = "/".join(path_parts[:3])
            elif len(path_parts) >= 2:
                pkg_key = "/".join(path_parts[:2])
            else:
                pkg_key = path_parts[0]
            ent = pkg_stats.setdefault(pkg_key, {"package": pkg_key, "files": 0, "functions": 0, "summary": ""})
            ent["files"] += 1
            if not ent["summary"] and frec.id in mod_docs_by_file:
                ent["summary"] = mod_docs_by_file[frec.id]
        for nd in graph.nodes:
            if nd.kind == NodeKind.FUNCTION and nd.file_id in files_by_id:
                frec = files_by_id[nd.file_id]
                if _is_aux_path(frec.repo_rel_path) or frec.language.lower() not in code_langs:
                    continue
                parts = frec.repo_rel_path.split("/")
                if len(parts) >= 3 and parts[0] in ("src", "lib", "app", "pkg", "packages"):
                    pkg_key = "/".join(parts[:3])
                elif len(parts) >= 2:
                    pkg_key = "/".join(parts[:2])
                else:
                    pkg_key = parts[0]
                if pkg_key in pkg_stats:
                    pkg_stats[pkg_key]["functions"] += 1

        top_packages = sorted(
            pkg_stats.values(),
            key=lambda d: (-int(d["functions"]), -int(d["files"]), str(d["package"])),
        )[:8]

        sorted_eps = sorted(
            pcard["entry_point_candidates"],
            key=lambda ep: (1 if _is_aux_path(str(ep.get("file", ""))) else 0, str(ep.get("qualified_name", ""))),
        )
        non_aux_eps = [ep for ep in sorted_eps if not _is_aux_path(str(ep.get("file", "")))]
        if non_aux_eps:
            sorted_eps = non_aux_eps
        sorted_hubs = sorted(
            pcard.get("top_hubs", []),
            key=lambda h: (1 if _is_aux_path(str(h.get("file", ""))) else 0, -float(h.get("pagerank", 0.0))),
        )

        # Primary code languages first (keep doc/config formats out of the prose lead)
        primary_langs = [
            f"{lg} ({d['files']} files, {d['functions']} functions)"
            for lg, d in sorted(pcard["languages"].items(), key=lambda kv: (-kv[1]["functions"], -kv[1]["files"], kv[0]))
            if d["functions"] > 0 or lg.lower() in code_langs
        ][:6]

        pkg_desc = "; ".join(
            f"`{p['package']}` ({p['files']} files, {p['functions']} functions"
            + (f" — {p['summary']}" if p["summary"] else "")
            + ")"
            for p in top_packages[:5]
        )
        hub_desc = ", ".join(f"`{h['qualified_name']}`" for h in sorted_hubs[:4])
        ep_desc = ", ".join(f"`{ep['qualified_name']}` (`{ep['file']}:{ep['line']}`)" for ep in sorted_eps[:3])

        q_low_ov = question.lower()
        architecture_deps = []
        if decision.sub_intent == "architecture" or "architecture" in q_low_ov or "structured" in q_low_ov:
            architecture_deps = _architecture_dependencies(graph)
            connections = ". ".join(
                f"`{d['source_directory']}` → `{d['target_directory']}` "
                f"(`{d['source_file']}:{d['source_line']}` → `{d['target_file']}`)"
                for d in architecture_deps[:6]
            )
            answer_summary = (
                f"`{pcard['root_name']}` has these core source areas: {pkg_desc or langs}. "
                + (f"Resolved cross-directory dependencies include {connections}. " if connections else
                   "No cross-directory production dependencies were resolved. ")
                + (f"Entry-point candidates include {ep_desc}." if ep_desc else "")
            )
            for dep in architecture_deps:
                _add_stmt("STATIC_INFERENCE",
                    f"`{dep['source_file']}` {dep['kind']} `{dep['target_file']}`.",
                    {"file": dep["source_file"], "start_line": dep["source_line"],
                     "end_line": dep["source_line"]})
        elif "module" in q_low_ov or "package" in q_low_ov or "component" in q_low_ov or "structured" in q_low_ov:
            answer_summary = (
                f"`{pcard['root_name']}` is organized across {len(top_packages)} core source package(s): "
                + (pkg_desc or langs)
                + f". Across the repository, RepoLens indexed {pcard['files_total']} files and {fn_total} functions (clean AST parse rate {pcard['clean_parse_rate']:.1%})."
            )
        elif "entry" in q_low_ov or "start" in q_low_ov or "execution flow" in q_low_ov:
            answer_summary = (
                (f"Execution in `{pcard['root_name']}` starts at primary entry point(s) {ep_desc or 'detected in source'}"
                 + (f" and flows into central architectural hub(s) {hub_desc}." if hub_desc else "."))
                + (f" Core packages handling this flow: {pkg_desc}." if pkg_desc else "")
            )
        elif "technolog" in q_low_ov or "stack" in q_low_ov or "language" in q_low_ov:
            answer_summary = (
                f"`{pcard['root_name']}` is implemented primarily in {', '.join(primary_langs) if primary_langs else langs} "
                f"(clean AST parse rate {pcard['clean_parse_rate']:.1%}; all indexed formats: {langs}). "
                + (f"Key modules: {pkg_desc}." if pkg_desc else "")
            )
        else:
            ov_parts: list[str] = []
            if readme_intro:
                if pcard["root_name"] and pcard["root_name"].lower() not in readme_intro.lower():
                    ov_parts.append(f"`{pcard['root_name']}` — {readme_intro.rstrip('.')}.")
                else:
                    ov_parts.append(readme_intro.rstrip(".") + ".")
            else:
                ov_parts.append(
                    f"`{pcard['root_name']}` is a multi-component codebase spanning {pcard['files_total']} files and {sum(d['functions'] for d in pcard['languages'].values())} indexed functions."
                )
            if primary_langs:
                ov_parts.append(
                    f"Its implementation uses {', '.join(primary_langs)} (clean AST parse rate {pcard['clean_parse_rate']:.1%}; total indexed formats: {langs})."
                )
            if pkg_desc:
                ov_parts.append(f"Key modules and capabilities: {pkg_desc}.")
            if hub_desc or ep_desc:
                flow_bits = []
                if ep_desc:
                    flow_bits.append(f"Primary entry points include {ep_desc}")
                if hub_desc:
                    flow_bits.append(f"while central architectural hubs are {hub_desc}")
                ov_parts.append(" ".join(flow_bits) + ".")
            answer_summary = " ".join(ov_parts)

        for fct in pcard["facts"]:
            _add_stmt(fct["label"], fct["text"], fct.get("source_ref"))
        if sorted_eps:
            ep_names = ", ".join(
                f"{ep['qualified_name']} ({ep['file']}:{ep['line']})"
                for ep in sorted_eps[:5]
            )
            _add_stmt(
                "STATIC_INFERENCE",
                f"Entry-point heuristic candidates: {ep_names}.",
                {
                    "file": sorted_eps[0]["file"],
                    "start_line": sorted_eps[0]["line"],
                    "end_line": sorted_eps[0]["line"],
                },
            )
        if readme is not None:
            _add_stmt(
                "EXTRACTED_FACT",
                f"Verbatim opening of `{readme['file']}` loaded ({len(readme['lines'])} line(s)).",
                {"file": readme["file"], "start_line": 1, "end_line": len(readme["lines"])},
            )
        sections = {
            "project_card": pcard,
            "readme": readme,
            "overview_architecture": {
                "packages": top_packages,
                "primary_languages": primary_langs,
                "entry_points": sorted_eps[:6],
                "core_hubs": sorted_hubs[:6],
            },
        }
        if architecture_deps:
            sections["overview_architecture"]["dependencies"] = architecture_deps
        seen_ids: set[str] = set()
        overview_candidates = [
            (str(h["node_id"]), float(h.get("pagerank", 0.5)) + 0.5)
            for h in sorted_hubs[:top_k]
        ] + [
            (str(ep["node_id"]), 0.9)
            for ep in sorted_eps[:top_k]
        ]
        for nid, sc in overview_candidates:
            if len(results) >= top_k:
                break
            if nid in nodes_by_id and nid not in seen_ids:
                seen_ids.add(nid)
                results.append(
                    _build_hit_item(
                        graph=graph,
                        index=index,
                        node=nodes_by_id[nid],
                        doc_id=_find_doc_id_for_node(index, nid),
                        rank=len(results) + 1,
                        score=sc,
                        query_text=question,
                        system_used=system_used,
                        edge_view=edge_view,
                        include_evidence=False,
                    )
                )
        follow_ups = [
            "What are the main modules?",
            "How is this codebase structured?",
            "Where are the entry points?",
            "What are the key technologies?",
        ]

    elif decision.intent == "HOTSPOTS":
        sub = decision.sub_intent or "complex"
        system_used = f"GRAPH_HOTSPOTS:{sub}"
        summary, h_items, rule_txt = _hotspot_items(graph, subkind=sub, limit=top_k)
        how_i_read = f"How I read your question: `{sub}` hotspot ranking over {fn_total} function(s)"
        if h_items:
            if sub == "complex":
                lead = h_items[0]
                top_names = ", ".join(
                    f"`{it.get('qualified_name', it.get('name', ''))}` ({it.get('file', '')}:{it.get('start_line', 1)}–{it.get('end_line', 1)}, CCN={it.get('cyclomatic', 1)}, nesting={it.get('max_nesting', 0)})"
                    for it in h_items[:3]
                )
                answer_summary = (
                    f"Based on static AST decision-point metrics across {fn_total} function(s) (ranked by cyclomatic complexity, then nesting depth, then code LOC), "
                    f"the most complex functions are {top_names}. "
                    f"The highest-ranked function (`{lead.get('name', '')}`) is complex due to {lead.get('why_complex', 'multiple decision branches')}."
                )
            else:
                top_names = ", ".join(
                    f"`{it.get('qualified_name', it.get('name', ''))}` ({it.get('file', '')}:{it.get('start_line', 1)})"
                    for it in h_items[:4]
                )
                answer_summary = f"{summary} Top matches: {top_names}."
        else:
            answer_summary = summary
        _add_stmt("EXTRACTED_FACT", f"Counting rule: {rule_txt}", None)
        if sub == "dead_candidates":
            _add_stmt(
                "STATIC_INFERENCE",
                f"Dead-code candidates have no resolved callers found ({len(h_items)} listed; {unresolved_calls} unresolved/dynamic call sites exist repo-wide, so they may be called dynamically).",
                None,
            )
            extra_caveats.append(
                "no resolved callers found (may be called dynamically)."
            )
        elif sub == "untested":
            extra_caveats.append(
                "Static test linkage counts graph TESTS edges only — not runtime code coverage."
            )
        sections = {"hotspot_kind": sub, "counting_rule": rule_txt, "items": h_items}
        for rk, it in enumerate(h_items[:top_k], start=1):
            nid = str(it["node_id"])
            hot_node = nodes_by_id.get(nid)
            score_val = float(
                it.get("cyclomatic")
                or it.get("resolved_callers")
                or it.get("loc")
                or max(1, top_k - rk + 1)
            )
            results.append(
                _build_hit_item(
                    graph=graph,
                    index=index,
                    node=hot_node,
                    doc_id=_find_doc_id_for_node(index, nid),
                    rank=rk,
                    score=score_val,
                    query_text=question,
                    system_used=system_used,
                    edge_view=edge_view,
                    include_evidence=False,
                )
            )
        if h_items:
            lead_nm = str(h_items[0].get("name") or h_items[0].get("qualified_name") or "")
            follow_ups = [
                f"What does {lead_nm} do?",
                f"How does {lead_nm} work?",
                f"What tests cover {lead_nm}?",
                "Which functions are untested?" if sub != "untested" else "Which functions are the most complex?",
            ]
        else:
            follow_ups = generate_example_questions(graph)

    elif decision.intent == "IMPORTS":
        direction = decision.sub_intent or "forward"
        system_used = f"GRAPH_IMPORTS:{direction}"
        f_matches = _resolve_file_matches(graph, target_expr)
        if f_matches:
            target_file = f_matches[0]
            fcard = build_file_card(graph, target=target_file.repo_rel_path)
            how_i_read = (
                f"How I read your question: {'outgoing imports of' if direction == 'forward' else 'importers of'} "
                f"`{target_file.repo_rel_path}`"
            )
            outgoing_int = fcard["internal_imports"]
            outgoing_ext = fcard["external_or_unresolved_imports"]
            incoming = fcard["reverse_importers"]
            if direction == "forward":
                answer_summary = (
                    f"File `{target_file.repo_rel_path}` has {len(outgoing_int)} resolved internal import(s) "
                    f"and {len(outgoing_ext)} external/unresolved import(s)."
                )
            else:
                answer_summary = (
                    f"File `{target_file.repo_rel_path}` is imported by {len(incoming)} internal file/module edge(s)."
                )
            _add_stmt(
                "EXTRACTED_FACT",
                f"Matched file `{target_file.repo_rel_path}` ({target_file.language}, {target_file.loc_code} code LOC).",
                {"file": target_file.repo_rel_path, "start_line": 1, "end_line": max(1, target_file.loc_total)},
            )
            _add_stmt(
                "STATIC_INFERENCE",
                f"Static import counts: {len(outgoing_int)} internal, {len(outgoing_ext)} external/unresolved outgoing; {len(incoming)} incoming importers.",
                {"file": target_file.repo_rel_path, "start_line": 1, "end_line": max(1, target_file.loc_total)},
            )
            sections = {
                "direction": direction,
                "target_file": target_file.repo_rel_path,
                "outgoing_internal": outgoing_int,
                "outgoing_external": outgoing_ext,
                "incoming_importers": incoming,
                "candidate_files": [f.repo_rel_path for f in f_matches[:5]],
            }
            f_fns = sorted(
                (n for n in graph.nodes if n.file_id == target_file.id and n.kind == NodeKind.FUNCTION),
                key=lambda n: (n.start_line, n.id),
            )[:top_k]
            for rk, nd in enumerate(f_fns, start=1):
                results.append(
                    _build_hit_item(
                        graph=graph,
                        index=index,
                        node=nd,
                        doc_id=_find_doc_id_for_node(index, nd.id),
                        rank=rk,
                        score=1.0,
                        query_text=question,
                        system_used=system_used,
                        edge_view=edge_view,
                        include_evidence=False,
                    )
                )
            follow_ups = generate_example_questions(graph)
        else:
            extra_caveats.append(
                f"No indexed file matched `{target_expr}`; falling back to concept search."
            )
            decision = RoutedQuestion(
                intent="CONCEPT",
                sub_intent="",
                target=question,
                matched_rule="IMPORTS:no_file_fallback",
                rules_hash=decision.rules_hash,
            )

    if decision.intent in ("DEFINE", "CALLERS", "CALLEES", "TESTS", "EXPLAIN", "FLOW"):
        allowed = (
            (NodeKind.FUNCTION, NodeKind.CLASS)
            if decision.intent in ("DEFINE", "EXPLAIN", "CALLERS", "FLOW")
            else (NodeKind.FUNCTION,)
        )
        matches, best_tier = _resolve_symbol_matches(
            graph,
            target_expr,
            selected_node_id=eff_selected_id,
            allowed_kinds=allowed,
        )
        file_matches_for_tests = (
            _resolve_file_matches(graph, target_expr)
            if decision.intent == "TESTS"
            else []
        )
        if decision.intent == "TESTS" and file_matches_for_tests and (best_tier >= 4 or not matches):
            system_used = "GRAPH_TESTS"
            matched_file_ids = {f.id for f in file_matches_for_tests}
            matched_file_paths = [f.repo_rel_path for f in file_matches_for_tests[:4]]
            how_i_read = (
                f"How I read your question: tests covering `{target_expr}` across "
                f"{len(file_matches_for_tests)} matching module/file(s)"
            )
            target_node_ids = {
                n.id
                for n in graph.nodes
                if n.file_id in matched_file_ids and n.kind in (NodeKind.FUNCTION, NodeKind.CLASS, NodeKind.MODULE)
            }
            test_edges_raw = [
                e
                for e in sorted(graph.edges, key=lambda x: x.id)
                if (
                    (e.kind == EdgeKind.TESTS and (e.dst in target_node_ids or any(c in target_node_ids for c in e.candidates)))
                    or (
                        e.kind in (EdgeKind.CALLS, EdgeKind.REFERENCES)
                        and e.dst in target_node_ids
                        and e.src in nodes_by_id
                        and nodes_by_id[e.src].is_test
                    )
                    or (
                        e.kind == EdgeKind.IMPORTS
                        and e.dst in matched_file_ids
                        and e.src in nodes_by_id
                        and nodes_by_id[e.src].is_test
                    )
                )
            ]
            # Also include test functions in files matching `test_*<target>*` or calling/testing those modules
            test_edges = [_edge_entry(e, direction="incoming") for e in test_edges_raw]
            seen_test_nids: list[str] = []
            for it in test_edges:
                sid = str(it["src_id"])
                if sid in nodes_by_id and nodes_by_id[sid].kind == NodeKind.FUNCTION and sid not in seen_test_nids:
                    seen_test_nids.append(sid)
            # If test edges target module nodes, also pull test functions in those test files that import/name target
            t_low = target_expr.lower()
            for nd in sorted(graph.nodes, key=lambda n: (n.qualified_name, n.id)):
                if nd.kind != NodeKind.FUNCTION or not nd.is_test or nd.id in seen_test_nids:
                    continue
                nfile = _node_file_path(nd, files_by_id).lower()
                if t_low in (nd.name or "").lower() or t_low in nfile:
                    seen_test_nids.append(nd.id)

            # Sort true `test_*` functions first before test helper utilities like `_build_*` or `_recv`
            seen_test_nids.sort(
                key=lambda nid: (
                    0 if (nodes_by_id[nid].name or "").startswith("test") else 1,
                    _node_file_path(nodes_by_id[nid], files_by_id),
                    nodes_by_id[nid].start_line or 0,
                )
            )
            test_explanations = [
                summarize_test_function(graph, index, nodes_by_id[nid], root_dir=root_dir)
                for nid in seen_test_nids[:8]
                if nid in nodes_by_id
            ]
            if test_explanations:
                top_summaries = " ".join(
                    f"`{te['name']}` ({te['file']}:{te['start_line']}) — {te['explanation']}"
                    for te in test_explanations[:3]
                )
                answer_summary = (
                    f"Found {len(seen_test_nids)} test(s) exercising `{target_expr}` "
                    f"({', '.join(f'`{p}`' for p in matched_file_paths[:3])}; static links only, not runtime coverage). "
                    + top_summaries
                )
            else:
                answer_summary = (
                    f"0 static test links were found targeting `{target_expr}` "
                    f"in {', '.join(f'`{p}`' for p in matched_file_paths[:3])} "
                    f"(static links only, not runtime coverage)."
                )
            _add_stmt(
                "STATIC_INFERENCE",
                f"Matched {len(file_matches_for_tests)} file(s) for `{target_expr}` and discovered {len(seen_test_nids)} linked/matching test function(s). Static links only — not runtime coverage.",
                {"file": matched_file_paths[0], "start_line": 1, "end_line": 1} if matched_file_paths else None,
            )
            extra_caveats.append("Static test links reflect static calls/imports from tests, not runtime coverage.")
            sections = {
                "matched_files": matched_file_paths,
                "test_items": test_edges[:15],
                "test_explanations": test_explanations,
            }
            for rk, nid in enumerate(seen_test_nids[:top_k], start=1):
                results.append(
                    _build_hit_item(
                        graph=graph,
                        index=index,
                        node=nodes_by_id[nid],
                        doc_id=_find_doc_id_for_node(index, nid),
                        rank=rk,
                        score=0.95 - 0.03 * rk,
                        query_text=question,
                        system_used=system_used,
                        edge_view=edge_view,
                        include_evidence=True,
                    )
                )
            follow_ups = [f"Who imports {matched_file_paths[0]}?"] if matched_file_paths else []
            if seen_test_nids and seen_test_nids[0] in nodes_by_id:
                follow_ups.append(f"What does {nodes_by_id[seen_test_nids[0]].name} do?")
            follow_ups.extend(generate_example_questions(graph))
            follow_ups = list(dict.fromkeys(follow_ups))[:4]

        elif not matches:
            extra_caveats.append(f"No indexed symbol named `{target_expr}` was found.")
            decision = RoutedQuestion(
                intent="CONCEPT",
                sub_intent="",
                target=question,
                matched_rule=f"{decision.intent}:no_symbol_fallback",
                rules_hash=decision.rules_hash,
            )
        else:
            primary = matches[0]
            selected_symbol_meta = _symbol_summary(primary, files_by_id)
            disambiguation = _disambiguation_payload(
                matches,
                best_tier,
                target_expr,
                files_by_id,
                selected_node_id=eff_selected_id,
            )
            if disambiguation:
                answer_summary = disambiguation["prompt"]
                how_i_read = f"How I read your question: choosing the intended definition of `{target_expr}`."
                selected_symbol_meta = None
                _add_stmt("STATIC_INFERENCE", answer_summary)
                return {
                    "query": question,
                    "intent": decision.intent,
                    "sub_intent": decision.sub_intent,
                    "matched_rule": decision.matched_rule,
                    "rules_hash": decision.rules_hash,
                    "how_i_read_it": how_i_read,
                    "can_search_instead": True,
                    "system_used": system_used,
                    "edge_view": edge_view,
                    "disclaimer": DISCLAIMER_TEXT,
                    "plain_labels": PLAIN_LABELS,
                    "answer_summary": answer_summary,
                    "structured_fields": [],
                    "answer_statements": statements,
                    "disambiguation": disambiguation,
                    "selected_symbol": None,
                    "session_symbol": None,
                    "sections": {},
                    "results": [],
                    "caveats": [],
                    "follow_up_chips": [],
                    "wall_ms": round((time.perf_counter() - t0) * 1000, 2),
                }
            p_file = _node_file_path(primary, files_by_id)
            p_loc_lbl = f"{p_file}:{primary.start_line}" if p_file else f"line {primary.start_line}"
            fn_exp = (
                explain_function_implementation(graph, index, primary, root_dir=root_dir)
                if primary.kind == NodeKind.FUNCTION
                else None
            )

            if decision.intent == "DEFINE":
                system_used = "GRAPH_DEFINE"
                how_i_read = f"How I read your question: definition lookup and source explanation for `{primary.name or target_expr}` ({p_loc_lbl})"
                sig_txt = f" (`{primary.signature}`)" if primary.signature else ""
                if fn_exp is not None:
                    def_parts = [
                        f"`{primary.qualified_name}` is a {primary.language} {primary.kind.value}{sig_txt} defined in `{p_file}` (lines {primary.start_line}–{primary.end_line}).",
                    ]
                    if (primary.docstring or "").strip():
                        def_parts.append(f"Purpose: {(primary.docstring or '').strip().splitlines()[0].rstrip('.')}.")
                    flow_steps = [s for s in fn_exp["processing_steps"] if not (fn_exp["output"] and s.startswith("Returns "))]
                    if flow_steps:
                        def_parts.append("Internally, it " + "; ".join(s[0].lower() + s[1:] for s in flow_steps[:3]) + ".")
                    if fn_exp["output"]:
                        def_parts.append(fn_exp["output"].rstrip(".") + ".")
                    if fn_exp["direct_callers"]:
                        def_parts.append(
                            f"Called by {', '.join(f'`{c}`' for c in fn_exp['direct_callers'][:4])}"
                            + (f" (+{len(fn_exp['direct_callers']) - 4} more)." if len(fn_exp["direct_callers"]) > 4 else ".")
                        )
                else:
                    doc_s = (primary.docstring or "").strip().splitlines()[0].rstrip(".") if (primary.docstring or "").strip() else ""
                    def_parts = [
                        f"`{primary.qualified_name}` is a {primary.language} {primary.kind.value}{sig_txt} defined in `{p_file}` (lines {primary.start_line}–{primary.end_line})."
                    ]
                    if doc_s:
                        def_parts.append(f"Purpose: {doc_s}.")
                if len(matches) > 1:
                    def_parts.append(f"({len(matches) - 1} other symbol(s) share this name — see Evidences.)")
                answer_summary = " ".join(def_parts)
                for rk, m_nd in enumerate(matches[:top_k], start=1):
                    mf = _node_file_path(m_nd, files_by_id)
                    _add_stmt(
                        "EXTRACTED_FACT",
                        f"{m_nd.kind.value.title()} `{m_nd.qualified_name}` is defined at {mf}:{m_nd.start_line}-{m_nd.end_line}.",
                        {"file": mf, "start_line": m_nd.start_line, "end_line": m_nd.end_line},
                    )
                    results.append(
                        _build_hit_item(
                            graph=graph,
                            index=index,
                            node=m_nd,
                            doc_id=_find_doc_id_for_node(index, m_nd.id),
                            rank=rk,
                            score=float(max(0.1, 1.0 - 0.1 * best_tier - 0.01 * rk)),
                            query_text=question,
                            system_used=system_used,
                            edge_view=edge_view,
                            include_evidence=False,
                        )
                    )
                sections = {
                    "matches": [_symbol_summary(m, files_by_id) for m in matches[:top_k]],
                    "explanation": fn_exp,
                }

            elif decision.intent in ("CALLERS", "CALLEES"):
                is_callers = decision.intent == "CALLERS"
                system_used = f"GRAPH_{decision.intent}"
                how_i_read = (
                    f"How I read your question: {'direct & indirect callers' if is_callers else 'project, external, built-in & unresolved calls'} of "
                    f"`{primary.name or primary.qualified_name}` ({p_loc_lbl})"
                )
                resolved_raw: list[EdgeRecord] = []
                possible_raw: list[EdgeRecord] = []
                unresolved_raw: list[EdgeRecord] = []
                for e in graph.edges:
                    if e.kind not in (EdgeKind.CALLS, EdgeKind.REFERENCES):
                        continue
                    if is_callers:
                        if e.status == EdgeStatus.RESOLVED and e.dst == primary.id:
                            resolved_raw.append(e)
                        elif (
                            e.status == EdgeStatus.AMBIGUOUS
                            and e.candidate_count <= 3
                            and primary.id in e.candidates
                        ):
                            possible_raw.append(e)
                    else:
                        if e.src != primary.id:
                            continue
                        if e.status == EdgeStatus.RESOLVED and e.dst:
                            resolved_raw.append(e)
                        elif e.status == EdgeStatus.AMBIGUOUS and e.candidate_count <= 3:
                            possible_raw.append(e)
                        elif e.status in (EdgeStatus.UNRESOLVED, EdgeStatus.DYNAMIC):
                            unresolved_raw.append(e)

                direction_word = "incoming" if is_callers else "outgoing"
                resolved_edges: list[dict[str, Any]] = []
                for e in sorted(resolved_raw, key=lambda x: (x.kind.value, x.id)):
                    ent = _edge_entry(e, direction=direction_word)
                    ent["call_site_snippet"] = read_line_context(
                        graph, ent["call_site_file"], ent["call_site_line"], root_dir=root_dir
                    )
                    resolved_edges.append(ent)
                possible_edges = [
                    _edge_entry(e, direction=direction_word)
                    for e in sorted(possible_raw, key=lambda x: (x.kind.value, x.id))
                ]
                unresolved_local = len(unresolved_raw)

                flow_info = build_execution_flow(graph, primary)
                if is_callers:
                    impl_callers = [
                        it for it in resolved_edges
                        if not (it["src_id"] in nodes_by_id and nodes_by_id[it["src_id"]].is_test)
                    ]
                    test_callers = [
                        it for it in resolved_edges
                        if (it["src_id"] in nodes_by_id and nodes_by_id[it["src_id"]].is_test)
                    ]
                    indirect_callers = flow_info["indirect_callers"]
                    if resolved_edges:
                        lead_it = (impl_callers or resolved_edges)[0]
                        unique_impl = {it["src_id"] for it in impl_callers}
                        unique_tests = {it["src_id"] for it in test_callers}
                        unique_labels = list(dict.fromkeys(it["src_label"] for it in (impl_callers or resolved_edges)))
                        snip = f" (`{lead_it['call_site_snippet']}`)" if lead_it.get("call_site_snippet") else ""
                        top_list = ", ".join(f"`{label}`" for label in unique_labels[:4])
                        parts = [
                            f"`{primary.qualified_name}` (`{p_file}:{primary.start_line}`) has {len(unique_impl) + len(unique_tests)} direct resolved caller(s) "
                            f"({len(unique_impl)} implementation, {len(unique_tests)} test), across {len(resolved_edges)} call site(s): {top_list}."
                        ]
                        if lead_it.get("call_site_snippet"):
                            parts.append(f"For example, `{lead_it['src_label']}` calls it at line {lead_it.get('call_site_line') or 1}{snip}.")
                        if indirect_callers:
                            ind_names = ", ".join(f"`{ic['name']}` (via `{ic['via']}`)" for ic in indirect_callers[:3])
                            parts.append(f"Indirect 2-hop callers include {ind_names}.")
                        answer_summary = " ".join(parts)
                    elif possible_edges:
                        answer_summary = (
                            f"`{primary.qualified_name}` has no uniquely resolved direct callers, "
                            f"but {len(possible_edges)} ambiguous candidate call site(s) exist."
                        )
                    else:
                        answer_summary = (
                            f"No direct static callers were resolved for `{primary.qualified_name}` (`{p_file}:{primary.start_line}`). "
                            "It may be an entry point, callback, or invoked dynamically."
                        )
                    sections = {
                        "direction": "incoming",
                        "resolved_items": resolved_edges,
                        "possible_items": possible_edges,
                        "indirect_items": indirect_callers,
                        "execution_flow": flow_info,
                        "unresolved_repo_call_sites": unresolved_calls,
                        "unresolved_symbol_call_sites": 0,
                    }
                else:
                    cg = fn_exp["call_groups"] if fn_exp else {
                        "project_calls": [], "ambiguous_calls": [], "external_calls": [],
                        "builtin_calls": [], "method_or_other_calls": [], "unresolved_calls": [],
                    }
                    proj_names = ", ".join(f"`{c['qualified_name']}`" for c in cg["project_calls"][:5])
                    ext_names = ", ".join(f"`{c}`" for c in cg["external_calls"][:5])
                    blt_names = ", ".join(f"`{c}`" for c in (cg["builtin_calls"] + cg["method_or_other_calls"])[:5])
                    unres_names = ", ".join(f"`{u['target']}`" for u in cg["unresolved_calls"][:4])
                    parts = []
                    if cg["project_calls"]:
                        parts.append(
                            f"`{primary.qualified_name}` (`{p_file}:{primary.start_line}`) calls {len(cg['project_calls'])} project-defined function(s): {proj_names}."
                        )
                    else:
                        parts.append(
                            f"Based on the statically resolved call graph, `{primary.qualified_name}` (`{p_file}:{primary.start_line}`) calls no other project-defined functions."
                        )
                    if ext_names:
                        parts.append(f"External/library calls: {ext_names}.")
                    if blt_names:
                        parts.append(f"Built-in/local operations: {blt_names}.")
                    if cg["unresolved_calls"]:
                        parts.append(f"Unresolved/dynamic call targets ({len(cg['unresolved_calls'])}): {unres_names}.")
                    elif possible_edges:
                        parts.append(f"Also found {len(possible_edges)} ambiguous candidate call(s).")
                    answer_summary = " ".join(parts)
                    sections = {
                        "direction": "outgoing",
                        "resolved_items": resolved_edges,
                        "possible_items": possible_edges,
                        "call_groups": cg,
                        "execution_flow": flow_info,
                        "unresolved_repo_call_sites": unresolved_calls,
                        "unresolved_symbol_call_sites": unresolved_local,
                    }

                rel_word = "caller(s)" if is_callers else "callee(s)"
                _add_stmt(
                    "EXTRACTED_FACT",
                    f"Target `{primary.qualified_name}` is defined at {p_file}:{primary.start_line}-{primary.end_line}.",
                    {"file": p_file, "start_line": primary.start_line, "end_line": primary.end_line},
                )
                _add_stmt(
                    "STATIC_INFERENCE",
                    f"Found {len(resolved_edges)} resolved {rel_word} and {len(possible_edges)} possible ambiguous {rel_word}.",
                    None,
                )
                if unresolved_calls > 0 or unresolved_local > 0:
                    caveat_msg = (
                        f"{unresolved_calls} unresolved/dynamic call site(s) exist in the repository"
                        + (
                            f" ({unresolved_local} directly inside `{primary.name}`)"
                            if not is_callers and unresolved_local
                            else ""
                        )
                        + "; static caller/callee lists may be incomplete."
                    )
                    _add_stmt("STATIC_INFERENCE", caveat_msg, None)
                    extra_caveats.append(caveat_msg)

                neighbor_ids: list[str] = [primary.id]
                for item in resolved_edges + possible_edges:
                    nid = str(item["src_id"] if is_callers else (item["dst_id"] or ""))
                    if nid and nid in nodes_by_id and nid not in neighbor_ids:
                        neighbor_ids.append(nid)
                for rk, nid in enumerate(neighbor_ids[:top_k], start=1):
                    nd = nodes_by_id[nid]
                    results.append(
                        _build_hit_item(
                            graph=graph,
                            index=index,
                            node=nd,
                            doc_id=_find_doc_id_for_node(index, nid),
                            rank=rk,
                            score=1.0 if nid == primary.id else 0.75,
                            query_text=question,
                            system_used=system_used,
                            edge_view=edge_view,
                            include_evidence=(nid != primary.id),
                        )
                    )

            elif decision.intent == "TESTS":
                system_used = "GRAPH_TESTS"
                how_i_read = f"How I read your question: static test linkage & behavior analysis for `{primary.name or primary.qualified_name}` ({p_loc_lbl})"
                test_edges = [
                    _edge_entry(e, direction="incoming")
                    for e in sorted(graph.edges, key=lambda x: x.id)
                    if e.kind == EdgeKind.TESTS and e.status == EdgeStatus.RESOLVED and e.dst == primary.id
                ]
                # Follow resolved call paths to tests as well as explicit TESTS edges.
                linked_tests = _linked_test_paths(graph, primary.id)
                seen_t_src = {str(it["src_id"]) for it in test_edges if it["src_id"]}
                seen_t_src.update(str(it["node_id"]) for it in linked_tests)
                test_explanations = [
                    summarize_test_function(graph, index, nodes_by_id[sid], root_dir=root_dir)
                    for sid in sorted(seen_t_src, key=lambda nid: (nodes_by_id[nid].qualified_name, nid))[:8]
                    if sid in nodes_by_id and nodes_by_id[sid].kind == NodeKind.FUNCTION
                ]
                if test_explanations:
                    t_briefs = " ".join(
                        f"`{te['name']}` ({te['file']}:{te['start_line']}) — {te['explanation']}"
                        for te in test_explanations[:3]
                    )
                    indirect = [
                        item for item in linked_tests if item["hops"] > 1
                    ]
                    indirect_note = (
                        " Indirect call paths include "
                        + ", ".join(" → ".join(item["path"]) for item in indirect[:3]) + "."
                        if indirect else ""
                    )
                    answer_summary = (
                        f"{len(seen_t_src)} static test link(s) reference `{primary.qualified_name}` "
                        f"(static links only, not runtime coverage). {t_briefs}{indirect_note}"
                    )
                else:
                    answer_summary = (
                        f"{len(test_edges)} static test link(s) reference `{primary.qualified_name}` "
                        f"(static links only, not runtime coverage)."
                    )
                _add_stmt(
                    "STATIC_INFERENCE",
                    f"Detected {len(seen_t_src)} statically linked test function(s) targeting `{primary.qualified_name}`. Static links only — not runtime coverage.",
                    {"file": p_file, "start_line": primary.start_line, "end_line": primary.end_line},
                )
                extra_caveats.append("Static test links reflect static calls/imports from tests, not runtime coverage.")
                sections = {"test_items": test_edges, "test_explanations": test_explanations,
                            "resolved_test_paths": linked_tests}
                test_node_ids = sorted(seen_t_src, key=lambda nid: (nodes_by_id[nid].qualified_name, nid))
                for rk, nid in enumerate(([primary.id] + test_node_ids)[:top_k], start=1):
                    results.append(
                        _build_hit_item(
                            graph=graph,
                            index=index,
                            node=nodes_by_id[nid],
                            doc_id=_find_doc_id_for_node(index, nid),
                            rank=rk,
                            score=1.0 if nid == primary.id else 0.85,
                            query_text=question,
                            system_used=system_used,
                            edge_view=edge_view,
                            include_evidence=(nid != primary.id),
                        )
                    )

            elif decision.intent in ("EXPLAIN", "FLOW"):
                is_flow = decision.intent == "FLOW"
                system_used = "GRAPH_FLOW" if is_flow else "GRAPH_EXPLAIN"
                how_i_read = (
                    f"How I read your question: execution flow trace & implementation explanation for `{primary.name or primary.qualified_name}` ({p_loc_lbl})"
                    if is_flow
                    else f"How I read your question: AST & source explanation of `{primary.name or primary.qualified_name}` ({p_loc_lbl})"
                )
                flow_info = build_execution_flow(graph, primary)
                if primary.kind == NodeKind.FUNCTION:
                    fcard = build_function_card(graph, target=primary.id)
                    doc_raw = (primary.docstring or "").strip()
                    doc_text = doc_raw or "No docstring present in source."
                    exp_data = fn_exp or explain_function_implementation(graph, index, primary, root_dir=root_dir)
                    if is_flow:
                        up_chain = flow_info.get("upstream_chain") or []
                        de_items = flow_info.get("direct_callees") or []
                        h2_items = flow_info.get("second_hop_callees") or []
                        flow_bits = [exp_data["prose"]]
                        if up_chain:
                            chain_str = " → ".join(f"`{u['name']}`" for u in up_chain) + f" → `{primary.name}`"
                            flow_bits.append(
                                f"Upstream execution path starts at `{up_chain[0]['name']}` (`{up_chain[0]['file']}:{up_chain[0]['start_line']}`): {chain_str}."
                            )
                        else:
                            flow_bits.append("No resolved upstream caller chain exists in the static call graph beyond this symbol.")
                        if de_items:
                            de_names = ", ".join(f"`{d['name']}`" for d in de_items[:4])
                            h2_names = ", ".join(f"`{h['name']}`" for h in h2_items[:3])
                            nxt = f", continuing downstream into {h2_names}" if h2_names else ""
                            flow_bits.append(f"Downstream, control flows from `{primary.name}` into {de_names}{nxt}.")
                        else:
                            blts = (exp_data["call_groups"]["external_calls"] + exp_data["call_groups"]["builtin_calls"])[:4]
                            if blts:
                                flow_bits.append(
                                    f"`{primary.name}` is a leaf in the project call graph (no resolved project callees; uses {', '.join(f'`{b}`' for b in blts)} and returns its result directly to the caller)."
                                )
                            else:
                                flow_bits.append(f"`{primary.name}` has no resolved downstream project calls.")
                        answer_summary = " ".join(flow_bits)
                    else:
                        answer_summary = exp_data["prose"]
                    if not doc_raw and "no docstring present" not in answer_summary.lower():
                        answer_summary += " (No docstring present in source; explanation derived directly from AST and source lines.)"
                    for fct in fcard["facts"]:
                        _add_stmt(fct["label"], fct["text"], fct.get("source_ref"))
                    if not doc_raw:
                        _add_stmt(
                            "EXTRACTED_FACT",
                            "No docstring present in source; explanation derived from parsed AST control-flow and calls.",
                            {"file": p_file, "start_line": primary.start_line, "end_line": primary.end_line},
                        )
                    sections = {
                        "card": fcard,
                        "docstring": doc_text,
                        "has_docstring": bool(doc_raw),
                        "explanation": exp_data,
                        "execution_flow": flow_info,
                    }
                else:
                    doc_raw = (primary.docstring or "").strip()
                    children = [
                        _symbol_summary(nodes_by_id[e.dst], files_by_id)
                        for e in sorted(graph.edges, key=lambda x: x.id)
                        if e.kind == EdgeKind.CONTAINS and e.src == primary.id and e.dst in nodes_by_id
                    ]
                    member_names = ", ".join(f"`{m['name']}`" for m in children[:5])
                    answer_summary = (
                        f"{primary.kind.value.title()} `{primary.qualified_name}` at `{p_file}:{primary.start_line}-{primary.end_line}` "
                        + (f"— {doc_raw.splitlines()[0].rstrip('.')}. " if doc_raw else "")
                        + f"Contains {len(children)} indexed member(s)"
                        + (f": {member_names}." if member_names else ".")
                    )
                    _add_stmt(
                        "EXTRACTED_FACT",
                        answer_summary,
                        {"file": p_file, "start_line": primary.start_line, "end_line": primary.end_line},
                    )
                    sections = {
                        "docstring": doc_raw or "No docstring present in source.",
                        "has_docstring": bool(doc_raw),
                        "members": children,
                        "execution_flow": flow_info,
                    }

                results.append(
                    _build_hit_item(
                        graph=graph,
                        index=index,
                        node=primary,
                        doc_id=_find_doc_id_for_node(index, primary.id),
                        rank=1,
                        score=1.0,
                        query_text=question,
                        system_used=system_used,
                        edge_view=edge_view,
                        include_evidence=False,
                    )
                )

            if not follow_ups:
                follow_ups = _followups_for_symbol(primary, intent=decision.intent, graph=graph)

    if decision.intent == "CONCEPT":
        import re as _re_ft

        ft_match = (
            _re_ft.search(
                r"\b(yaml|yml|json|toml|markdown|md|python|py|javascript|js|typescript|ts|java|go|cpp|c|sql|html|css|dockerfile|makefile)\s+files?\b",
                question.lower(),
            )
            if not search_instead
            else None
        )
        lang_q_match = (
            _re_ft.search(
                r"\b(?:how\s+many\s+lang\w*|what\s+lang\w*|which\s+lang\w*|supported\s+lang\w*)\b",
                question.lower(),
            )
            if not search_instead
            else None
        )
        scale_q_match = (
            _re_ft.search(
                r"\b(?:how\s+many\s+(?:files|functions|classes)|project\s+overview|what\s+does\s+this\s+project\s+do)\b",
                question.lower(),
            )
            if not search_instead
            else None
        )
        req_sys = system.strip().upper()
        learned_contrib_by_doc: dict[str, dict[str, float]] = {}
        learned_hash: str | None = None
        learned_name: str | None = None
        if req_sys == "AUTO":
            eff_sys = "B7" if (ranker_model is not None and db_path is not None) else "B3"
        else:
            eff_sys = req_sys

        cand_k = max(top_k * 5, 30)
        hits_tuples: list[tuple[str, float]] = []
        if eff_sys in ("B6", "B7", "B6A", "B7A", "B6D", "B8") and ranker_model is not None and db_path is not None:
            from repolens.rank.cv import score_repo_queries_with_ranker

            scored = score_repo_queries_with_ranker(
                db_path,
                ranker_model,
                [("q_ask", question)],
                edge_view=edge_view,
                top_k=cand_k,
                explain=True,
            )
            learned_hash = ranker_model.model_hash()
            learned_name = ranker_model.learner
            system_used = eff_sys
            for item in (scored[0]["hits"] if scored else []):
                did = str(item["doc_id"])
                hits_tuples.append((did, float(item["score"])))
                if isinstance(item.get("explain"), dict):
                    learned_contrib_by_doc[did] = item["explain"]
        else:
            if eff_sys in ("B6", "B7", "B6A", "B7A", "B6D", "B8"):
                extra_caveats.append(
                    f"Trained model not configured for {eff_sys}; using B3 (graph-boosted BM25F) instead."
                )
                eff_sys = "B3"
            if eff_sys == "B5" and dense_index is None:
                extra_caveats.append(
                    "Dense retrieval (B5) requires optional `[dense]` + local model cache; using B3 instead."
                )
                eff_sys = "B3"
            if eff_sys not in ("B0", "B1", "B2", "B3", "B4", "B4A", "B5"):
                eff_sys = "B3"
            system_used = eff_sys
            raw_hits, _ = run_system_query(
                eff_sys,
                index,
                adj,
                "q_ask",
                question,
                top_k=cand_k,
                dense_index=dense_index,
            )
            hits_tuples = [(h.doc_id, float(h.score)) for h in raw_hits]

        hits_tuples = _rerank_concept_hits(question, hits_tuples, index, top_k=top_k)

        how_i_read = (
            f"How I read your question: concept search over {fn_total} function(s) "
            f"using `{system_used}` on `{edge_view}` edge view"
        )
        b2_raw_once, _ = index.score_b2_bm25f(question)
        b2_seeds_once = [
            (index.docs[i].doc_id, float(sc))
            for i, sc in sorted(
                ((i, sc) for i, sc in b2_raw_once.items() if sc > 0.0),
                key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
            )[:10]
        ]
        for rk, (did, sc) in enumerate(hits_tuples, start=1):
            d_i = index.doc_idx_by_external.get(did)
            if d_i is None:
                continue
            d_obj = index.docs[d_i]
            concept_node = nodes_by_id.get(d_obj.node_id)
            results.append(
                _build_hit_item(
                    graph=graph,
                    index=index,
                    node=concept_node,
                    doc_id=did,
                    rank=rk,
                    score=sc,
                    query_text=question,
                    system_used=system_used,
                    edge_view=edge_view,
                    include_evidence=True,
                    model_hash=learned_hash,
                    feature_contributions=learned_contrib_by_doc.get(did),
                    learner_name=learned_name,
                    b2_seeds_override=b2_seeds_once,
                )
            )

        if lang_q_match:
            lang_counts = Counter(f.language for f in graph.files if f.language and f.language != "unknown")
            top_langs = ", ".join(f"`{lg}` ({cnt})" for lg, cnt in lang_counts.most_common(12))
            answer_summary = (
                f"This repository contains {len(lang_counts)} file language(s)/format(s) across {len(graph.files)} files: {top_langs}. "
                "RepoLens supports Tier-1 AST & call resolution for Python, JavaScript, TypeScript, Java, Go, C, and C++."
            )
            _add_stmt(
                "EXTRACTED_FACT",
                f"Indexed {len(graph.files)} files across {len(lang_counts)} language(s): {top_langs}.",
                None,
            )
        elif scale_q_match:
            lang_counts = Counter(f.language for f in graph.files if f.language and f.language != "unknown")
            top_langs = ", ".join(f"`{lg}` ({cnt})" for lg, cnt in lang_counts.most_common(6))
            cls_cnt = sum(1 for n in graph.nodes if n.kind == NodeKind.CLASS)
            answer_summary = (
                f"Repository `{graph.snapshot.root_name}` has {len(graph.files)} files, {fn_total} functions, "
                f"and {cls_cnt} classes. Primary languages: {top_langs}."
            )
            _add_stmt(
                "EXTRACTED_FACT",
                answer_summary,
                None,
            )
        elif ft_match:
            ext_tok = ft_match.group(1)
            ext_aliases = {
                "yaml": (".yaml", ".yml", "yaml"),
                "yml": (".yaml", ".yml", "yaml"),
                "json": (".json", "json"),
                "toml": (".toml", "toml"),
                "md": (".md", "markdown"),
                "markdown": (".md", "markdown"),
                "py": (".py", "python"),
                "python": (".py", "python"),
                "js": (".js", ".jsx", "javascript"),
                "javascript": (".js", ".jsx", "javascript"),
                "ts": (".ts", ".tsx", "typescript"),
                "typescript": (".ts", ".tsx", "typescript"),
                "java": (".java", "java"),
                "go": (".go", "go"),
                "c": (".c", ".h", "c"),
                "cpp": (".cpp", ".hpp", ".cc", "cpp"),
                "sql": (".sql", "sql"),
                "html": (".html", "html"),
                "css": (".css", "css"),
                "dockerfile": ("dockerfile",),
                "makefile": ("makefile",),
            }.get(ext_tok, (f".{ext_tok}", ext_tok))
            matched_files = [
                f
                for f in sorted(graph.files, key=lambda x: x.repo_rel_path)
                if f.language.lower() in ext_aliases
                or any(f.repo_rel_path.lower().endswith(a) for a in ext_aliases if a.startswith("."))
                or f.repo_rel_path.lower().rsplit("/", 1)[-1] in ext_aliases
            ]
            if matched_files:
                dir_counts = Counter(
                    (f.repo_rel_path.rsplit("/", 1)[0] if "/" in f.repo_rel_path else "(root)")
                    for f in matched_files
                )
                top_dirs = ", ".join(f"`{d}` ({c})" for d, c in dir_counts.most_common(6))
                sample_paths = ", ".join(f"`{f.repo_rel_path}`" for f in matched_files[:5])
                answer_summary = (
                    f"Found {len(matched_files)} `{ext_tok}` file(s) in this repository, primarily in {top_dirs}. "
                    f"Examples: {sample_paths}."
                )
                _add_stmt(
                    "EXTRACTED_FACT",
                    f"Repository contains {len(matched_files)} `{ext_tok}` file(s) distributed across {len(dir_counts)} folder(s): {top_dirs}.",
                    {"file": matched_files[0].repo_rel_path, "start_line": 1, "end_line": 1},
                )
                if results:
                    answer_summary += (
                        f" Related code loader/handler: `{results[0]['qualified_name']}` "
                        f"in {results[0]['file']}:{results[0]['start_line']}-{results[0]['end_line']}."
                    )
            elif results:
                top = results[0]
                answer_summary = (
                    f"Top static match via `{system_used}` is `{top['qualified_name']}` "
                    f"in {top['file']}:{top['start_line']}-{top['end_line']} "
                    f"({len(results)} result(s) shown)."
                )
        elif results:
            top_hit = results[0]
            top_nd = nodes_by_id.get(str(top_hit["node_id"]))
            # Check if query actually relates to anything in the top results (avoid bogus answers on off-topic/missing queries)
            q_stop = {
                "what", "where", "when", "which", "who", "how", "does", "do", "is", "are", "the", "a", "an",
                "in", "on", "of", "for", "to", "with", "this", "that", "here", "code", "file", "files",
                "function", "functions", "implemented", "defined", "located", "work", "works", "used",
                "handle", "handled", "handles", "handling", "responsible", "responsibility",
                "manage", "managed", "manages", "managing", "purpose", "role",
            }
            q_meaningful = [
                t.lower()
                for t in split_code_identifier(question)
                if len(t) >= 3 and t.lower() not in q_stop
            ]
            top_haystack = " ".join(
                [
                    str(r.get("qualified_name", "")) + " " + str(r.get("file", "")) + " " + str(r.get("signature", ""))
                    for r in results[:3]
                ]
            ).lower()
            if top_nd and top_nd.docstring:
                top_haystack += " " + top_nd.docstring.lower()
            matched_terms = [t for t in q_meaningful if t in top_haystack]
            is_weak_missing = (
                decision.matched_rule.endswith(":no_symbol_fallback")
                and q_meaningful
                and len(matched_terms) == 0
            ) or (len(q_meaningful) >= 2 and len(matched_terms) == 0 and float(top_hit.get("score", 0.0)) < 1.5)

            if is_weak_missing:
                all_fn_names = sorted({n.name for n in graph.nodes if n.kind == NodeKind.FUNCTION and n.name})
                close: list[str] = []
                for term in q_meaningful[:3]:
                    close.extend(difflib.get_close_matches(term, all_fn_names, n=2, cutoff=0.55))
                if not close:
                    close = [n.name for n in graph.nodes if n.kind == NodeKind.FUNCTION and any(t in n.name.lower() for t in q_meaningful)][:3]
                answer_summary = (
                    f"Not found: no symbol, feature, or implementation matching `{' '.join(q_meaningful) or question}` "
                    f"was found in `{graph.snapshot.root_name}`."
                )
                results = []
                follow_ups = [f"Where is {nm} defined?" for nm in list(dict.fromkeys(close))[:3]] + generate_example_questions(graph)[:3]
                _add_stmt("EXTRACTED_FACT", answer_summary, None)
            else:
                top_exp = (
                    explain_function_implementation(graph, index, top_nd, root_dir=root_dir)
                    if (top_nd is not None and top_nd.kind == NodeKind.FUNCTION)
                    else None
                )
                top_flow = (
                    build_execution_flow(graph, top_nd)
                    if (top_nd is not None and top_nd.kind == NodeKind.FUNCTION)
                    else None
                )
                parts = []
                if top_exp is not None:
                    parts.append(top_exp["prose"])
                else:
                    doc_first = (
                        (top_nd.docstring or "").strip().splitlines()[0].rstrip(".")
                        if (top_nd and (top_nd.docstring or "").strip())
                        else ""
                    )
                    parts.append(
                        f"In this codebase, this is primarily handled by `{top_hit['qualified_name']}` (`{top_hit['file']}:{top_hit['start_line']}`)"
                        + (f": {doc_first}." if doc_first else f" ({top_hit.get('signature') or (top_nd.kind.value if top_nd else 'function')}).")
                    )
                if len(results) > 1:
                    same_area = [
                        f"`{r['name']}` (`{r['file']}:{r['start_line']}`)"
                        for r in results[1:4]
                    ]
                    parts.append(
                        f"Related workflow/search matches (not direct call edges): {', '.join(same_area)}."
                    )
                answer_summary = " ".join(parts)
                sections = {
                    **sections,
                    "explanation": top_exp,
                    "execution_flow": top_flow,
                    "relationships": {
                        "direct_callers": (top_flow or {}).get("direct_callers", []),
                        "indirect_callers": (top_flow or {}).get("indirect_callers", []),
                        "direct_callees": (top_flow or {}).get("direct_callees", []),
                        "related_workflow_functions": [
                            {
                                "name": r.get("name"),
                                "qualified_name": r.get("qualified_name"),
                                "file": r.get("file"),
                                "start_line": r.get("start_line"),
                                "relation": "concept_search_match",
                            }
                            for r in results[1:5]
                        ],
                    },
                }
                _add_stmt(
                    "ML_PREDICTION" if learned_hash else "EXTRACTED_FACT",
                    f"Primary evidence: `{top_hit['qualified_name']}` in `{top_hit['file']}:{top_hit['start_line']}-{top_hit['end_line']}`.",
                    {
                        "file": top_hit["file"],
                        "start_line": top_hit["start_line"],
                        "end_line": top_hit["end_line"],
                    },
                )
                top_ev = top_hit.get("evidence") or {}
                if top_ev.get("path_tier") == "resolved":
                    _add_stmt(
                        "STATIC_INFERENCE",
                        f"Evidence path (tier=resolved, {len(top_ev.get('selected_path', []))} edge(s)) links top lexical seeds to `{top_hit['qualified_name']}`.",
                        None,
                    )
                elif top_ev.get("no_resolved_path"):
                    _add_stmt(
                        "STATIC_INFERENCE",
                        f"No resolved <=3-hop path found from top BM25F seeds to `{top_hit['qualified_name']}`; ranking relies on lexical/code match.",
                        None,
                    )
                follow_ups = _followups_for_symbol(
                    nodes_by_id.get(str(top_hit["node_id"])), intent="CONCEPT", graph=graph
                )
        else:
            q_stop2 = {
                "what", "where", "when", "which", "who", "how", "does", "do", "is", "are", "the", "a", "an",
                "in", "on", "of", "for", "to", "with", "this", "that", "here", "code", "file", "files",
                "function", "functions", "implemented", "defined", "located", "work", "works", "used",
                "handle", "handled", "handles", "handling", "responsible", "responsibility",
                "manage", "managed", "manages", "managing", "purpose", "role",
            }
            q_m2 = [t.lower() for t in split_code_identifier(question) if len(t) >= 3 and t.lower() not in q_stop2]
            all_fn_names = sorted({n.name for n in graph.nodes if n.kind == NodeKind.FUNCTION and n.name})
            close = []
            for term in q_m2[:3]:
                # Suggestions are optional. Bound fuzzy matching to names with
                # a plausible shared prefix/suffix before invoking difflib.
                name_candidates = (name for name in all_fn_names if
                              name.lower().startswith(term[:3]) or name.lower().endswith(term[-3:]))
                shortlist = heapq.nsmallest(512, name_candidates, key=lambda name: (abs(len(name) - len(term)), name))
                close.extend(difflib.get_close_matches(term, shortlist, n=2, cutoff=0.45))
            answer_summary = (
                f"Not found: no symbol, feature, or implementation matching `{' '.join(q_m2) or question}` "
                f"was found in `{graph.snapshot.root_name}`."
            )
            _add_stmt("EXTRACTED_FACT", answer_summary, None)
            follow_ups = [f"Where is {nm} defined?" for nm in list(dict.fromkeys(close))[:3]] + generate_example_questions(graph)[:3]

    if decision.sub_intent == "ranking" and selected_symbol_meta:
        selected_id = str(selected_symbol_meta.get("node_id") or "")
        selected_node = nodes_by_id.get(selected_id)
        if selected_node is not None:
            evidence_rows = _ranking_source_evidence(graph, index, selected_node, root_dir)
            if evidence_rows:
                sections["ranking_source"] = evidence_rows
                source_lines = "\n".join(r["text"] for r in evidence_rows)
                observations = []
                if re.search(r"(?i)rrf.*\+=", source_lines) and "/" in source_lines:
                    observations.append("It adds reciprocal-rank contributions to a score map.")
                if re.search(r"(?i)(?:\bsorted\s*\(|\.sort\s*\()", source_lines):
                    observations.append("It orders candidates using the computed ranking keys.")
                excerpts = " ".join(
                    f"`{r['file']}:{r['line']}`: `{r['text']}`." for r in evidence_rows[:8]
                )
                answer_summary = (
                    f"Ranking operations in `{selected_node.qualified_name}` are visible in these source lines. "
                    + " ".join(observations) + " " + excerpts
                )
                for r in evidence_rows:
                    _add_stmt("EXTRACTED_FACT", r["text"], {
                        "file": r["file"], "start_line": r["line"], "end_line": r["line"],
                    })

    if not follow_ups:
        follow_ups = generate_example_questions(graph)

    # Build question-aware metadata rows (the direct natural-language answer is shown above these in UI)
    structured_fields: list[dict[str, Any]] = []
    if not results and decision.intent == "CONCEPT" and answer_summary.startswith("Not found:"):
        structured_fields = [
            {"label": "Status", "value": "Not found in this repository"},
            {"label": "Did You Mean?", "value": ", ".join(follow_ups[:3]) if follow_ups else "Try one of the suggested questions below."},
        ]
    elif decision.intent == "OVERVIEW":
        ov_arch = sections.get("overview_architecture") or {}
        pkg_str = ", ".join(str(p["package"]) for p in (ov_arch.get("packages") or [])[:5]) or "See files"
        ep_str = ", ".join(f"{ep['qualified_name']} ({ep['file']}:{ep['line']})" for ep in (ov_arch.get("entry_points") or [])[:3]) or "None detected"
        structured_fields = [
            {"label": "Repository", "value": f"{graph.snapshot.root_name} ({len(graph.files)} files, {fn_total} functions)"},
            {"label": "Core Packages", "value": pkg_str},
            {"label": "Entry Points", "value": ep_str},
        ]
    elif decision.intent == "HOTSPOTS":
        h_list = sections.get("items") or []
        top_h = h_list[0] if h_list else {}
        structured_fields = [
            {"label": "Methodology", "value": str(sections.get("counting_rule") or "AST metrics")},
            {
                "label": "Top Ranked",
                "value": f"{top_h.get('qualified_name', '')} ({top_h.get('file', '')}:{top_h.get('start_line', 1)}–{top_h.get('end_line', 1)})" if top_h else "None",
                "file": str(top_h.get("file", "")),
                "line": int(top_h.get("start_line") or 1),
            },
        ]
    elif decision.intent == "TESTS":
        t_exps = sections.get("test_explanations") or []
        t_files = sections.get("matched_files") or []
        structured_fields = [
            {"label": "Target", "value": ", ".join(t_files[:3]) if t_files else (selected_symbol_meta.get("qualified_name", target_expr) if selected_symbol_meta else target_expr)},
            {"label": "Linked Tests Found", "value": f"{len(t_exps)} inspected test function(s) (static call/import linkage, not runtime coverage)"},
        ]
    elif selected_symbol_meta or results:
        ref_item = selected_symbol_meta or results[0]
        ref_nid = str(ref_item.get("node_id") or ref_item.get("id") or "")
        ref_file = str(ref_item.get("file", ""))
        ref_sline = int(ref_item.get("start_line") or ref_item.get("line") or 1)
        ref_eline = int(ref_item.get("end_line") or ref_sline)
        exp_sec = sections.get("explanation") or {}
        if decision.intent == "CALLERS":
            res_items = sections.get("resolved_items") or []
            ind_items = sections.get("indirect_items") or []
            structured_fields = [
                {"label": "Target Symbol", "value": str(ref_item.get("qualified_name") or ref_item.get("name", ""))},
                {"label": "Defined At", "value": f"{ref_file}:{ref_sline}-{ref_eline}" if ref_file else "unknown", "file": ref_file, "line": ref_sline},
                {"label": "Direct Callers", "value": f"{len({it['src_id'] for it in res_items})} resolved ({len(res_items)} call sites)" + (f", {len(sections.get('possible_items') or [])} ambiguous" if sections.get("possible_items") else "")},
                {"label": "Indirect (2-hop) Callers", "value": ", ".join(f"{ic['name']} (via {ic['via']})" for ic in ind_items[:4]) or "None found"},
            ]
        elif decision.intent == "CALLEES":
            cg_sec = sections.get("call_groups") or {}
            ext_b = (cg_sec.get("external_calls") or []) + (cg_sec.get("builtin_calls") or [])
            structured_fields = [
                {"label": "Target Symbol", "value": str(ref_item.get("qualified_name") or ref_item.get("name", ""))},
                {"label": "Defined At", "value": f"{ref_file}:{ref_sline}-{ref_eline}" if ref_file else "unknown", "file": ref_file, "line": ref_sline},
                {"label": "Project Calls", "value": ", ".join(c["qualified_name"] for c in (cg_sec.get("project_calls") or [])[:4]) or "None (leaf in project call graph)"},
                {"label": "External / Built-in / Unresolved", "value": (", ".join(ext_b[:5]) or "None") + (f" · {len(cg_sec.get('unresolved_calls') or [])} unresolved" if cg_sec.get("unresolved_calls") else "")},
            ]
        else:
            ref_callers = sorted(
                {
                    nodes_by_id[e.src].name
                    for e in graph.edges
                    if e.dst == ref_nid and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.src in nodes_by_id
                }
            )
            structured_fields = [
                {"label": "Primary Symbol", "value": f"{ref_item.get('qualified_name') or ref_item.get('name', '')}"},
                {"label": "File Location", "value": f"{ref_file}:{ref_sline}-{ref_eline}" if ref_file else "unknown", "file": ref_file, "line": ref_sline},
                {"label": "Inputs", "value": str(exp_sec.get("inputs") or (ref_item.get("signature") or "See source"))},
                {"label": "Output", "value": str(exp_sec.get("output") or (f"Called by {len(ref_callers)} function(s)." if ref_callers else "See implementation."))},
            ]
    else:
        structured_fields = [
            {"label": "Topic", "value": question.strip()},
        ]

    return {
        "query": question,
        "intent": decision.intent,
        "sub_intent": decision.sub_intent,
        "matched_rule": decision.matched_rule,
        "rules_hash": decision.rules_hash,
        "how_i_read_it": how_i_read,
        "can_search_instead": decision.intent != "CONCEPT",
        "system_used": system_used,
        "edge_view": edge_view,
        "disclaimer": DISCLAIMER_TEXT,
        "plain_labels": PLAIN_LABELS,
        "answer_summary": answer_summary,
        "structured_fields": structured_fields,
        "answer_statements": statements,
        "disambiguation": disambiguation,
        "selected_symbol": selected_symbol_meta,
        "session_symbol": (
            {"name": selected_symbol_meta["qualified_name"], "id": selected_symbol_meta["node_id"]}
            if selected_symbol_meta and not disambiguation else None
        ),
        "sections": sections,
        "results": results,
        "caveats": _repo_caveats(graph, extra_caveats),
        "follow_up_chips": follow_ups,
        "wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
