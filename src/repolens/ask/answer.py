"""Deterministic rule-and-template Q&A answer engine (`Phase 6 §4`)."""

from __future__ import annotations

import difflib
import time
from collections import Counter
from pathlib import Path
from typing import Any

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
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, _run_power_ppr, run_system_query
from repolens.retrieve.tokenizer import split_code_identifier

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
    q_toks = set(split_code_identifier(q))

    scored: list[tuple[int, int, int, str, NodeRecord]] = []
    kind_set = set(allowed_kinds)
    for nd in graph.nodes:
        if nd.kind not in kind_set:
            continue
        name = (nd.name or "").strip()
        qname = (nd.qualified_name or "").strip()
        name_low = name.lower()
        qname_low = qname.lower()
        qname_norm = qname.replace("::", ".").replace("/", ".").lower()

        tier: int | None = None
        if qname and (qname == q or qname_norm == q_norm):
            tier = 0
        elif name and name == q:
            tier = 1
        elif qname_low and (qname_low == q_low or qname_norm.endswith("." + q_norm)):
            tier = 2
        elif name_low and name_low == q_low:
            tier = 3
        elif q_low and (q_low in name_low or q_low in qname_low):
            tier = 4
        elif q_toks:
            cand_toks = set(split_code_identifier(name or qname))
            if q_toks.issubset(cand_toks):
                tier = 5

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
    nm = sym.name or sym.qualified_name
    chips: list[str] = []
    if intent != "CALLERS":
        chips.append(f"Who calls {nm}?")
    if intent != "CALLEES":
        chips.append(f"What does {nm} call?")
    if intent != "TESTS":
        chips.append(f"What tests cover {nm}?")
    if intent != "EXPLAIN":
        chips.append(f"What does {nm} do?")
    if len(chips) < 4:
        chips.append("Which functions are the most complex?")
    return chips[:4]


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

    fn_nodes = sorted(
        (n for n in graph.nodes if n.kind == NodeKind.FUNCTION and (n.name or n.qualified_name)),
        key=lambda n: (1 if n.is_test else 0, -(in_calls.get(n.id, 0)), n.qualified_name, n.id),
    )

    questions: list[str] = []
    if in_calls:
        top_called_id = sorted(
            in_calls.items(),
            key=lambda kv: (-kv[1], nodes_by_id[kv[0]].qualified_name, kv[0]),
        )[0][0]
        nd = nodes_by_id[top_called_id]
        questions.append(f"Who calls {nd.name or nd.qualified_name}?")
    elif fn_nodes:
        questions.append(f"Who calls {fn_nodes[0].name or fn_nodes[0].qualified_name}?")

    if fn_nodes:
        def_nd = fn_nodes[1] if len(fn_nodes) > 1 else fn_nodes[0]
        questions.append(f"Where is {def_nd.name or def_nd.qualified_name} defined?")

    if tested_targets:
        t_id = sorted(
            tested_targets.items(),
            key=lambda kv: (-kv[1], nodes_by_id[kv[0]].qualified_name, kv[0]),
        )[0][0]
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
            ccn = m.cyclomatic if m else 1
            nest = m.max_nesting if m else 0
            loc = m.loc_code if m else max(1, (n.end_line or n.start_line or 1) - (n.start_line or 1) + 1)
            rows.append(
                (
                    (-ccn, -nest, -loc, n.qualified_name, n.id),
                    n,
                    {
                        "cyclomatic": ccn,
                        "max_nesting": nest,
                        "loc": loc,
                        "call_count": m.call_count if m else 0,
                    },
                )
            )

    rows.sort(key=lambda r: r[0])
    top_rows = rows[:limit]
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
    if (
        decision.intent in ("DEFINE", "CALLERS", "CALLEES", "TESTS", "EXPLAIN")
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
    how_i_read = ""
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
    if decision.intent == "OVERVIEW":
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
        answer_summary = (
            (f"{readme_intro} " if readme_intro else "")
            + f"In `{pcard['root_name']}`, RepoLens indexed {pcard['files_total']} files ({langs}) "
            + f"and {sum(d['functions'] for d in pcard['languages'].values())} functions "
            + f"(clean parse rate {pcard['clean_parse_rate']:.1%})."
        )
        for fct in pcard["facts"]:
            _add_stmt(fct["label"], fct["text"], fct.get("source_ref"))
        def _is_aux_path(fp: str) -> bool:
            low = fp.lower()
            return low.startswith(("docs/", "bench/", "corpus/", "paper/", "scripts/", "tests/"))

        sorted_eps = sorted(
            pcard["entry_point_candidates"],
            key=lambda ep: (1 if _is_aux_path(str(ep.get("file", ""))) else 0, str(ep.get("qualified_name", ""))),
        )
        sorted_hubs = sorted(
            pcard.get("top_hubs", []),
            key=lambda h: (1 if _is_aux_path(str(h.get("file", ""))) else 0, -float(h.get("pagerank", 0.0))),
        )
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
        sections = {"project_card": pcard, "readme": readme}
        seen_ids: set[str] = set()
        # Show core architectural hubs first, then core entry points (never random docs/scripts ahead of src/)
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
        follow_ups = generate_example_questions(graph)

    elif decision.intent == "HOTSPOTS":
        sub = decision.sub_intent or "complex"
        system_used = f"GRAPH_HOTSPOTS:{sub}"
        summary, h_items, rule_txt = _hotspot_items(graph, subkind=sub, limit=top_k)
        how_i_read = f"How I read your question: `{sub}` hotspot ranking over {fn_total} function(s)"
        if h_items:
            top_names = ", ".join(
                f"`{it.get('qualified_name', it.get('name', ''))}` ({it.get('file', '')}:{it.get('line', 1)})"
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
            nd = nodes_by_id.get(nid)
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
                    node=nd,
                    doc_id=_find_doc_id_for_node(index, nid),
                    rank=rk,
                    score=score_val,
                    query_text=question,
                    system_used=system_used,
                    edge_view=edge_view,
                    include_evidence=False,
                )
            )
        if results:
            follow_ups = _followups_for_symbol(
                nodes_by_id.get(str(results[0]["node_id"])), intent="HOTSPOTS", graph=graph
            )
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

    if decision.intent in ("DEFINE", "CALLERS", "CALLEES", "TESTS", "EXPLAIN"):
        allowed = (
            (NodeKind.FUNCTION, NodeKind.CLASS)
            if decision.intent in ("DEFINE", "EXPLAIN")
            else (NodeKind.FUNCTION,)
        )
        matches, best_tier = _resolve_symbol_matches(
            graph,
            target_expr,
            selected_node_id=eff_selected_id,
            allowed_kinds=allowed,
        )
        if not matches:
            extra_caveats.append(
                f"No exact symbol named `{target_expr}` was found; falling back to concept retrieval."
            )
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
            p_file = _node_file_path(primary, files_by_id)
            p_loc_lbl = f"{p_file}:{primary.start_line}" if p_file else f"line {primary.start_line}"

            if decision.intent == "DEFINE":
                system_used = "GRAPH_DEFINE"
                how_i_read = f"How I read your question: definition lookup for `{primary.name or target_expr}` ({p_loc_lbl})"
                doc_s = (primary.docstring or "").strip().splitlines()[0].rstrip(".") if (primary.docstring or "").strip() else ""
                p_callers = sorted(
                    {
                        nodes_by_id[e.src].name
                        for e in graph.edges
                        if e.dst == primary.id and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.src in nodes_by_id
                    }
                )
                p_callees = sorted(
                    {
                        nodes_by_id[e.dst].name
                        for e in graph.edges
                        if e.src == primary.id and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst in nodes_by_id
                    }
                )
                sig_txt = f" (`{primary.signature}`)" if primary.signature else ""
                def_parts = [
                    f"`{primary.qualified_name}` is a {primary.language} {primary.kind.value}{sig_txt} defined in `{p_file}` (lines {primary.start_line}–{primary.end_line})."
                ]
                if doc_s:
                    def_parts.append(f"Purpose: {doc_s}.")
                if p_callees:
                    def_parts.append(f"It calls {', '.join(f'`{c}`' for c in p_callees[:4])}.")
                if p_callers:
                    def_parts.append(
                        f"It is called by {len(p_callers)} function(s), including {', '.join(f'`{c}`' for c in p_callers[:4])}."
                    )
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
                sections = {"matches": [_symbol_summary(m, files_by_id) for m in matches[:top_k]]}

            elif decision.intent in ("CALLERS", "CALLEES"):
                is_callers = decision.intent == "CALLERS"
                system_used = f"GRAPH_{decision.intent}"
                how_i_read = (
                    f"How I read your question: {'callers' if is_callers else 'callees'} of "
                    f"`{primary.name or primary.qualified_name}` ({p_loc_lbl})"
                )
                resolved_raw: list[EdgeRecord] = []
                possible_raw: list[EdgeRecord] = []
                unresolved_local = 0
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
                            unresolved_local += 1

                direction_word = "incoming" if is_callers else "outgoing"
                resolved_edges = [
                    _edge_entry(e, direction=direction_word)
                    for e in sorted(resolved_raw, key=lambda x: (x.kind.value, x.id))
                ]
                possible_edges = [
                    _edge_entry(e, direction=direction_word)
                    for e in sorted(possible_raw, key=lambda x: (x.kind.value, x.id))
                ]

                rel_word = "caller(s)" if is_callers else "callee(s)"
                edge_names = [
                    str(it["src_label"] if is_callers else it["dst_label"])
                    for it in resolved_edges[:5]
                ]
                name_list = ", ".join(f"`{nm}`" for nm in edge_names)
                if resolved_edges:
                    answer_summary = (
                        f"`{primary.qualified_name}` (`{p_file}:{primary.start_line}`) has {len(resolved_edges)} resolved {rel_word}: "
                        f"{name_list}" + (" (and more in Evidences)." if len(resolved_edges) > 5 else ".")
                    )
                elif possible_edges:
                    answer_summary = (
                        f"`{primary.qualified_name}` has no uniquely resolved {rel_word}, "
                        f"but {len(possible_edges)} possible candidate link(s) were found (see Evidences)."
                    )
                else:
                    answer_summary = (
                        f"No static {rel_word} were found for `{primary.qualified_name}` (`{p_file}:{primary.start_line}`)."
                    )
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

                sections = {
                    "direction": "incoming" if is_callers else "outgoing",
                    "resolved_items": resolved_edges,
                    "possible_items": possible_edges,
                    "unresolved_repo_call_sites": unresolved_calls,
                    "unresolved_symbol_call_sites": unresolved_local,
                }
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
                how_i_read = f"How I read your question: static test linkage for `{primary.name or primary.qualified_name}` ({p_loc_lbl})"
                test_edges = [
                    _edge_entry(e, direction="incoming")
                    for e in sorted(graph.edges, key=lambda x: x.id)
                    if e.kind == EdgeKind.TESTS and (e.dst == primary.id or primary.id in e.candidates)
                ]
                answer_summary = (
                    f"{len(test_edges)} static test link(s) reference `{primary.qualified_name}` "
                    f"(static links only, not runtime coverage)."
                )
                _add_stmt(
                    "STATIC_INFERENCE",
                    f"Detected {len(test_edges)} static TESTS edge(s) targeting `{primary.qualified_name}`. Static links only — not runtime coverage.",
                    {"file": p_file, "start_line": primary.start_line, "end_line": primary.end_line},
                )
                extra_caveats.append("Static test links reflect static calls/imports from tests, not runtime coverage.")
                sections = {"test_items": test_edges}
                test_node_ids = [str(item["src_id"]) for item in test_edges if item["src_id"] in nodes_by_id]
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

            elif decision.intent == "EXPLAIN":
                system_used = "GRAPH_EXPLAIN"
                how_i_read = f"How I read your question: factual inspection of `{primary.name or primary.qualified_name}` ({p_loc_lbl})"
                if primary.kind == NodeKind.FUNCTION:
                    fcard = build_function_card(graph, target=primary.id)
                    doc_raw = (primary.docstring or "").strip()
                    doc_text = doc_raw or "No docstring present in source."
                    c_cnt = len(fcard["callers_by_status"]["resolved"])
                    e_cnt = len(fcard["callees_by_status"]["resolved"])
                    t_cnt = len(fcard["test_links"])
                    ccn = fcard["metrics"].get("cyclomatic", "n/a")
                    answer_summary = (
                        f"`{primary.qualified_name}` is a {primary.language} function at {p_file}:{primary.start_line}-{primary.end_line} "
                        f"(CCN={ccn}, {c_cnt} resolved callers, {e_cnt} resolved callees, {t_cnt} static test link(s)). "
                        + (f"Docstring: \"{doc_raw.splitlines()[0]}\"" if doc_raw else "No docstring present in source.")
                    )
                    for fct in fcard["facts"]:
                        _add_stmt(fct["label"], fct["text"], fct.get("source_ref"))
                    if not doc_raw:
                        _add_stmt(
                            "EXTRACTED_FACT",
                            "No docstring present in source; summary reports extracted structure only.",
                            {"file": p_file, "start_line": primary.start_line, "end_line": primary.end_line},
                        )
                    sections = {"card": fcard, "docstring": doc_text, "has_docstring": bool(doc_raw)}
                else:
                    doc_raw = (primary.docstring or "").strip()
                    children = [
                        _symbol_summary(nodes_by_id[e.dst], files_by_id)
                        for e in sorted(graph.edges, key=lambda x: x.id)
                        if e.kind == EdgeKind.CONTAINS and e.src == primary.id and e.dst in nodes_by_id
                    ]
                    answer_summary = (
                        f"{primary.kind.value.title()} `{primary.qualified_name}` at {p_file}:{primary.start_line}-{primary.end_line} "
                        f"contains {len(children)} indexed member(s)."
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

        hits_tuples: list[tuple[str, float]] = []
        if eff_sys in ("B6", "B7", "B6A", "B7A", "B6D", "B8") and ranker_model is not None and db_path is not None:
            from repolens.rank.cv import score_repo_queries_with_ranker

            scored = score_repo_queries_with_ranker(
                db_path,
                ranker_model,
                [("q_ask", question)],
                edge_view=edge_view,
                top_k=top_k,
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
                top_k=top_k,
                dense_index=dense_index,
            )
            hits_tuples = [(h.doc_id, float(h.score)) for h in raw_hits]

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
            nd = nodes_by_id.get(d_obj.node_id)
            results.append(
                _build_hit_item(
                    graph=graph,
                    index=index,
                    node=nd,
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
                doc_first = ""
                if top_nd and (top_nd.docstring or "").strip():
                    doc_first = (top_nd.docstring or "").strip().splitlines()[0].rstrip(".")
                callee_names = [
                    nodes_by_id[e.dst].name
                    for e in graph.edges
                    if e.src == top_hit["node_id"] and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst in nodes_by_id
                ][:4]
                caller_names = [
                    nodes_by_id[e.src].name
                    for e in graph.edges
                    if e.dst == top_hit["node_id"] and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.src in nodes_by_id
                ][:4]
                parts = [
                    f"In this codebase, this is primarily handled by `{top_hit['qualified_name']}` (`{top_hit['file']}:{top_hit['start_line']}`)"
                    + (f": {doc_first}." if doc_first else f" ({top_hit.get('signature') or (top_nd.kind.value if top_nd else 'function')}).")
                ]
                if callee_names:
                    parts.append(f"It calls {', '.join(f'`{c}`' for c in sorted(set(callee_names)))}.")
                if caller_names:
                    parts.append(f"It is called by {', '.join(f'`{c}`' for c in sorted(set(caller_names)))}.")
                if len(results) > 1:
                    others = ", ".join(f"`{r['qualified_name']}`" for r in results[1:4])
                    parts.append(f"Related functions: {others}.")
                answer_summary = " ".join(parts)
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
            }
            q_m2 = [t.lower() for t in split_code_identifier(question) if len(t) >= 3 and t.lower() not in q_stop2]
            all_fn_names = sorted({n.name for n in graph.nodes if n.kind == NodeKind.FUNCTION and n.name})
            close = []
            for term in q_m2[:3]:
                close.extend(difflib.get_close_matches(term, all_fn_names, n=2, cutoff=0.45))
            answer_summary = (
                f"Not found: no symbol, feature, or implementation matching `{' '.join(q_m2) or question}` "
                f"was found in `{graph.snapshot.root_name}`."
            )
            _add_stmt("EXTRACTED_FACT", answer_summary, None)
            follow_ups = [f"Where is {nm} defined?" for nm in list(dict.fromkeys(close))[:3]] + generate_example_questions(graph)[:3]

    if not follow_ups:
        follow_ups = generate_example_questions(graph)

    # Build consistent structured Name / File Location / Purpose / Where Called rows for ALL answers
    structured_fields: list[dict[str, Any]] = []
    if not results and decision.intent == "CONCEPT" and answer_summary.startswith("Not found:"):
        structured_fields = [
            {"label": "Status", "value": "Not found in this repository"},
            {"label": "Details", "value": answer_summary},
            {"label": "Did You Mean?", "value": ", ".join(follow_ups[:3]) if follow_ups else "Try one of the suggested questions below."},
        ]
    elif selected_symbol_meta or results:
        ref_item = selected_symbol_meta or results[0]
        ref_nid = str(ref_item.get("node_id") or ref_item.get("id") or "")
        ref_nd = nodes_by_id.get(ref_nid)
        ref_file = str(ref_item.get("file", ""))
        ref_sline = int(ref_item.get("start_line") or ref_item.get("line") or 1)
        ref_eline = int(ref_item.get("end_line") or ref_sline)
        ref_callers = sorted(
            {
                nodes_by_id[e.src].name
                for e in graph.edges
                if e.dst == ref_nid and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.src in nodes_by_id
            }
        )
        ref_callees = sorted(
            {
                nodes_by_id[e.dst].name
                for e in graph.edges
                if e.src == ref_nid and e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst in nodes_by_id
            }
        )
        doc_line = (
            (ref_nd.docstring or "").strip().splitlines()[0]
            if (ref_nd and (ref_nd.docstring or "").strip())
            else ""
        )
        purpose_val = doc_line or (
            f"Implements `{ref_item.get('signature') or ref_item.get('name') or 'operation'}`"
            + (f" and delegates to {', '.join(ref_callees[:4])}." if ref_callees else ".")
        )
        if decision.intent in ("OVERVIEW", "HOTSPOTS") or (decision.intent == "CONCEPT" and ("language(s)" in answer_summary or "file(s)" in answer_summary)):
            structured_fields = [
                {"label": "Topic", "value": question.strip()},
                {"label": "File Scope", "value": f"{ref_file}:{ref_sline}-{ref_eline}" if ref_file else f"{len(graph.files)} indexed files", "file": ref_file, "line": ref_sline},
                {"label": "Summary", "value": answer_summary},
                {"label": "Key Symbols", "value": ", ".join(str(r.get("qualified_name", "")) for r in results[:5]) or "See details"},
            ]
        else:
            called_val = (
                f"Called by {len(ref_callers)} function(s): {', '.join(ref_callers[:6])}"
                + (f" (+{len(ref_callers) - 6} more)" if len(ref_callers) > 6 else "")
                if ref_callers
                else "No direct internal callers found (entry point, helper, or invoked dynamically)."
            )
            structured_fields = [
                {"label": "Name", "value": f"{ref_item.get('qualified_name') or ref_item.get('name', '')}"},
                {"label": "File Location", "value": f"{ref_file}:{ref_sline}-{ref_eline}" if ref_file else "unknown", "file": ref_file, "line": ref_sline},
                {"label": "Purpose", "value": purpose_val},
                {"label": "Where & All Called", "value": called_val},
            ]
    else:
        structured_fields = [
            {"label": "Topic", "value": question.strip()},
            {"label": "Answer", "value": answer_summary},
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
        "sections": sections,
        "results": results,
        "caveats": _repo_caveats(graph, extra_caveats),
        "follow_up_chips": follow_ups,
        "wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
