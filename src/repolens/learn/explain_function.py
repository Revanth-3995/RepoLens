"""A2: Deterministic 11-section Function Lesson and Class Lesson generator."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from repolens.adapters.ts_utils import make_parser
from repolens.comprehend.cards import build_function_card, build_project_card
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import FileRecord, GraphIR
from repolens.learn.content import load_yaml_pack
from repolens.retrieve.tokenizer import split_code_identifier

_PARAM_SPLIT_RE = re.compile(r"\((.*)\)", flags=re.DOTALL)
_IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")


def _read_body_lines(
    graph: GraphIR, frec: FileRecord | None, start_line: int, end_line: int, root_dir: Path | None
) -> list[tuple[int, str]]:
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if frec is None or base is None:
        return []
    fp = base if graph.snapshot.input_kind == "single_file" else base / frec.repo_rel_path
    if not fp.is_file():
        return []
    all_lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
    lo = max(1, start_line)
    hi = min(len(all_lines), max(lo, end_line))
    return [(ln, all_lines[ln - 1]) for ln in range(lo, hi + 1)]


def _parse_params_from_signature(signature: str) -> list[dict[str, str]]:
    m = _PARAM_SPLIT_RE.search(signature or "")
    if not m:
        return []
    inner = m.group(1).strip()
    if not inner:
        return []
    out: list[dict[str, str]] = []
    # Split respecting brackets depth
    parts: list[str] = []
    cur: list[str] = []
    depth = 0
    for ch in inner:
        if ch in "([{<":
            depth += 1
        elif ch in ")]}>":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if cur:
        parts.append("".join(cur).strip())

    for raw in parts:
        if raw in ("self", "cls"):
            continue
        clean = raw.lstrip("*")
        default = ""
        if "=" in clean:
            left, default = clean.split("=", 1)
            default = default.strip()
        else:
            left = clean
        ann = ""
        if ":" in left:
            nm, ann = left.split(":", 1)
            nm = nm.strip()
            ann = ann.strip()
        else:
            toks = left.strip().split()
            nm = toks[-1] if toks else left.strip()
            ann = " ".join(toks[:-1]) if len(toks) > 1 else ""
        nm = nm.strip("&*")
        if nm:
            out.append({"name": nm, "type": ann, "default": default, "raw": raw})
    return out


def _analyze_inputs(
    params: list[dict[str, str]],
    body_lines: list[tuple[int, str]],
) -> list[dict[str, Any]]:
    if not params:
        return []
    # Skip signature header lines when scanning body usage
    scan_lines = body_lines[1:] if len(body_lines) > 1 else body_lines
    out: list[dict[str, Any]] = []
    for p in params:
        nm = p["name"]
        pat = re.compile(rf"\b{re.escape(nm)}\b")
        reassigned = False
        returned = False
        passed_to_call = False
        read_hits = 0
        for _ln, txt in scan_lines:
            if not pat.search(txt):
                continue
            read_hits += 1
            s = txt.strip()
            if re.match(rf"^{re.escape(nm)}\s*[+\-*/%&|^]?=(?!=)", s):
                reassigned = True
            if re.search(rf"\breturn\b.*\b{re.escape(nm)}\b", s):
                returned = True
            if re.search(rf"\([^)]*\b{re.escape(nm)}\b[^)]*\)", s):
                passed_to_call = True

        roles: list[str] = []
        if read_hits == 0:
            roles.append("unused")
        else:
            if reassigned:
                roles.append("reassigned")
            else:
                roles.append("read-only")
            if passed_to_call:
                roles.append("passed_to_calls")
            if returned:
                roles.append("returned")
        out.append(
            {
                **p,
                "usage": roles,
                "unused": read_hits == 0,
            }
        )
    return out


def _analyze_outputs_and_flow(
    language: str,
    rel_path: str,
    body_lines: list[tuple[int, str]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Extract returns/yields/raises with conditions and ordered control-flow outline."""
    returns: list[dict[str, Any]] = []
    yields: list[dict[str, Any]] = []
    raises: list[dict[str, Any]] = []
    flow_steps: list[dict[str, Any]] = []

    if not body_lines:
        return {"returns": [], "yields": [], "raises": [], "all_paths_return": False}, []

    base_line = body_lines[0][0]
    snippet = "\n".join(txt for _ln, txt in body_lines)
    gkey = "tsx" if (language == "typescript" and rel_path.endswith(".tsx")) else language.lower()

    if gkey in ("python", "javascript", "typescript", "tsx", "java", "go", "c", "cpp"):
        try:
            src_bytes = snippet.encode("utf-8", errors="replace")
            tree = make_parser(gkey).parse(src_bytes)

            def _txt(nd: Any) -> str:
                return " ".join(
                    src_bytes[nd.start_byte : nd.end_byte].decode("utf-8", errors="replace").split()
                )[:100]

            def _walk(cur: Any, cond_ctx: list[str], depth: int) -> None:
                t = cur.type
                ln = base_line + cur.start_point[0]
                if t in ("if_statement", "elif_clause"):
                    c_nd = cur.child_by_field_name("condition")
                    c_str = _txt(c_nd) if c_nd else _txt(cur)
                    flow_steps.append(
                        {"line": ln, "depth": depth, "kind": "branch", "summary": f"If `{c_str}`"}
                    )
                    next_ctx = cond_ctx + [c_str]
                    for ch in cur.children:
                        _walk(ch, next_ctx, depth + 1)
                    return
                if t == "else_clause":
                    flow_steps.append(
                        {"line": ln, "depth": depth, "kind": "branch", "summary": "Else fallback branch"}
                    )
                    for ch in cur.children:
                        _walk(ch, cond_ctx + ["else"], depth + 1)
                    return
                if t in ("for_statement", "for_in_statement", "for_range_loop", "enhanced_for_statement", "while_statement", "do_statement"):
                    flow_steps.append(
                        {"line": ln, "depth": depth, "kind": "loop", "summary": f"Loop ({t}): `{_txt(cur)[:70]}`"}
                    )
                    for ch in cur.children:
                        _walk(ch, cond_ctx, depth + 1)
                    return
                if t in ("try_statement", "try_with_resources_statement"):
                    flow_steps.append(
                        {"line": ln, "depth": depth, "kind": "try", "summary": "Try error-handled block"}
                    )
                elif t in ("except_clause", "catch_clause", "finally_clause"):
                    flow_steps.append(
                        {"line": ln, "depth": depth, "kind": "catch", "summary": f"{t}: `{_txt(cur)[:70]}`"}
                    )
                elif t == "return_statement":
                    expr = _txt(cur)
                    cond_note = f"when {' and '.join(cond_ctx)}" if cond_ctx else "unconditional"
                    returns.append({"line": ln, "text": expr, "condition": cond_note})
                    flow_steps.append(
                        {"line": ln, "depth": depth, "kind": "return", "summary": f"Return `{expr}` ({cond_note})"}
                    )
                    return
                elif t in ("yield", "yield_expression"):
                    expr = _txt(cur)
                    yields.append({"line": ln, "text": expr})
                    flow_steps.append({"line": ln, "depth": depth, "kind": "yield", "summary": f"Yield `{expr}`"})
                    return
                elif t in ("raise_statement", "throw_statement"):
                    expr = _txt(cur)
                    cond_note = f"when {' and '.join(cond_ctx)}" if cond_ctx else "unconditional"
                    raises.append({"line": ln, "text": expr, "condition": cond_note})
                    flow_steps.append(
                        {"line": ln, "depth": depth, "kind": "raise", "summary": f"Raise/Throw `{expr}` ({cond_note})"}
                    )
                    return
                for ch in cur.children:
                    _walk(ch, cond_ctx, depth)

            _walk(tree.root_node, [], 0)
        except Exception:
            pass

    all_paths_return = any(r["condition"] == "unconditional" for r in returns) or (
        len(returns) >= 2 and any("else" in r["condition"] for r in returns)
    )
    return {
        "returns": returns,
        "yields": yields,
        "raises": raises,
        "all_paths_return": all_paths_return,
    }, flow_steps[:40]


def detect_side_effects(
    language: str, body_lines: list[tuple[int, str]]
) -> list[dict[str, Any]]:
    """Detect rule-based side effects from `data/side_effects.yaml`."""
    pack = load_yaml_pack("side_effects.yaml")
    cats = pack.get("categories", {}) or {}
    lg = language.lower()
    hits: list[dict[str, Any]] = []
    seen: set[tuple[int, str, str]] = set()

    for ln, txt in body_lines:
        stripped = txt.strip()
        if not stripped or stripped.startswith(("#", "//", "/*", "*")):
            continue
        for cat_id, spec in sorted(cats.items()):
            pats = (spec.get("patterns", {}) or {}).get(lg, [])
            for pat in pats:
                if pat in stripped:
                    key = (ln, cat_id, pat)
                    if key not in seen:
                        seen.add(key)
                        hits.append(
                            {
                                "line": ln,
                                "category": cat_id,
                                "category_label": str(spec.get("label", cat_id)),
                                "pattern": pat,
                                "possible": True,
                                "snippet": stripped[:100],
                                "label": "STATIC_INFERENCE",
                            }
                        )
    return hits


def _naming_hint(name: str) -> dict[str, Any]:
    tokens = split_code_identifier(name or "")
    verbs = load_yaml_pack("verbs.yaml").get("verbs", {}) or {}
    if not tokens:
        return {"tokens": [], "hint": "No naming tokens extracted.", "label": "STATIC_INFERENCE"}
    lead = tokens[0].lower()
    verb_desc = verbs.get(lead)
    rest = " ".join(tokens[1:]) if len(tokens) > 1 else ""
    if verb_desc:
        txt = f"Naming hint (not verified behaviour): verb `{lead}` ({verb_desc})" + (
            f" applied to `{rest}`." if rest else "."
        )
    else:
        txt = f"Naming hint (not verified behaviour): tokens `{', '.join(tokens)}`."
    return {"tokens": tokens, "verb": lead if verb_desc else None, "object": rest or None, "hint": txt, "label": "STATIC_INFERENCE"}


def build_function_lesson(
    graph: GraphIR,
    *,
    target: str,
    root_dir: Path | None = None,
    findings: list[dict[str, Any]] | None = None,
    project_card: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build deterministic 11-section A2 Function Lesson for `target`."""
    fcard = build_function_card(graph, target=target)
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    fn = nodes_by_id[str(fcard["node_id"])]
    frec = files_by_id.get(fn.file_id or "")
    rel_path = str(fcard["file"])
    body_lines = _read_body_lines(
        graph, frec, int(fcard["start_line"]), int(fcard["end_line"]), root_dir
    )

    pcard = project_card or build_project_card(graph)
    # Hub score & complexity share
    hub_score = 0.0
    for h in pcard.get("top_hubs", []):
        if h.get("node_id") == fn.id:
            hub_score = float(h.get("pagerank", 0.0))
            break
    tot_ccn = sum(max(1, m.cyclomatic) for m in graph.function_metrics) or 1
    fn_ccn = int((fcard.get("metrics") or {}).get("cyclomatic") or 1)
    ccn_share_pct = round(100.0 * fn_ccn / tot_ccn, 2)

    # Entry-point reachability over resolved edges
    ep_ids = {str(ep["node_id"]) for ep in pcard.get("entry_point_candidates", [])}
    reached_from_eps: list[str] = []
    if fn.id in ep_ids:
        reached_from_eps.append(fn.name or fn.qualified_name)
    else:
        rev_adj: dict[str, list[str]] = {}
        for e in graph.edges:
            if e.status == EdgeStatus.RESOLVED and e.dst:
                rev_adj.setdefault(e.dst, []).append(e.src)
        visited = {fn.id}
        queue = [fn.id]
        while queue:
            cur = queue.pop(0)
            for prev in sorted(rev_adj.get(cur, [])):
                if prev not in visited:
                    visited.add(prev)
                    if prev in ep_ids:
                        reached_from_eps.append(nodes_by_id[prev].name or nodes_by_id[prev].qualified_name)
                    else:
                        queue.append(prev)

    callers_res = fcard["callers_by_status"]["resolved"]
    callees_res = fcard["callees_by_status"]["resolved"]
    ep_note = (
        f", reachable from entry point(s) `{', '.join(sorted(set(reached_from_eps))[:3])}`"
        if reached_from_eps
        else ""
    )
    why_interview = (
        f"Called by {len(callers_res)} function(s){ep_note}; "
        f"contains {fn_ccn} independent decision path(s) ({ccn_share_pct:.1f}% of project complexity)."
    )

    params = _parse_params_from_signature(str(fcard["signature"]))
    inputs = _analyze_inputs(params, body_lines)
    outputs, flow_steps = _analyze_outputs_and_flow(fn.language, rel_path, body_lines)
    side_fx = detect_side_effects(fn.language, body_lines)

    # Findings overlapping this function's lines
    fn_findings: list[dict[str, Any]] = []
    for fnd in findings or []:
        if fnd.get("file") == rel_path and int(fcard["start_line"]) <= int(fnd.get("start_line", 0)) <= int(fcard["end_line"]):
            fn_findings.append(fnd)

    doc_raw = (fn.docstring or "").strip()
    doc_section = {
        "verbatim": doc_raw or "No documentation found in source.",
        "has_docstring": bool(doc_raw),
        "label": "EXTRACTED_FACT",
    }

    explain_back_checklist = [
        f"State the purpose and inputs ({', '.join(p['name'] for p in params) or 'no parameters'}).",
        f"Explain the return/output behaviour ({len(outputs['returns'])} return point(s)).",
        f"Mention side effects ({len(side_fx)} detected pattern(s)) or state that none were detected.",
        f"Identify callers ({len(callers_res)} resolved) and callees ({len(callees_res)} resolved).",
        f"Explain decision complexity ({fn_ccn} independent path(s), nesting={fcard['metrics'].get('max_nesting', 0)}).",
    ]

    return {
        "level": "function_lesson",
        "identity": {
            "node_id": fn.id,
            "name": fn.name,
            "qualified_name": fn.qualified_name,
            "signature": fcard["signature"],
            "file": rel_path,
            "start_line": fcard["start_line"],
            "end_line": fcard["end_line"],
            "language": fn.language,
            "visibility": fcard["visibility"],
            "is_test": fn.is_test,
            "label": "EXTRACTED_FACT",
        },
        "author_docs": doc_section,
        "name_suggestion": _naming_hint(fn.name or fn.qualified_name),
        "inputs": inputs,
        "outputs": outputs,
        "flow": {
            "cyclomatic": fn_ccn,
            "plain_complexity": f"A function with {fn_ccn} independent decision path(s).",
            "max_nesting": fcard["metrics"].get("max_nesting", 0),
            "steps": flow_steps,
            "label": "EXTRACTED_FACT",
        },
        "side_effects": side_fx,
        "relationships": {
            "callers_by_status": fcard["callers_by_status"],
            "callees_by_status": fcard["callees_by_status"],
            "test_links": fcard["test_links"],
            "label": "STATIC_INFERENCE",
        },
        "importance": {
            "hub_pagerank": hub_score,
            "fan_in": len(callers_res),
            "fan_out": len(callees_res),
            "reachable_from_entry_points": sorted(set(reached_from_eps)),
            "complexity_share_pct": ccn_share_pct,
            "why_interview": why_interview,
            "label": "STATIC_INFERENCE",
        },
        "things_to_check": fn_findings,
        "explain_it_back": {
            "prompt": f"Explain in 3–5 sentences what `{fn.qualified_name}` does, what it calls, and any side effects or edge cases.",
            "checklist": explain_back_checklist,
        },
        "source_lines": [{"line": ln, "text": txt} for ln, txt in body_lines],
    }


def build_class_lesson(
    graph: GraphIR,
    *,
    target: str,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Build deterministic A2 Class Lesson (methods, inheritance, instantiators, fields)."""
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    classes = [n for n in graph.nodes if n.kind == NodeKind.CLASS]
    cls_node = next(
        (n for n in classes if n.id == target or n.qualified_name == target or n.name == target),
        None,
    )
    if cls_node is None:
        raise ValueError(f"Class target not found in graph: '{target}'")

    frec = files_by_id.get(cls_node.file_id or "")
    rel_path = frec.repo_rel_path if frec else ""
    methods = sorted(
        (
            nodes_by_id[e.dst]
            for e in graph.edges
            if e.kind == EdgeKind.CONTAINS and e.src == cls_node.id and e.dst in nodes_by_id
        ),
        key=lambda n: (n.start_line, n.qualified_name),
    )

    bases: list[str] = []
    subclasses: list[str] = []
    instantiators: list[dict[str, Any]] = []
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind in (EdgeKind.INHERITS, EdgeKind.IMPLEMENTS):
            if e.src == cls_node.id:
                bases.append(nodes_by_id[e.dst].qualified_name if e.dst in nodes_by_id else (e.target_name or ""))
            elif e.dst == cls_node.id and e.src in nodes_by_id:
                subclasses.append(nodes_by_id[e.src].qualified_name)
        elif e.kind == EdgeKind.CALLS and e.dst == cls_node.id and e.src in nodes_by_id:
            src_n = nodes_by_id[e.src]
            sf = files_by_id.get(src_n.file_id or "")
            instantiators.append(
                {
                    "node_id": src_n.id,
                    "qualified_name": src_n.qualified_name,
                    "file": sf.repo_rel_path if sf else "",
                    "line": e.call_site.start_line if e.call_site else src_n.start_line,
                }
            )

    # Extract fields assigned via `self.<x> =` or `this.<x> =` inside class span
    body_lines = _read_body_lines(
        graph, frec, int(cls_node.start_line), int(cls_node.end_line), root_dir
    )
    fields_found: list[str] = []
    for _ln, txt in body_lines:
        for m in re.finditer(r"\b(?:self|this)\.([A-Za-z_][A-Za-z0-9_]*)\s*=", txt):
            if m.group(1) not in fields_found:
                fields_found.append(m.group(1))

    return {
        "level": "class_lesson",
        "node_id": cls_node.id,
        "name": cls_node.name,
        "qualified_name": cls_node.qualified_name,
        "file": rel_path,
        "start_line": cls_node.start_line,
        "end_line": cls_node.end_line,
        "language": cls_node.language,
        "docstring": (cls_node.docstring or "").strip() or "No documentation found in source.",
        "bases": bases,
        "subclasses": subclasses,
        "fields": fields_found,
        "methods": [
            {
                "node_id": m.id,
                "name": m.name,
                "qualified_name": m.qualified_name,
                "signature": m.signature,
                "start_line": m.start_line,
            }
            for m in methods
        ],
        "instantiators": instantiators,
        "label": "EXTRACTED_FACT",
    }
