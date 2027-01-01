"""Deterministic AST, control-flow, and source-grounded explanation builder (zero LLM)."""

from __future__ import annotations

import ast
import builtins
import re
import textwrap
from pathlib import Path
from typing import Any

from repolens.adapters.ts_utils import make_parser
from repolens.comprehend.source import read_source, source_lines
from repolens.evidence.paths import node_display_label
from repolens.graph.enums import EdgeKind, EdgeStatus, ParseStatus
from repolens.graph.ir import FileRecord, FunctionMetricsRecord, GraphIR, NodeRecord
from repolens.retrieve.bm25 import RetrievalIndex

_PY_BUILTINS: frozenset[str] = frozenset(dir(builtins))


def read_node_source(
    graph: GraphIR,
    index: RetrievalIndex,
    node: NodeRecord,
    *,
    root_dir: Path | None = None,
) -> tuple[str, bool, str]:
    """Return `(source_text, verified_from_disk, rel_path)` for a graph node."""
    files_by_id = {f.id: f for f in graph.files}
    frec = files_by_id.get(node.file_id or "")
    rel_path = frec.repo_rel_path if frec is not None else ""

    raw = read_source(graph, rel_path, root_dir)
    if raw is not None:
        sb = int(node.start_byte or 0)
        eb = int(node.end_byte or 0)
        if eb > sb and eb <= len(raw):
            return raw[sb:eb].decode("utf-8", errors="replace"), True, rel_path
        lines = raw.decode("utf-8", errors="replace").splitlines()
        sl = max(1, int(node.start_line or 1))
        el = max(sl, int(node.end_line or sl))
        if sl <= len(lines):
            return "\n".join(lines[sl - 1 : el]), True, rel_path

    doc_idx = index.doc_idx_by_node.get(node.id)
    if doc_idx is not None and 0 <= doc_idx < len(index.docs):
        body = index.docs[doc_idx].body or ""
        if body:
            return body, False, rel_path

    return (node.signature or node.qualified_name or ""), False, rel_path


def read_line_context(
    graph: GraphIR,
    rel_path: str,
    line_no: int | None,
    *,
    root_dir: Path | None = None,
    max_len: int = 130,
) -> str:
    """Return stripped single-line source snippet at `rel_path:line_no`, or empty string."""
    if not rel_path or not line_no or line_no < 1:
        return ""
    lines = source_lines(graph, rel_path, root_dir)
    if lines is None:
        return ""
    if line_no > len(lines):
        return ""
    txt = lines[line_no - 1].strip()
    if len(txt) > max_len:
        txt = txt[: max_len - 1].rstrip() + "…"
    return txt


def _clean_expr(node: ast.AST | None, *, max_len: int = 72) -> str:
    if node is None:
        return ""
    try:
        txt = ast.unparse(node).strip()
    except Exception:
        return ""
    txt = re.sub(r"\s+", " ", txt)
    if len(txt) > max_len:
        txt = txt[: max_len - 1].rstrip() + "…"
    return txt


def _call_name(call_node: ast.Call) -> str:
    fn = call_node.func
    if isinstance(fn, ast.Name):
        return fn.id
    if isinstance(fn, ast.Attribute):
        root = _clean_expr(fn.value, max_len=28)
        return f"{root}.{fn.attr}" if root else fn.attr
    return _clean_expr(fn, max_len=36)


def _strip_docstring_stmt(body: list[ast.stmt]) -> tuple[str, list[ast.stmt]]:
    if not body:
        return "", body
    first = body[0]
    if (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        return first.value.value.strip(), body[1:]
    return "", body


def _collect_calls_in_subtree(node: ast.AST) -> list[str]:
    names: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            nm = _call_name(sub)
            if nm and nm not in names:
                names.append(nm)
    return names


def _analyze_python_function(
    src: str,
    node: NodeRecord,
) -> dict[str, Any] | None:
    dedented = textwrap.dedent(src).lstrip("\n")
    if not dedented.strip():
        return None
    try:
        mod = ast.parse(dedented)
    except SyntaxError:
        return None

    fn_ast = next(
        (
            n
            for n in mod.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        ),
        None,
    )
    if fn_ast is None:
        return None

    params: list[str] = []
    for arg in list(fn_ast.args.posonlyargs) + list(fn_ast.args.args):
        ann = f": {_clean_expr(arg.annotation, max_len=32)}" if arg.annotation else ""
        params.append(f"{arg.arg}{ann}")
    if fn_ast.args.vararg:
        params.append(f"*{fn_ast.args.vararg.arg}")
    for arg in fn_ast.args.kwonlyargs:
        ann = f": {_clean_expr(arg.annotation, max_len=32)}" if arg.annotation else ""
        params.append(f"{arg.arg}{ann}")
    if fn_ast.args.kwarg:
        params.append(f"**{fn_ast.args.kwarg.arg}")

    ret_ann = _clean_expr(fn_ast.returns, max_len=48) if fn_ast.returns else ""
    doc_inline, stmts = _strip_docstring_stmt(list(fn_ast.body))

    steps: list[str] = []
    returns: list[str] = []
    raises: list[str] = []
    yields: list[str] = []
    all_calls: list[str] = []

    for sub in ast.walk(fn_ast):
        if isinstance(sub, ast.Call):
            cnm = _call_name(sub)
            if cnm and cnm not in all_calls:
                all_calls.append(cnm)
        elif isinstance(sub, ast.Return):
            rtxt = _clean_expr(sub.value) if sub.value is not None else "None"
            if rtxt and rtxt not in returns:
                returns.append(rtxt)
        elif isinstance(sub, ast.Raise) and sub.exc is not None:
            etxt = _clean_expr(sub.exc)
            if etxt and etxt not in raises:
                raises.append(etxt)
        elif isinstance(sub, (ast.Yield, ast.YieldFrom)):
            ytxt = _clean_expr(sub.value) if sub.value is not None else "value"
            if ytxt and ytxt not in yields:
                yields.append(ytxt)

    def _describe_stmt(stmt: ast.stmt) -> str:
        if isinstance(stmt, ast.If):
            cond = _clean_expr(stmt.test, max_len=58)
            inner_calls = _collect_calls_in_subtree(ast.Module(body=stmt.body, type_ignores=[]))[:2]
            tail = ""
            if len(stmt.body) == 1 and isinstance(stmt.body[0], ast.Return):
                tail = f" (early return `{_clean_expr(stmt.body[0].value, max_len=38) or 'None'}`)"
            elif len(stmt.body) == 1 and isinstance(stmt.body[0], ast.Raise):
                tail = f" (raises `{_clean_expr(stmt.body[0].exc, max_len=38)}`)"
            elif inner_calls:
                tail = f" (invokes {', '.join(f'`{c}`' for c in inner_calls)})"
            elif stmt.orelse:
                tail = " with an `else` fallback branch"
            return f"Evaluates guard/branch `if {cond}`{tail}"
        if isinstance(stmt, (ast.For, ast.AsyncFor)):
            tgt = _clean_expr(stmt.target, max_len=28)
            it_expr = _clean_expr(stmt.iter, max_len=48)
            inner_ops: list[str] = []
            for sub in stmt.body[:4]:
                if isinstance(sub, ast.If):
                    inner_ops.append(f"filters on `{_clean_expr(sub.test, max_len=36)}`")
                elif isinstance(sub, ast.Call) or (isinstance(sub, ast.Expr) and isinstance(sub.value, ast.Call)):
                    c_node = sub.value if isinstance(sub, ast.Expr) else sub
                    inner_ops.append(f"invokes `{_call_name(c_node)}`")  # type: ignore[arg-type]
                elif isinstance(sub, ast.Assign):
                    inner_ops.append(f"updates `{_clean_expr(sub.targets[0], max_len=24)}`")
            if not inner_ops:
                ic = _collect_calls_in_subtree(ast.Module(body=stmt.body, type_ignores=[]))[:2]
                if ic:
                    inner_ops.append(f"delegates to {', '.join(f'`{c}`' for c in ic)}")
            detail = f" to {'; '.join(inner_ops[:2])}" if inner_ops else ""
            return f"Iterates over `{it_expr}` (as `{tgt}`){detail}"
        if isinstance(stmt, ast.While):
            cond = _clean_expr(stmt.test, max_len=48)
            ic = _collect_calls_in_subtree(ast.Module(body=stmt.body, type_ignores=[]))[:3]
            detail = f" using {', '.join(f'`{c}`' for c in ic)}" if ic else ""
            return f"Processes worklist while `{cond}`{detail}"
        if isinstance(stmt, ast.Try):
            handlers = ", ".join(
                f"`{_clean_expr(h.type, max_len=28) or 'Exception'}`" for h in stmt.handlers[:3]
            )
            try_calls = _collect_calls_in_subtree(ast.Module(body=stmt.body, type_ignores=[]))[:2]
            c_txt = f" around {', '.join(f'`{c}`' for c in try_calls)}" if try_calls else ""
            return f"Runs guarded `try` block{c_txt}" + (f" with fallback on {handlers}" if handlers else "")
        if isinstance(stmt, (ast.With, ast.AsyncWith)):
            items = ", ".join(f"`{_clean_expr(it.context_expr, max_len=42)}`" for it in stmt.items[:2])
            return f"Manages context {items}"
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            return f"Executes `{_clean_expr(stmt.value, max_len=64)}`"
        if isinstance(stmt, ast.Return):
            val = _clean_expr(stmt.value, max_len=56) if stmt.value is not None else "None"
            return f"Returns `{val}`"
        if isinstance(stmt, ast.Raise) and stmt.exc is not None:
            return f"Raises `{_clean_expr(stmt.exc, max_len=56)}`"
        return ""

    # Detect higher-level algorithmic patterns before building low-level steps
    algo_summary = ""
    algo_why = ""
    # Pattern 1: Iterative worklist / stack traversal
    while_nodes = [s for s in stmts if isinstance(s, ast.While)]
    if while_nodes:
        wn = while_nodes[0]
        w_calls = _collect_calls_in_subtree(wn)
        if any(c.endswith((".pop", ".popleft")) for c in w_calls) and any(
            c.endswith((".extend", ".append", ".add")) for c in w_calls
        ):
            # Look for isinstance type filter and traversed container tuples inside loop
            matched_types: list[str] = []
            container_attrs: list[str] = []
            for sub in ast.walk(wn):
                if isinstance(sub, ast.Call) and _call_name(sub) == "isinstance" and len(sub.args) >= 2:
                    t_str = _clean_expr(sub.args[1], max_len=72)
                    if t_str and t_str not in matched_types:
                        matched_types.append(t_str)
                elif isinstance(sub, ast.For) and isinstance(sub.iter, ast.Tuple):
                    vals = [
                        str(elt.value)
                        for elt in sub.iter.elts
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                    ]
                    if vals:
                        container_attrs.extend(vals)
            seed_expr = _clean_expr(stmts[0].value if isinstance(stmts[0], (ast.Assign, ast.AnnAssign)) else None, max_len=36)
            type_desc = f"matching `{matched_types[0]}`" if matched_types else "matching its filter criteria"
            if container_attrs:
                attr_list = ", ".join(f"`{a}`" for a in container_attrs[:6])
                algo_summary = (
                    "Performs an iterative depth-first (stack-based) traversal without recursion"
                    + (f" starting from `{params[0].split(':')[0]}`" if params else "")
                    + f", collecting nodes {type_desc}."
                )
                algo_why = (
                    f"Instead of walking every expression subtree, it selectively descends only into {attr_list} child containers, "
                    "keeping traversal focused on structural statements while avoiding unnecessary expression-node recursion."
                )
            else:
                algo_summary = (
                    f"Performs an iterative worklist traversal ({', '.join(f'`{c}`' for c in w_calls[:3])}), "
                    f"collecting items {type_desc}"
                    + (f" (initialized via `{seed_expr}`)." if seed_expr else ".")
                )

    # Pattern 2: Byte-slice decoding / safe parsing pipeline
    if not algo_summary and any(".decode(" in c or "ast.parse" in c or "json.loads" in c or "yaml.safe_load" in c for c in all_calls):
        parse_ops = [c for c in all_calls if any(k in c for k in (".decode", "parse", "loads", "safe_load"))]
        if any(isinstance(s, ast.Try) for s in stmts):
            algo_summary = (
                f"Safely parses/decodes input using {', '.join(f'`{o}`' for o in parse_ops[:2])} "
                "with explicit validation and structured fallback handling on syntax/parse failures."
            )
        else:
            algo_summary = (
                f"Transforms/decodes input bytes or text directly via {', '.join(f'`{o}`' for o in parse_ops[:2])}."
            )

    # Pattern 3: Collection filtering / normalization / mapping loop
    if not algo_summary:
        for_nodes = [s for s in stmts if isinstance(s, (ast.For, ast.AsyncFor))]
        if for_nodes:
            fn0 = for_nodes[0]
            has_branch = any(isinstance(sub, ast.If) for sub in fn0.body)
            loop_calls = _collect_calls_in_subtree(fn0)[:3]
            if has_branch:
                algo_summary = (
                    f"Scans `{_clean_expr(fn0.iter, max_len=44)}`, evaluates conditional rules on each element"
                    + (f" using {', '.join(f'`{c}`' for c in loop_calls)}" if loop_calls else "")
                    + ", and builds the filtered/normalized output."
                )

    for st in stmts:
        desc = _describe_stmt(st)
        if desc and desc not in steps:
            steps.append(desc)
        if len(steps) >= 6:
            break

    is_async = isinstance(fn_ast, ast.AsyncFunctionDef)
    return {
        "language": "python",
        "is_async": is_async,
        "docstring": (node.docstring or doc_inline or "").strip(),
        "params": params,
        "return_annotation": ret_ann,
        "algo_summary": algo_summary,
        "algo_why": algo_why,
        "steps": steps,
        "returns": returns[:4],
        "yields": yields[:3],
        "raises": raises[:3],
        "ast_calls": all_calls,
    }


def _analyze_ts_function(src: str, language: str) -> dict[str, Any] | None:
    gkey = "tsx" if language == "typescript" else language
    if gkey not in ("javascript", "typescript", "tsx", "java", "go", "c", "cpp"):
        return None
    try:
        tree = make_parser(gkey).parse(src.encode("utf-8", errors="replace"))
    except Exception:
        return None

    raw = src.encode("utf-8", errors="replace")
    steps: list[str] = []
    returns: list[str] = []
    calls: list[str] = []

    def _txt(n: Any, limit: int = 56) -> str:
        t = raw[n.start_byte : n.end_byte].decode("utf-8", errors="replace")
        t = re.sub(r"\s+", " ", t).strip()
        return t[: limit - 1].rstrip() + "…" if len(t) > limit else t

    stack = [tree.root_node]
    while stack:
        nd = stack.pop()
        nt = nd.type
        if nt in ("call_expression", "method_invocation"):
            fn_nd = nd.child_by_field_name("function") or nd.child_by_field_name("name")
            if fn_nd is not None:
                cn = _txt(fn_nd, 40)
                if cn and cn not in calls:
                    calls.append(cn)
        elif nt == "if_statement" and len(steps) < 6:
            cond = nd.child_by_field_name("condition")
            if cond is not None:
                steps.append(f"Branches on condition `{_txt(cond, 48)}`")
        elif nt in ("for_statement", "for_in_statement", "while_statement", "enhanced_for_statement") and len(steps) < 6:
            steps.append(f"Loops via `{nt.replace('_', ' ')}`")
        elif nt in ("try_statement",) and len(steps) < 6:
            steps.append("Executes `try/catch` error handling block")
        elif nt == "return_statement":
            rtxt = _txt(nd, 58)
            if rtxt and rtxt not in returns:
                returns.append(rtxt)
        for ch in reversed(nd.children):
            stack.append(ch)

    return {
        "language": language,
        "is_async": False,
        "docstring": "",
        "params": [],
        "return_annotation": "",
        "steps": steps,
        "returns": returns[:3],
        "yields": [],
        "raises": [],
        "ast_calls": calls,
    }


def _categorize_calls(
    graph: GraphIR,
    node: NodeRecord,
    ast_calls: list[str],
    files_by_id: dict[str, FileRecord],
    nodes_by_id: dict[str, NodeRecord],
) -> dict[str, Any]:
    """Separate project-defined callees, external/library calls, builtins, and unresolved calls."""
    project_calls: list[dict[str, Any]] = []
    ambiguous_calls: list[dict[str, Any]] = []
    unresolved_edges: list[dict[str, Any]] = []
    builtin_calls: list[str] = []
    external_calls: list[str] = []
    method_or_other_calls: list[str] = []
    seen_targets: set[str] = set()

    relevant = (e for e in graph.edges if e.src == node.id and e.kind in (EdgeKind.CALLS, EdgeKind.REFERENCES))
    for e in sorted(relevant, key=lambda x: (x.kind.value, x.id)):
        cs_line = e.call_site.start_line if e.call_site else None
        cs_file = ""
        if e.call_site and e.call_site.file_id in files_by_id:
            cs_file = files_by_id[e.call_site.file_id].repo_rel_path
        elif node.file_id in files_by_id:
            cs_file = files_by_id[node.file_id].repo_rel_path

        if e.status == EdgeStatus.RESOLVED and e.dst and e.dst in nodes_by_id:
            dst_nd = nodes_by_id[e.dst]
            dst_file = files_by_id[dst_nd.file_id].repo_rel_path if dst_nd.file_id in files_by_id else ""
            project_calls.append(
                {
                    "node_id": dst_nd.id,
                    "name": dst_nd.name or dst_nd.qualified_name,
                    "qualified_name": dst_nd.qualified_name,
                    "file": dst_file,
                    "start_line": dst_nd.start_line,
                    "call_site_line": cs_line,
                    "call_site_file": cs_file,
                    "status": "resolved",
                }
            )
            seen_targets.add((dst_nd.name or "").lower())
        elif e.status == EdgeStatus.AMBIGUOUS:
            ambiguous_calls.append(
                {
                    "target": e.target_name or "(ambiguous)",
                    "candidate_count": e.candidate_count,
                    "candidates": [node_display_label(c, nodes_by_id) for c in e.candidates[:4]],
                    "call_site_line": cs_line,
                    "call_site_file": cs_file,
                    "status": "ambiguous",
                }
            )
            if e.target_name:
                seen_targets.add(e.target_name.split(".")[-1].lower())
        elif e.status in (EdgeStatus.UNRESOLVED, EdgeStatus.DYNAMIC):
            tname = e.target_name or "(dynamic)"
            short_t = tname.split(".")[-1]
            if "." not in tname and tname in _PY_BUILTINS:
                if tname not in builtin_calls:
                    builtin_calls.append(tname)
                seen_targets.add(tname.lower())
            elif "." in tname and short_t in {
                "append", "extend", "pop", "get", "items", "keys", "values",
                "add", "update", "strip", "lstrip", "rstrip", "split", "rsplit",
                "join", "lower", "upper", "startswith", "endswith", "replace",
                "encode", "decode", "splitlines", "sort", "setdefault",
            }:
                if tname not in method_or_other_calls:
                    method_or_other_calls.append(tname)
                seen_targets.add(short_t.lower())
            else:
                unresolved_edges.append(
                    {
                        "target": tname,
                        "call_site_line": cs_line,
                        "call_site_file": cs_file,
                        "status": e.status.value,
                    }
                )
                if e.target_name:
                    seen_targets.add(e.target_name.split(".")[-1].lower())

    # Inspect file's external/stdlib imports so we recognize `ast.parse` vs builtins
    ext_imports: set[str] = set()
    if node.file_id:
        for e in graph.edges:
            if e.kind == EdgeKind.IMPORTS and e.call_site and e.call_site.file_id == node.file_id and e.target_name:
                ext_imports.add(e.target_name.split(".")[0].lower())

    for cname in ast_calls:
        short = cname.split(".")[-1].lower()
        root = cname.split(".")[0].lower()
        if short in seen_targets or cname.lower() in seen_targets:
            continue
        if "." not in cname and cname in _PY_BUILTINS:
            if cname not in builtin_calls:
                builtin_calls.append(cname)
        elif root in ext_imports or root in {"ast", "json", "re", "math", "time", "pathlib", "sqlite3", "os", "sys"}:
            if cname not in external_calls:
                external_calls.append(cname)
        else:
            if cname not in method_or_other_calls:
                method_or_other_calls.append(cname)

    return {
        "project_calls": project_calls,
        "ambiguous_calls": ambiguous_calls,
        "external_calls": external_calls,
        "builtin_calls": builtin_calls,
        "method_or_other_calls": method_or_other_calls,
        "unresolved_calls": unresolved_edges,
    }


def explain_function_implementation(
    graph: GraphIR,
    index: RetrievalIndex,
    node: NodeRecord,
    *,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Build a source-and-AST grounded explanation of what a function does and how it works."""
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    metrics = next((m for m in graph.function_metrics if m.node_id == node.id), None)
    frec = files_by_id.get(node.file_id or "")
    rel_path = frec.repo_rel_path if frec is not None else ""
    src, verified, _ = read_node_source(graph, index, node, root_dir=root_dir)

    parsed: dict[str, Any] | None = None
    if node.language.lower() == "python":
        parsed = _analyze_python_function(src, node)
    if parsed is None:
        parsed = _analyze_ts_function(src, node.language.lower())

    steps = list(parsed["steps"]) if parsed else []
    returns = list(parsed["returns"]) if parsed else []
    yields = list(parsed["yields"]) if parsed else []
    raises = list(parsed["raises"]) if parsed else []
    ast_calls = list(parsed["ast_calls"]) if parsed else []
    params = list(parsed["params"]) if parsed else []
    ret_ann = str(parsed["return_annotation"]) if parsed else ""

    if not params and node.signature and "(" in node.signature:
        inside = node.signature.split("(", 1)[1].rsplit(")", 1)[0].strip()
        if inside:
            params = [p.strip() for p in inside.split(",") if p.strip()]

    call_groups = _categorize_calls(graph, node, ast_calls, files_by_id, nodes_by_id)
    doc_clean = ((parsed.get("docstring") if parsed else None) or node.docstring or "").strip()
    doc_first = " ".join(doc_clean.splitlines()[:2]).strip() if doc_clean else ""

    # Synthesize algorithmic & caller-context explanation (never just a statement inventory)
    name = node.name or node.qualified_name
    inputs_txt = (
        f"Accepts {', '.join(f'`{p}`' for p in params[:6])}"
        + (f" (+{len(params) - 6} more)" if len(params) > 6 else "")
        if params
        else "Takes no explicit parameters"
    )
    if ret_ann:
        inputs_txt += f" and is annotated to return `{ret_ann}`"
    inputs_txt += "."

    algo_summary = str((parsed or {}).get("algo_summary") or "")
    algo_why = str((parsed or {}).get("algo_why") or "")

    # Inspect direct callers and how callers use this function's output
    direct_caller_nodes: list[NodeRecord] = []
    seen_dc: set[str] = set()
    caller_call_lines: dict[str, tuple[str, int | None]] = {}
    for e in sorted(graph.edges, key=lambda x: x.id):
        if (
            e.dst == node.id
            and e.kind == EdgeKind.CALLS
            and e.status == EdgeStatus.RESOLVED
            and e.src in nodes_by_id
            and e.src not in seen_dc
        ):
            seen_dc.add(e.src)
            cnd = nodes_by_id[e.src]
            direct_caller_nodes.append(cnd)
            cf = files_by_id[e.call_site.file_id].repo_rel_path if (e.call_site and e.call_site.file_id in files_by_id) else (files_by_id[cnd.file_id].repo_rel_path if cnd.file_id in files_by_id else "")
            cl = e.call_site.start_line if e.call_site else None
            caller_call_lines[cnd.id] = (cf, cl)

    direct_callers = sorted({c.name or c.qualified_name for c in direct_caller_nodes})
    caller_usage_note = ""
    impl_callers = [c for c in direct_caller_nodes if not c.is_test]
    lead_caller = impl_callers[0] if impl_callers else (direct_caller_nodes[0] if direct_caller_nodes else None)
    if lead_caller is not None:
        cf, cl = caller_call_lines.get(lead_caller.id, ("", None))
        cs_snip = read_line_context(graph, cf, cl, root_dir=root_dir)
        lead_doc = ((lead_caller.docstring or "").strip().splitlines()[0].rstrip(".")) if (lead_caller.docstring or "").strip() else ""
        if cs_snip:
            caller_usage_note = (
                f"It is used by `{lead_caller.name or lead_caller.qualified_name}` (`{cf}:{cl or lead_caller.start_line}`, via `{cs_snip}`)"
                + (f" — {lead_doc}." if lead_doc else ".")
            )
        else:
            caller_usage_note = (
                f"It is directly called by `{lead_caller.name or lead_caller.qualified_name}` (`{cf}:{lead_caller.start_line}`)."
            )
        if len(direct_callers) > 1:
            others = ", ".join(f"`{c}`" for c in direct_callers if c != (lead_caller.name or lead_caller.qualified_name))[:3]
            if others:
                caller_usage_note += f" Also called by {len(direct_callers) - 1} other function(s)."

    sentences: list[str] = []
    if doc_first:
        sentences.append(f"`{name}` (`{rel_path}:{node.start_line}-{node.end_line}`) — {doc_first.rstrip('.')}.")
    else:
        sentences.append(
            f"`{name}` is a {node.language} {node.kind.value} in `{rel_path}:{node.start_line}-{node.end_line}` ({inputs_txt.rstrip('.')})."
        )

    if algo_summary:
        sentences.append(algo_summary)
    elif call_groups["project_calls"]:
        pnames = ", ".join(f"`{c['name']}`" for c in call_groups["project_calls"][:4])
        sentences.append(f"To accomplish this, it coordinates calls to {pnames}.")
    else:
        flow_steps = [s for s in steps if not (returns and s.startswith("Returns "))]
        if flow_steps:
            lead_steps = "; ".join(s[0].lower() + s[1:] for s in flow_steps[:3])
            sentences.append(f"Its implementation {lead_steps}.")

    if algo_why:
        sentences.append(algo_why)

    if yields:
        sentences.append(f"Produces values incrementally by yielding `{yields[0]}`.")
    elif returns and not algo_why:
        if len(returns) == 1 and not any(returns[0] in s for s in sentences):
            sentences.append(f"It returns `{returns[0]}` to the caller.")
        elif len(returns) > 1:
            sentences.append(
                f"Depending on control flow, it returns {', '.join(f'`{r}`' for r in returns[:3])}."
            )
    if raises:
        sentences.append(f"Raises {', '.join(f'`{r}`' for r in raises[:2])} on invalid conditions.")

    if caller_usage_note:
        sentences.append(caller_usage_note)
    elif not node.is_test:
        sentences.append("No direct static callers were resolved in the call graph (may be an entry point, callback, or dynamically invoked).")

    if frec and frec.parse_status == ParseStatus.PARTIAL:
        sentences.append("Note: this file had syntax errors (partial parse), so AST details may be incomplete.")

    return {
        "purpose": doc_first or algo_summary or (steps[0] if steps else f"Implements `{node.signature or name}`."),
        "algorithm": algo_summary,
        "rationale": algo_why,
        "caller_usage": caller_usage_note,
        "inputs": inputs_txt,
        "processing_steps": steps,
        "output": (
            f"Yields {', '.join(f'`{y}`' for y in yields)}"
            if yields
            else (
                f"Returns {', '.join(f'`{r}`' for r in returns)}"
                if returns
                else "Returns `None` / performs in-place state updates or side effects."
            )
        ),
        "call_groups": call_groups,
        "direct_callers": direct_callers,
        "metrics": _complexity_summary_dict(metrics, node),
        "prose": " ".join(sentences),
        "source_verified": verified,
        "has_docstring": bool(doc_clean),
    }


def _complexity_summary_dict(metrics: FunctionMetricsRecord | None, node: NodeRecord) -> dict[str, Any]:
    ccn = metrics.cyclomatic if metrics else 1
    nest = metrics.max_nesting if metrics else 0
    branches = metrics.branch_count if metrics else 0
    rets = metrics.return_count if metrics else 0
    params = metrics.param_count if metrics else 0
    calls = metrics.call_count if metrics else 0
    loc = metrics.loc_code if metrics else max(1, (node.end_line or node.start_line or 1) - (node.start_line or 1) + 1)

    reasons: list[str] = []
    if branches >= 8:
        reasons.append(f"{branches} decision branches")
    elif branches >= 3:
        reasons.append(f"{branches} branches")
    if nest >= 4:
        reasons.append(f"deep nesting (depth {nest})")
    elif nest >= 2:
        reasons.append(f"nesting depth {nest}")
    if calls >= 15:
        reasons.append(f"{calls} calls")
    if loc >= 60:
        reasons.append(f"{loc} code lines")
    if not reasons:
        reasons.append(f"CCN={ccn}, {loc} code lines")

    return {
        "cyclomatic": ccn,
        "max_nesting": nest,
        "branch_count": branches,
        "return_count": rets,
        "param_count": params,
        "call_count": calls,
        "loc": loc,
        "why_complex": ", ".join(reasons),
    }


def summarize_test_function(
    graph: GraphIR,
    index: RetrievalIndex,
    test_node: NodeRecord,
    *,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Inspect a test function's AST/source to explain what it tests, checks, and covers."""
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    rel_path = files_by_id[test_node.file_id].repo_rel_path if test_node.file_id in files_by_id else ""
    src, _, _ = read_node_source(graph, index, test_node, root_dir=root_dir)

    assertions: list[str] = []
    covered_targets: list[str] = []
    inputs_notes: list[str] = []

    for e in graph.edges:
        if (
            e.src == test_node.id
            and e.status == EdgeStatus.RESOLVED
            and e.dst in nodes_by_id
            and e.kind in (EdgeKind.TESTS, EdgeKind.CALLS)
        ):
            t_nd = nodes_by_id[e.dst]
            if not t_nd.is_test:
                    lbl = t_nd.qualified_name or t_nd.name
                    if lbl and lbl not in covered_targets:
                        covered_targets.append(lbl)

    if test_node.language.lower() == "python":
        dedented = textwrap.dedent(src).lstrip("\n")
        try:
            mod = ast.parse(dedented)
            fn_ast = next((n for n in mod.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
            if fn_ast is not None:
                for arg in fn_ast.args.args:
                    if arg.arg not in ("self", "cls"):
                        inputs_notes.append(arg.arg)
                for sub in ast.walk(fn_ast):
                    if isinstance(sub, ast.Assert):
                        atxt = _clean_expr(sub.test, max_len=68)
                        if atxt and atxt not in assertions:
                            assertions.append(f"`assert {atxt}`")
                    elif isinstance(sub, ast.With):
                        for item in sub.items:
                            ctx = _clean_expr(item.context_expr, max_len=56)
                            if "raises" in ctx and ctx not in assertions:
                                assertions.append(f"`{ctx}`")
        except SyntaxError:
            pass

    if not assertions:
        for ln in src.splitlines():
            s = ln.strip()
            if s.startswith(("assert ", "expect(", "self.assert", "assertEqual")):
                assertions.append(f"`{s[:68]}`")
                if len(assertions) >= 3:
                    break

    doc_first = ((test_node.docstring or "").strip().splitlines()[0].rstrip(".")) if (test_node.docstring or "").strip() else ""
    parts: list[str] = []
    if doc_first:
        parts.append(f"{doc_first}.")
    elif covered_targets:
        parts.append(f"Exercises {', '.join(f'`{t}`' for t in covered_targets[:3])}.")
    if inputs_notes:
        parts.append(f"Uses fixture/input parameter(s) {', '.join(f'`{x}`' for x in inputs_notes[:4])}.")
    if assertions:
        parts.append(f"Verifies {', '.join(assertions[:3])}.")
    if not parts:
        parts.append(f"Defined at `{rel_path}:{test_node.start_line}-{test_node.end_line}`.")

    return {
        "node_id": test_node.id,
        "name": test_node.name or test_node.qualified_name,
        "qualified_name": test_node.qualified_name,
        "file": rel_path,
        "start_line": test_node.start_line,
        "end_line": test_node.end_line,
        "covered_targets": covered_targets[:6],
        "assertions": assertions[:4],
        "inputs": inputs_notes[:4],
        "explanation": " ".join(parts),
    }


def build_execution_flow(
    graph: GraphIR,
    target_node: NodeRecord,
    *,
    max_items: int = 8,
) -> dict[str, Any]:
    """Construct an ordered static call flow around `target_node` (direct callers -> target -> callees -> 2-hop)."""
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}

    def _brief_node(nid: str, role: str, via_line: int | None = None, via_file: str = "") -> dict[str, Any]:
        nd = nodes_by_id[nid]
        fp = files_by_id[nd.file_id].repo_rel_path if nd.file_id in files_by_id else ""
        return {
            "role": role,
            "node_id": nd.id,
            "name": nd.name or nd.qualified_name,
            "qualified_name": nd.qualified_name,
            "file": fp,
            "start_line": nd.start_line,
            "end_line": nd.end_line,
            "call_site_file": via_file,
            "call_site_line": via_line,
        }

    direct_callers: list[dict[str, Any]] = []
    seen_callers: set[str] = set()
    direct_callees: list[dict[str, Any]] = []
    seen_callees: set[str] = set()

    call_edges = [e for e in graph.edges if e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED]
    by_src: dict[str, list[Any]] = {}
    by_dst: dict[str, list[Any]] = {}
    for e in sorted(call_edges, key=lambda x: x.id):
        by_src.setdefault(e.src, []).append(e)
        if e.dst:
            by_dst.setdefault(e.dst, []).append(e)
    direct_edges = [*by_src.get(target_node.id, []), *by_dst.get(target_node.id, [])]
    for e in sorted(direct_edges, key=lambda x: (x.call_site.start_line if x.call_site else 0, x.id)):
        cs_f = files_by_id[e.call_site.file_id].repo_rel_path if (e.call_site and e.call_site.file_id in files_by_id) else ""
        cs_l = e.call_site.start_line if e.call_site else None
        if e.dst == target_node.id and e.src in nodes_by_id and e.src not in seen_callers and e.src != target_node.id:
            seen_callers.add(e.src)
            direct_callers.append(_brief_node(e.src, "direct_caller", cs_l, cs_f))
        if e.src == target_node.id and e.dst in nodes_by_id and e.dst not in seen_callees and e.dst != target_node.id:
            seen_callees.add(e.dst)
            direct_callees.append(_brief_node(e.dst, "direct_callee", cs_l, cs_f))

    # Indirect callers (callers of direct callers, clearly separated)
    indirect_callers: list[dict[str, Any]] = []
    seen_indirect: set[str] = set(seen_callers) | {target_node.id}
    for dc in direct_callers[:5]:
        dc_id = str(dc["node_id"])
        for e in by_dst.get(dc_id, []):
            if (
                e.kind == EdgeKind.CALLS
                and e.status == EdgeStatus.RESOLVED
                and e.dst == dc_id
                and e.src in nodes_by_id
                and e.src not in seen_indirect
            ):
                seen_indirect.add(e.src)
                cs_f = files_by_id[e.call_site.file_id].repo_rel_path if (e.call_site and e.call_site.file_id in files_by_id) else ""
                cs_l = e.call_site.start_line if e.call_site else None
                item = _brief_node(e.src, "indirect_caller", cs_l, cs_f)
                item["via"] = dc["name"]
                indirect_callers.append(item)
                if len(indirect_callers) >= max_items:
                    break
        if len(indirect_callers) >= max_items:
            break

    # 2-hop callees (what direct callees call)
    second_hop_callees: list[dict[str, Any]] = []
    seen_2hop: set[str] = set(seen_callees) | {target_node.id}
    for de in direct_callees[:5]:
        de_id = str(de["node_id"])
        for e in by_src.get(de_id, []):
            if (
                e.kind == EdgeKind.CALLS
                and e.status == EdgeStatus.RESOLVED
                and e.src == de_id
                and e.dst in nodes_by_id
                and e.dst not in seen_2hop
            ):
                seen_2hop.add(e.dst)
                cs_f = files_by_id[e.call_site.file_id].repo_rel_path if (e.call_site and e.call_site.file_id in files_by_id) else ""
                cs_l = e.call_site.start_line if e.call_site else None
                item = _brief_node(e.dst, "next_callee", cs_l, cs_f)
                item["via"] = de["name"]
                second_hop_callees.append(item)
                if len(second_hop_callees) >= max_items:
                    break
        if len(second_hop_callees) >= max_items:
            break

    # Build multi-hop upstream entry chain (up to 4 hops without inventing edges)
    upstream_chain: list[dict[str, Any]] = []
    cur_id = target_node.id
    visited_up = {cur_id}
    for _hop in range(4):
        cand_edges = sorted(
            (e for e in by_dst.get(cur_id, []) if e.src in nodes_by_id and e.src not in visited_up),
            key=lambda x: (1 if nodes_by_id[x.src].is_test else 0, x.id),
        )
        if not cand_edges:
            break
        e0 = cand_edges[0]
        visited_up.add(e0.src)
        cs_f = files_by_id[e0.call_site.file_id].repo_rel_path if (e0.call_site and e0.call_site.file_id in files_by_id) else ""
        cs_l = e0.call_site.start_line if e0.call_site else None
        upstream_chain.append(_brief_node(e0.src, "upstream", cs_l, cs_f))
        cur_id = e0.src
    upstream_chain.reverse()

    return {
        "target": _brief_node(target_node.id, "target"),
        "upstream_chain": upstream_chain,
        "direct_callers": direct_callers[:max_items],
        "indirect_callers": indirect_callers[:max_items],
        "direct_callees": direct_callees[:max_items],
        "second_hop_callees": second_hop_callees[:max_items],
    }
