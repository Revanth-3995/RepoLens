"""Per-function cyclomatic complexity and structural metrics calculator (Task E4)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from repolens.adapters.ts_utils import make_parser
from repolens.graph.enums import NodeKind
from repolens.graph.ir import FileRecord, FunctionMetricsRecord, GraphIR, NodeRecord
from repolens.metrics.loc import count_loc

_RULES_PATH = Path(__file__).resolve().parent / "decision_points.yaml"


@lru_cache(maxsize=1)
def load_decision_point_rules() -> dict[str, dict[str, list[str]]]:
    """Load per-language decision-point AST rules from decision_points.yaml."""
    raw = yaml.safe_load(_RULES_PATH.read_text(encoding="utf-8"))
    return {str(k): dict(v) for k, v in raw.items()} if isinstance(raw, dict) else {}


def compute_function_metrics_for_graph(
    graph: GraphIR,
    *,
    sources_by_file_id: dict[str, bytes] | None = None,
) -> list[FunctionMetricsRecord]:
    """Compute FunctionMetricsRecord for all Tier-1 FUNCTION nodes in a GraphIR."""
    rules_all = load_decision_point_rules()
    files_by_id: dict[str, FileRecord] = {f.id: f for f in graph.files}
    funcs_by_file: dict[str, list[NodeRecord]] = {}
    for n in graph.nodes:
        if n.kind == NodeKind.FUNCTION and n.file_id is not None and n.language in rules_all:
            funcs_by_file.setdefault(n.file_id, []).append(n)

    root_dir = Path(graph.snapshot.root_path)
    if graph.snapshot.input_kind == "single_file":
        root_dir = root_dir.parent

    results: list[FunctionMetricsRecord] = []
    sid = graph.snapshot.id

    for fid, fn_nodes in sorted(funcs_by_file.items()):
        frec = files_by_id.get(fid)
        if frec is None:
            continue
        raw_bytes = sources_by_file_id.get(fid) if sources_by_file_id else None
        if raw_bytes is None:
            fpath = (
                Path(graph.snapshot.root_path)
                if graph.snapshot.input_kind == "single_file"
                else root_dir / frec.repo_rel_path
            )
            try:
                raw_bytes = fpath.read_bytes()
            except OSError:
                continue

        lang = frec.language
        rules = rules_all[lang]
        gkey = "tsx" if (lang == "typescript" and frec.repo_rel_path.endswith(".tsx")) else lang
        parser = make_parser(gkey)
        tree = parser.parse(raw_bytes)

        # Index AST function-like nodes matching known symbol spans in O(|AST|)
        target_spans: set[tuple[int, int]] = {
            (fn.start_byte or 0, fn.end_byte or fn.start_byte or 0) for fn in fn_nodes
        }
        ast_by_span: dict[tuple[int, int], Any] = {}
        stack = [tree.root_node]
        while stack:
            node = stack.pop()
            key = (int(node.start_byte), int(node.end_byte))
            if key in target_spans:
                ast_by_span[key] = node
            if len(ast_by_span) < len(target_spans):
                stack.extend(node.children)

        for fn in fn_nodes:
            sb = fn.start_byte or 0
            eb = fn.end_byte or sb
            fn_slice = raw_bytes[sb:eb].decode("utf-8", errors="replace")
            _tot, loc_code, loc_comment, _blank = count_loc(fn_slice, lang)
            param_count = _count_params(fn.signature, lang)

            ast_node = ast_by_span.get((sb, eb))
            if ast_node is None:
                results.append(
                    FunctionMetricsRecord(
                        snapshot_id=sid,
                        node_id=fn.id,
                        cyclomatic=1,
                        max_nesting=0,
                        branch_count=0,
                        return_count=0,
                        param_count=param_count,
                        loc_code=loc_code,
                        loc_comment=loc_comment,
                        call_count=0,
                        decision_points={},
                    )
                )
                continue

            metrics = _measure_ast_function(ast_node, raw_bytes, rules, lang)
            results.append(
                FunctionMetricsRecord(
                    snapshot_id=sid,
                    node_id=fn.id,
                    cyclomatic=metrics["cyclomatic"],
                    max_nesting=metrics["max_nesting"],
                    branch_count=metrics["branch_count"],
                    return_count=metrics["return_count"],
                    param_count=param_count,
                    loc_code=loc_code,
                    loc_comment=loc_comment,
                    call_count=metrics["call_count"],
                    decision_points=metrics["decision_points"],
                )
            )

    return results


def _measure_ast_function(
    fn_node: Any,
    raw_bytes: bytes,
    rules: dict[str, list[str]],
    lang: str,
) -> dict[str, Any]:
    branch_types = set(rules.get("branch_nodes", []))
    ternary_types = set(rules.get("ternary_nodes", []))
    comp_if_types = set(rules.get("comprehension_if_nodes", []))
    bool_ops = set(rules.get("boolean_ops", []))
    nesting_types = set(rules.get("nesting_nodes", []))
    return_types = set(rules.get("return_nodes", []))
    call_types = set(rules.get("call_nodes", []))
    lambda_boundaries = set(rules.get("lambda_boundary_nodes", []))

    dp_counts: dict[str, int] = {}
    branch_count = 0
    return_count = 0
    call_count = 0
    max_nesting = 0

    def bump(key: str) -> None:
        dp_counts[key] = dp_counts.get(key, 0) + 1

    def walk(node: Any, depth: int) -> None:
        nonlocal branch_count, return_count, call_count, max_nesting
        ntype = node.type

        # Exclude nested lambdas & nested function defs from enclosing function's metrics
        if node is not fn_node and ntype in lambda_boundaries:
            return

        next_depth = depth
        if node is not fn_node and ntype in nesting_types:
            next_depth = depth + 1
            if next_depth > max_nesting:
                max_nesting = next_depth

        if ntype in branch_types:
            # In C/C++, `default:` inside switch is a `case_statement` without a value child
            if (
                lang in ("c", "cpp")
                and ntype == "case_statement"
                and node.child_by_field_name("value") is None
                or lang in ("javascript", "typescript")
                and ntype == "switch_default"
            ):
                pass
            else:
                branch_count += 1
                bump(ntype)
        elif ntype in ternary_types or ntype in comp_if_types:
            branch_count += 1
            bump(ntype)
        elif ntype in ("boolean_operator", "binary_expression"):
            op_node = node.child_by_field_name("operator")
            if op_node is not None:
                op_txt = (
                    raw_bytes[op_node.start_byte : op_node.end_byte]
                    .decode("utf-8", errors="replace")
                    .strip()
                )
                if op_txt in bool_ops:
                    bump(f"op:{op_txt}")
        elif ntype in return_types:
            return_count += 1
        elif ntype in call_types:
            call_count += 1

        for ch in node.children:
            walk(ch, next_depth)

    walk(fn_node, 0)
    total_dp = sum(dp_counts.values())
    return {
        "cyclomatic": total_dp + 1,
        "max_nesting": max_nesting,
        "branch_count": branch_count,
        "return_count": return_count,
        "call_count": call_count,
        "decision_points": dp_counts,
    }


def _count_params(sig: str | None, lang: str) -> int:
    if not sig or "(" not in sig or ")" not in sig:
        return 0
    inner = sig.split("(", 1)[1].rsplit(")", 1)[0].strip()
    if not inner or inner == "void":
        return 0
    depth = 0
    params: list[str] = []
    curr: list[str] = []
    for ch in inner:
        if ch in "(<[{":
            depth += 1
            curr.append(ch)
        elif ch in ")>]}":
            depth = max(0, depth - 1)
            curr.append(ch)
        elif ch == "," and depth == 0:
            params.append("".join(curr).strip())
            curr = []
        else:
            curr.append(ch)
    if curr:
        params.append("".join(curr).strip())
    if lang == "python" and params and params[0] in ("self", "cls"):
        params = params[1:]
    return len([p for p in params if p])
