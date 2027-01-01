"""Multi-level deterministic comprehension cards (Task C: line, function, file, module, project)."""

from __future__ import annotations

import statistics
from collections import Counter
from typing import Any

from repolens.adapters.ts_utils import make_parser
from repolens.comprehend.source import source_lines
from repolens.evidence.paths import node_display_label
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind, ParseStatus
from repolens.graph.ir import (
    EdgeRecord,
    EdgeResolutionRecord,
    FileRecord,
    FunctionMetricsRecord,
    GraphIR,
    NodeRecord,
)
from repolens.knowledge_roles import declared_entries, file_scope
from repolens.metrics.complexity import load_decision_point_rules
from repolens.retrieve.systems import _run_power_ppr


def _res_map(graph: GraphIR) -> dict[str, EdgeResolutionRecord]:
    return {r.edge_id: r for r in graph.edge_resolutions}


def _metrics_map(graph: GraphIR) -> dict[str, FunctionMetricsRecord]:
    return {m.node_id: m for m in graph.function_metrics}


def _tarjan_scc(nodes: list[str], adj: dict[str, set[str]]) -> list[list[str]]:
    """Deterministic Tarjan strongly connected components (returns cycles with size > 1)."""
    index = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(v: str) -> None:
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)

        for w in sorted(adj.get(v, set())):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])

        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            comp.sort()
            if len(comp) > 1 or (len(comp) == 1 and v in adj.get(v, set())):
                sccs.append(comp)

    for n in sorted(nodes):
        if n not in indices:
            strongconnect(n)
    sccs.sort(key=lambda c: (len(c), c[0]))
    return sccs


def _resolve_file(graph: GraphIR, target: str) -> FileRecord:
    norm = target.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.lstrip("/")
    for f in graph.files:
        if f.id == target or f.repo_rel_path == norm:
            return f
    matches = [
        f for f in graph.files if f.repo_rel_path.endswith("/" + norm) or f.repo_rel_path == norm
    ]
    if len(matches) == 1:
        return matches[0]
    raise ValueError(f"File target not uniquely matched in graph: '{target}'")


def _resolve_function(graph: GraphIR, target: str) -> NodeRecord:
    funcs = [n for n in graph.nodes if n.kind == NodeKind.FUNCTION]
    for n in funcs:
        if n.id == target or n.qualified_name == target:
            return n
    by_name = sorted((n for n in funcs if n.name == target), key=lambda x: x.qualified_name)
    if by_name:
        return by_name[0]
    by_suffix = sorted(
        (
            n
            for n in funcs
            if n.qualified_name.endswith("." + target) or n.qualified_name.endswith("::" + target)
        ),
        key=lambda x: x.qualified_name,
    )
    if by_suffix:
        return by_suffix[0]
    raise ValueError(f"Function target not found in graph: '{target}'")


def _edge_brief(
    e: EdgeRecord,
    nodes_by_id: dict[str, NodeRecord],
    files_by_id: dict[str, FileRecord],
    resolutions: dict[str, EdgeResolutionRecord],
) -> dict[str, Any]:
    res = resolutions.get(e.id)
    src = nodes_by_id.get(e.src)
    cs_file = ""
    if e.call_site and e.call_site.file_id in files_by_id:
        cs_file = files_by_id[e.call_site.file_id].repo_rel_path
    elif src and src.file_id and src.file_id in files_by_id:
        cs_file = files_by_id[src.file_id].repo_rel_path
    return {
        "edge_id": e.id,
        "kind": e.kind.value,
        "status": e.status.value,
        "method": res.method if res else (e.method or ""),
        "confidence": (res.confidence.value if (res and res.confidence) else "low"),
        "src_id": e.src,
        "src_label": node_display_label(e.src, nodes_by_id),
        "dst_id": e.dst,
        "dst_label": node_display_label(e.dst, nodes_by_id)
        if e.dst
        else (e.target_name or "(external/unresolved)"),
        "target_name": e.target_name,
        "call_site_file": cs_file,
        "call_site_line": e.call_site.start_line if e.call_site else None,
        "candidate_count": e.candidate_count,
    }


def _line_decision_points(frec: FileRecord, line_text: str) -> list[str]:
    rules = load_decision_point_rules().get(frec.language, {})
    if not rules or not line_text.strip():
        return []
    branch_types = set(rules.get("branch_nodes", []))
    ternary_types = set(rules.get("ternary_nodes", []))
    bool_ops = set(rules.get("boolean_ops", []))
    return_types = set(rules.get("return_nodes", []))
    targets = branch_types | ternary_types | bool_ops | return_types
    if not targets:
        return []
    gkey = (
        "tsx"
        if (frec.language == "typescript" and frec.repo_rel_path.endswith(".tsx"))
        else frec.language
    )
    try:
        tree = make_parser(gkey).parse(line_text.encode("utf-8", errors="replace"))
    except Exception:
        return []
    found: set[str] = set()
    stack = [tree.root_node]
    while stack:
        nd = stack.pop()
        if nd.type in targets:
            found.add(nd.type)
        stack.extend(nd.children)
    return sorted(found)


def build_line_card(graph: GraphIR, *, target: str) -> dict[str, Any]:
    """Build deterministic Line-level comprehension card (`--target file:line`)."""
    if ":" not in target:
        raise ValueError("Line target must be formatted as '<repo_rel_path>:<line_number>'")
    raw_path, raw_line = target.rsplit(":", 1)
    line_no = int(raw_line)
    frec = _resolve_file(graph, raw_path)
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    resolutions = _res_map(graph)

    disk_lines = source_lines(graph, frec.repo_rel_path)
    line_text = (
        disk_lines[line_no - 1]
        if (disk_lines is not None and 1 <= line_no <= len(disk_lines))
        else "(source line unavailable on disk)"
    )
    enclosing = sorted(
        (
            n
            for n in graph.nodes
            if n.file_id == frec.id
            and n.kind != NodeKind.MODULE
            and (n.start_line or 0) <= line_no <= max(n.end_line or 0, n.start_line or 0)
        ),
        key=lambda n: (
            n.start_line or 0,
            -((n.end_line or 0) - (n.start_line or 0)),
            n.qualified_name,
        ),
    )
    line_edges = sorted(
        (
            e
            for e in graph.edges
            if e.call_site is not None
            and e.call_site.file_id == frec.id
            and e.call_site.start_line == line_no
        ),
        key=lambda e: (e.kind.value, e.target_name or "", e.id),
    )
    dps = _line_decision_points(frec, line_text if disk_lines is not None else "")

    facts = [
        {
            "label": "EXTRACTED_FACT",
            "text": f"Source line {frec.repo_rel_path}:{line_no} ({frec.language}, tier={frec.tier.value}, parse_status={frec.parse_status.value}).",
            "source_ref": {"file": frec.repo_rel_path, "start_line": line_no, "end_line": line_no},
        }
    ]
    if enclosing:
        deepest = enclosing[-1]
        facts.append(
            {
                "label": "EXTRACTED_FACT",
                "text": f"Enclosed by {deepest.kind.value} `{deepest.qualified_name}` (lines {deepest.start_line}-{deepest.end_line}).",
                "source_ref": {
                    "file": frec.repo_rel_path,
                    "start_line": deepest.start_line,
                    "end_line": deepest.end_line,
                },
            }
        )
    if dps:
        facts.append(
            {
                "label": "EXTRACTED_FACT",
                "text": f"AST decision/control-flow node types on line: {', '.join(dps)}.",
                "source_ref": {
                    "file": frec.repo_rel_path,
                    "start_line": line_no,
                    "end_line": line_no,
                },
            }
        )
    for ed in line_edges:
        emeth = ed.method or ""
        lbl = (
            "EXTRACTED_FACT"
            if ed.status == EdgeStatus.RESOLVED
            and emeth in ("local_binding", "import_binding", "same_module_call")
            else "STATIC_INFERENCE"
        )
        facts.append(
            {
                "label": lbl,
                "text": f"Line emits {ed.kind.value} edge ({ed.status.value}) targeting `{ed.target_name or ed.dst or 'unknown'}`.",
                "source_ref": {
                    "file": frec.repo_rel_path,
                    "start_line": line_no,
                    "end_line": line_no,
                },
            }
        )

    warnings: list[str] = []
    if frec.parse_status == ParseStatus.PARTIAL:
        warnings.append(
            f"PARTIAL_PARSE WARNING: `{frec.repo_rel_path}` had syntax errors; facts may be incomplete."
        )
    if any(
        e.status in (EdgeStatus.AMBIGUOUS, EdgeStatus.UNRESOLVED, EdgeStatus.DYNAMIC)
        for e in line_edges
    ):
        warnings.append(
            "Resolution warning: at least one edge on this line is not uniquely resolved."
        )

    return {
        "level": "line",
        "target": f"{frec.repo_rel_path}:{line_no}",
        "file": frec.repo_rel_path,
        "line": line_no,
        "language": frec.language,
        "parse_status": frec.parse_status.value,
        "line_text": line_text,
        "enclosing_symbols": [
            {
                "id": n.id,
                "kind": n.kind.value,
                "qualified_name": n.qualified_name,
                "start_line": n.start_line,
                "end_line": n.end_line,
            }
            for n in enclosing
        ],
        "edges_on_line": [
            _edge_brief(e, nodes_by_id, files_by_id, resolutions) for e in line_edges
        ],
        "decision_points": dps,
        "facts": facts,
        "warnings": warnings,
    }


def build_function_card(graph: GraphIR, *, target: str) -> dict[str, Any]:
    """Build deterministic Function-level comprehension card (`--target <qname|id|name>`)."""
    fn = _resolve_function(graph, target)
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    resolutions = _res_map(graph)
    metrics = _metrics_map(graph).get(fn.id)
    frec = files_by_id.get(fn.file_id or "")
    rel_path = frec.repo_rel_path if frec else ""

    callers: dict[str, list[dict[str, Any]]] = {
        "resolved": [],
        "ambiguous": [],
        "unresolved": [],
        "dynamic": [],
    }
    callees: dict[str, list[dict[str, Any]]] = {
        "resolved": [],
        "ambiguous": [],
        "unresolved": [],
        "dynamic": [],
    }
    tests: list[dict[str, Any]] = []

    for e in sorted(graph.edges, key=lambda x: (x.kind.value, x.id)):
        if e.kind == EdgeKind.CALLS:
            brief = _edge_brief(e, nodes_by_id, files_by_id, resolutions)
            if e.src == fn.id:
                callees.setdefault(e.status.value, []).append(brief)
            if e.dst == fn.id or fn.id in e.candidates:
                callers.setdefault(e.status.value, []).append(brief)
        elif e.kind == EdgeKind.TESTS and (e.dst == fn.id or fn.id in e.candidates):
            tests.append(_edge_brief(e, nodes_by_id, files_by_id, resolutions))

    m_dict = (
        {
            "cyclomatic": metrics.cyclomatic,
            "max_nesting": metrics.max_nesting,
            "branch_count": metrics.branch_count,
            "return_count": metrics.return_count,
            "param_count": metrics.param_count,
            "loc_code": metrics.loc_code,
            "loc_comment": metrics.loc_comment,
            "call_count": metrics.call_count,
            "decision_points": dict(sorted(metrics.decision_points.items())),
        }
        if metrics
        else {
            "cyclomatic": None,
            "max_nesting": None,
            "loc_code": max(0, (fn.end_line or 0) - (fn.start_line or 0) + 1),
        }
    )

    risk_flags: list[str] = []
    if metrics:
        if metrics.cyclomatic >= 10:
            risk_flags.append(f"HIGH_COMPLEXITY (cyclomatic={metrics.cyclomatic} >= 10)")
        if metrics.max_nesting >= 4:
            risk_flags.append(f"DEEP_NESTING (max_nesting={metrics.max_nesting} >= 4)")
        if metrics.loc_code >= 80:
            risk_flags.append(f"LONG_FUNCTION (loc_code={metrics.loc_code} >= 80)")
    if len(callers["resolved"]) >= 5:
        risk_flags.append(f"HIGH_FAN_IN (resolved_callers={len(callers['resolved'])})")
    if len(callees["resolved"]) >= 8:
        risk_flags.append(f"HIGH_FAN_OUT (resolved_callees={len(callees['resolved'])})")
    if frec and frec.parse_status == ParseStatus.PARTIAL:
        risk_flags.append("PARTIAL_PARSE_FILE")
    if not fn.is_test and not tests:
        risk_flags.append("NO_STATIC_TEST_EDGE")

    facts = [
        {
            "label": "EXTRACTED_FACT",
            "text": f"Function `{fn.qualified_name}` defined in `{rel_path}:{fn.start_line}-{fn.end_line}` ({fn.language}, visibility={fn.visibility.value}).",
            "source_ref": {"file": rel_path, "start_line": fn.start_line, "end_line": fn.end_line},
        },
        {
            "label": "EXTRACTED_FACT",
            "text": (
                f"Verbatim docstring: {(fn.docstring or '').strip()}"
                if (fn.docstring or "").strip()
                else "No docstring present in source."
            ),
            "source_ref": {"file": rel_path, "start_line": fn.start_line, "end_line": fn.end_line},
        },
        {
            "label": "STATIC_INFERENCE",
            "text": f"Resolved callers={len(callers['resolved'])}, resolved callees={len(callees['resolved'])}, unresolved/ambiguous callees={len(callees['unresolved']) + len(callees['ambiguous'])}, static test links={len(tests)}.",
            "source_ref": {"file": rel_path, "start_line": fn.start_line, "end_line": fn.end_line},
        },
    ]

    return {
        "level": "function",
        "node_id": fn.id,
        "qualified_name": fn.qualified_name,
        "name": fn.name,
        "language": fn.language,
        "file": rel_path,
        "start_line": fn.start_line,
        "end_line": fn.end_line,
        "start_byte": fn.start_byte,
        "end_byte": fn.end_byte,
        "signature": fn.signature or "",
        "docstring": fn.docstring if (fn.docstring or "").strip() else "No docstring present",
        "visibility": fn.visibility.value,
        "is_test": fn.is_test,
        "metrics": m_dict,
        "callers_by_status": callers,
        "callees_by_status": callees,
        "test_links": tests,
        "risk_flags": risk_flags,
        "facts": facts,
    }


def build_file_card(graph: GraphIR, *, target: str) -> dict[str, Any]:
    """Build deterministic File-level comprehension card (`--target <repo_rel_path>`)."""
    frec = _resolve_file(graph, target)
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    resolutions = _res_map(graph)

    file_nodes = sorted(
        (n for n in graph.nodes if n.file_id == frec.id and n.kind != NodeKind.MODULE),
        key=lambda n: (n.start_line, n.qualified_name),
    )
    mod_nodes = [n for n in graph.nodes if n.file_id == frec.id and n.kind == NodeKind.MODULE]
    mod_doc = (
        next(((m.docstring or "") for m in mod_nodes if (m.docstring or "").strip()), "")
        or "No docstring present"
    )
    file_node_ids = {n.id for n in graph.nodes if n.file_id == frec.id}

    internal_imports: list[dict[str, Any]] = []
    external_imports: list[dict[str, Any]] = []
    importers: list[dict[str, Any]] = []
    tests_touching: list[dict[str, Any]] = []

    for e in sorted(graph.edges, key=lambda x: (x.kind.value, x.id)):
        if e.kind == EdgeKind.IMPORTS:
            if e.src in file_node_ids:
                brief = _edge_brief(e, nodes_by_id, files_by_id, resolutions)
                if e.status == EdgeStatus.RESOLVED:
                    internal_imports.append(brief)
                else:
                    external_imports.append(brief)
            if e.dst in file_node_ids:
                importers.append(_edge_brief(e, nodes_by_id, files_by_id, resolutions))
        elif e.kind == EdgeKind.TESTS and (e.dst in file_node_ids or e.src in file_node_ids):
            tests_touching.append(_edge_brief(e, nodes_by_id, files_by_id, resolutions))

    diags = [
        {"severity": d.severity, "reason_code": d.reason_code, "message": d.message}
        for d in graph.diagnostics
        if d.file_path == frec.repo_rel_path
    ]

    facts = [
        {
            "label": "EXTRACTED_FACT",
            "text": f"File `{frec.repo_rel_path}` ({frec.language}, tier={frec.tier.value}, parse_status={frec.parse_status.value}): {frec.loc_code} code LOC, {frec.loc_comment} comment LOC, {len(file_nodes)} non-module symbols.",
            "source_ref": {
                "file": frec.repo_rel_path,
                "start_line": 1,
                "end_line": max(1, frec.loc_total),
            },
        },
        {
            "label": "STATIC_INFERENCE",
            "text": f"Imports: {len(internal_imports)} resolved internal, {len(external_imports)} external/unresolved; reverse importers: {len(importers)}; test links: {len(tests_touching)}.",
            "source_ref": {
                "file": frec.repo_rel_path,
                "start_line": 1,
                "end_line": max(1, frec.loc_total),
            },
        },
    ]

    return {
        "level": "file",
        "file_id": frec.id,
        "repo_rel_path": frec.repo_rel_path,
        "language": frec.language,
        "tier": frec.tier.value,
        "parse_status": frec.parse_status.value,
        "is_test": frec.is_test,
        "loc": {
            "total": frec.loc_total,
            "code": frec.loc_code,
            "comment": frec.loc_comment,
            "blank": frec.loc_blank,
        },
        "module_docstring": mod_doc,
        "symbols": [
            {
                "id": n.id,
                "kind": n.kind.value,
                "qualified_name": n.qualified_name,
                "signature": n.signature,
                "start_line": n.start_line,
                "end_line": n.end_line,
            }
            for n in file_nodes
        ],
        "internal_imports": internal_imports,
        "external_or_unresolved_imports": external_imports,
        "reverse_importers": importers,
        "test_links": tests_touching,
        "diagnostics": diags,
        "facts": facts,
    }


def _file_dir(rel_path: str) -> str:
    p = rel_path.replace("\\", "/")
    return p.rsplit("/", 1)[0] if "/" in p else "."


def build_module_card(graph: GraphIR, *, target: str) -> dict[str, Any]:
    """Build deterministic directory-module comprehension card (`--target <dir>`)."""
    norm = target.replace("\\", "/").strip("/") or "."
    files = sorted(
        (
            f
            for f in graph.files
            if norm == "." or f.repo_rel_path == norm or f.repo_rel_path.startswith(norm + "/")
        ),
        key=lambda f: f.repo_rel_path,
    )
    if not files:
        raise ValueError(f"No indexed files match directory module '{target}'")

    file_ids = {f.id for f in files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    metrics = _metrics_map(graph)

    mod_node_ids = {n.id for n in graph.nodes if n.file_id in file_ids}
    sym_counts = Counter(
        n.kind.value for n in graph.nodes if n.file_id in file_ids and n.kind != NodeKind.MODULE
    )

    # Internal file-to-file adjacency for SCC detection + cross-module fan-in/fan-out
    internal_file_adj: dict[str, set[str]] = {f.repo_rel_path: set() for f in files}
    ext_out_dirs: Counter[str] = Counter()
    ext_in_dirs: Counter[str] = Counter()
    hub_degree: Counter[str] = Counter()

    for e in graph.edges:
        if e.kind == EdgeKind.CONTAINS or e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        sn = nodes_by_id.get(e.src)
        dn = nodes_by_id.get(e.dst)
        if not sn or not dn or not sn.file_id or not dn.file_id:
            continue
        sf = files_by_id.get(sn.file_id)
        df = files_by_id.get(dn.file_id)
        if not sf or not df:
            continue
        in_src = sn.file_id in file_ids
        in_dst = dn.file_id in file_ids
        if in_src and in_dst and sf.repo_rel_path != df.repo_rel_path:
            internal_file_adj[sf.repo_rel_path].add(df.repo_rel_path)
        elif in_src and not in_dst:
            ext_out_dirs[_file_dir(df.repo_rel_path)] += 1
        elif in_dst and not in_src:
            ext_in_dirs[_file_dir(sf.repo_rel_path)] += 1
        if dn.id in mod_node_ids and dn.kind == NodeKind.FUNCTION:
            hub_degree[dn.id] += 1

    sccs = _tarjan_scc([f.repo_rel_path for f in files], internal_file_adj)
    top_hubs = [
        {
            "node_id": nid,
            "qualified_name": nodes_by_id[nid].qualified_name,
            "in_degree": deg,
            "cyclomatic": metrics[nid].cyclomatic if nid in metrics else None,
            "file": (
                files_by_id[fid_n].repo_rel_path
                if ((fid_n := nodes_by_id[nid].file_id) is not None and fid_n in files_by_id)
                else ""
            ),
        }
        for nid, deg in sorted(
            hub_degree.items(), key=lambda kv: (-kv[1], nodes_by_id[kv[0]].qualified_name)
        )[:10]
    ]

    loc_code_tot = sum(f.loc_code for f in files)
    test_files = sum(1 for f in files if f.is_test)
    facts = [
        {
            "label": "EXTRACTED_FACT",
            "text": f"Directory module `{norm}` contains {len(files)} files ({test_files} test files), {loc_code_tot} code LOC, and {sum(sym_counts.values())} symbols.",
            "source_ref": {"file": files[0].repo_rel_path, "start_line": 1, "end_line": 1},
        },
        {
            "label": "STATIC_INFERENCE",
            "text": f"Module exhibits {len(sccs)} strongly-connected file cycle(s), {sum(ext_in_dirs.values())} incoming resolved cross-module edges, and {sum(ext_out_dirs.values())} outgoing resolved cross-module edges.",
            "source_ref": {"file": files[0].repo_rel_path, "start_line": 1, "end_line": 1},
        },
    ]

    return {
        "level": "module",
        "module_path": norm,
        "file_count": len(files),
        "test_file_count": test_files,
        "loc_code": loc_code_tot,
        "symbol_counts": dict(sorted(sym_counts.items())),
        "files": [f.repo_rel_path for f in files],
        "file_sccs": sccs,
        "incoming_module_edges": dict(sorted(ext_in_dirs.items())),
        "outgoing_module_edges": dict(sorted(ext_out_dirs.items())),
        "top_hubs": top_hubs,
        "facts": facts,
    }


def build_project_card(graph: GraphIR) -> dict[str, Any]:
    """Build deterministic Project-level overview comprehension card."""
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    metrics = _metrics_map(graph)

    lang_stats: dict[str, dict[str, Any]] = {}
    tier_counts: Counter[str] = Counter()
    parse_counts: Counter[str] = Counter()

    for f in graph.files:
        tier_counts[str(f.tier.value)] += 1
        parse_counts[f.parse_status.value] += 1
        slot = lang_stats.setdefault(
            f.language,
            {"files": 0, "loc_code": 0, "functions": 0, "classes": 0, "tiers": set()},
        )
        slot["files"] += 1
        slot["loc_code"] += f.loc_code
        slot["tiers"].add(str(f.tier.value))

    prod_funcs: set[str] = set()
    for n in graph.nodes:
        frec = files_by_id.get(n.file_id or "")
        lg = n.language or (frec.language if frec else "unknown")
        if lg in lang_stats:
            if n.kind == NodeKind.FUNCTION:
                lang_stats[lg]["functions"] += 1
                if not n.is_test:
                    prod_funcs.add(n.id)
            elif n.kind == NodeKind.CLASS:
                lang_stats[lg]["classes"] += 1

    res_health: dict[str, Counter[str]] = {}
    dir_edges: Counter[tuple[str, str]] = Counter()
    pr_adj: dict[str, list[str]] = {}
    tested_funcs: set[str] = set()

    for e in graph.edges:
        res_health.setdefault(e.kind.value, Counter())[e.status.value] += 1
        if e.kind == EdgeKind.TESTS and e.dst in prod_funcs:
            tested_funcs.add(e.dst)
        if e.kind != EdgeKind.CONTAINS and e.status == EdgeStatus.RESOLVED and e.dst:
            pr_adj.setdefault(e.src, []).append(e.dst)
            sn, dn = nodes_by_id.get(e.src), nodes_by_id.get(e.dst)
            if sn and dn and sn.file_id in files_by_id and dn.file_id in files_by_id:
                d_s = _file_dir(files_by_id[sn.file_id].repo_rel_path)
                d_d = _file_dir(files_by_id[dn.file_id].repo_rel_path)
                if d_s != d_d:
                    dir_edges[(d_s, d_d)] += 1

    all_fn_ids = sorted(n.id for n in graph.nodes if n.kind == NodeKind.FUNCTION)
    fn_idx = {nid: i for i, nid in enumerate(all_fn_ids)}
    n_fn = len(all_fn_ids)
    pr_adj_list: list[list[tuple[int, float]]] = [[] for _ in range(n_fn)]
    deg_sum = [0.0] * n_fn
    for u_id, nbrs in pr_adj.items():
        if u_id not in fn_idx:
            continue
        ui = fn_idx[u_id]
        for v_id in nbrs:
            if v_id in fn_idx and v_id != u_id:
                vi = fn_idx[v_id]
                pr_adj_list[ui].append((vi, 1.0))
                pr_adj_list[vi].append((ui, 1.0))
                deg_sum[ui] += 1.0
                deg_sum[vi] += 1.0
    if n_fn > 0:
        scores_vec = _run_power_ppr(
            n_fn,
            pr_adj_list,
            deg_sum,
            [1.0 / n_fn] * n_fn,
            alpha=0.85,
            max_iter=40,
            tol=1e-7,
        )
        pr_scores = {nid: scores_vec[fn_idx[nid]] for nid in all_fn_ids}
    else:
        pr_scores = {}
    top_hubs = [
        {
            "node_id": nid,
            "qualified_name": nodes_by_id[nid].qualified_name,
            "pagerank": round(pr_scores.get(nid, 0.0), 6),
            "file": (
                files_by_id[fid_n].repo_rel_path
                if ((fid_n := nodes_by_id[nid].file_id) is not None and fid_n in files_by_id)
                else ""
            ),
            "cyclomatic": metrics[nid].cyclomatic if nid in metrics else None,
        }
        for nid in sorted(
            all_fn_ids, key=lambda x: (
                file_scope(files_by_id[nodes_by_id[x].file_id or ""].repo_rel_path, nodes_by_id[x].is_test) != "production"
                if nodes_by_id[x].file_id in files_by_id else True,
                -pr_scores.get(x, 0.0), nodes_by_id[x].qualified_name
            )
        )[:10]
    ]

    declarations = declared_entries(graph.snapshot.root_path, graph.snapshot.graph_hash)
    def entry_rank(n: NodeRecord) -> tuple[int, str]:
        f = files_by_id.get(n.file_id or "")
        declaration = declarations.get(f.repo_rel_path) if f else None
        return (0 if declaration and (not declaration[0] or declaration[0] == n.name) else 1,
                n.qualified_name)

    entry_points = sorted(
        (
            n for n in graph.nodes
            if n.kind == NodeKind.FUNCTION and not n.is_test
            and (candidate_file := files_by_id.get(n.file_id or "")) is not None
            and file_scope(candidate_file.repo_rel_path, candidate_file.is_test) == "production"
            and (
                (candidate_file.repo_rel_path in declarations and
                 (not declarations[candidate_file.repo_rel_path][0] or declarations[candidate_file.repo_rel_path][0] == n.name))
                or n.name in ("main", "__main__", "Serve")
            )
        ),
        key=entry_rank,
    )[:15]

    ccn_vals = [m.cyclomatic for m in graph.function_metrics]
    clean_rate = round(parse_counts.get(ParseStatus.PARSED.value, 0) / max(1, len(graph.files)), 4)
    test_cov = round(len(tested_funcs) / max(1, len(prod_funcs)), 4) if prod_funcs else 0.0

    lang_out = {
        lg: {
            "files": d["files"],
            "loc_code": d["loc_code"],
            "functions": d["functions"],
            "classes": d["classes"],
            "tiers": sorted(d["tiers"]),
        }
        for lg, d in sorted(lang_stats.items())
    }
    res_out = {k: dict(sorted(v.items())) for k, v in sorted(res_health.items())}

    facts = [
        {
            "label": "EXTRACTED_FACT",
            "text": f"Snapshot `{graph.snapshot.root_name}` indexes {len(graph.files)} files across {len(lang_out)} languages (clean_parse_rate={clean_rate:.1%}), containing {sum(d['functions'] for d in lang_out.values())} functions and {len(graph.edges)} edges.",
            "source_ref": {
                "file": graph.files[0].repo_rel_path if graph.files else "",
                "start_line": 1,
                "end_line": 1,
            },
        },
        {
            "label": "STATIC_INFERENCE",
            "text": f"Static test linkage covers {len(tested_funcs)}/{len(prod_funcs)} non-test functions ({test_cov:.1%}); median function cyclomatic complexity={round(statistics.median(ccn_vals), 2) if ccn_vals else 'n/a'}.",
            "source_ref": {
                "file": graph.files[0].repo_rel_path if graph.files else "",
                "start_line": 1,
                "end_line": 1,
            },
        },
    ]

    return {
        "level": "project",
        "root_name": graph.snapshot.root_name,
        "graph_hash": graph.snapshot.graph_hash,
        "files_total": len(graph.files),
        "edges_total": len(graph.edges),
        "clean_parse_rate": clean_rate,
        "parse_status_counts": dict(sorted(parse_counts.items())),
        "tier_counts": dict(sorted(tier_counts.items())),
        "languages": lang_out,
        "resolution_dashboard": res_out,
        "static_test_linkage_coverage": test_cov,
        "tested_production_functions": len(tested_funcs),
        "production_functions_total": len(prod_funcs),
        "median_cyclomatic": round(statistics.median(ccn_vals), 2) if ccn_vals else None,
        "entry_point_candidates": [
            {
                "node_id": n.id,
                "qualified_name": n.qualified_name,
                "file": files_by_id[n.file_id].repo_rel_path if (n.file_id in files_by_id) else "",
                "line": n.start_line,
                "evidence": declarations.get(files_by_id[n.file_id or ""].repo_rel_path, ("", "Entry-point naming heuristic"))[1],
            }
            for n in entry_points
        ],
        "top_hubs": top_hubs,
        "top_module_edges": [
            {"src_module": s, "dst_module": d, "edges": c}
            for (s, d), c in sorted(dir_edges.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
        ],
        "facts": facts,
    }
