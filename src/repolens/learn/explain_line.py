"""A1: Deterministic tree-sitter line & range explainer with per-language YAML templates."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.adapters.ts_utils import make_parser
from repolens.graph.enums import EdgeKind, NodeKind
from repolens.graph.ir import FileRecord, GraphIR, NodeRecord
from repolens.learn.content import load_line_templates

_CONTAINER_TYPES = frozenset(
    {
        "module",
        "program",
        "translation_unit",
        "source_file",
        "block",
        "suite",
        "statement_block",
        "compound_statement",
        "expression_statement",
        "declaration_list",
        "field_declaration_list",
        "class_body",
        "interface_body",
        "enum_body",
        "statement_list",
        "import_spec_list",
        "named_imports",
        "parameter_list",
        "formal_parameters",
        "arguments",
        "argument_list",
        "parameters",
        "type_parameters",
    }
)

_DELIMITER_TYPES = frozenset(
    {
        "}",
        "{",
        "(",
        ")",
        "[",
        "]",
        ",",
        ";",
        ":",
        ".",
        "...",
        "->",
        "=>",
        "+",
        "-",
        "*",
        "/",
        "=",
        "|",
        "&",
        "||",
        "&&",
        "<<",
        ">>",
        "?",
        ">",
        "<",
        "else",
        "as",
        "from",
        "string_start",
        "string_end",
        "escape_sequence",
    }
)

_ENCLOSING_LABELS: dict[str, str] = {
    "function_definition": "in function",
    "async_function_definition": "in async function",
    "function_declaration": "in function",
    "method_declaration": "in method",
    "method_definition": "in method",
    "constructor_declaration": "in constructor",
    "class_definition": "in class",
    "class_declaration": "in class",
    "class_specifier": "in class",
    "if_statement": "inside if",
    "elif_clause": "inside elif",
    "else_clause": "inside else",
    "for_statement": "inside for loop",
    "for_in_statement": "inside for-in loop",
    "for_range_loop": "inside range loop",
    "enhanced_for_statement": "inside for-each loop",
    "while_statement": "inside while loop",
    "do_statement": "inside do-while loop",
    "try_statement": "inside try",
    "except_clause": "inside except",
    "catch_clause": "inside catch",
    "finally_clause": "inside finally",
    "with_statement": "inside with",
    "try_with_resources_statement": "inside try-with-resources",
    "switch_statement": "inside switch",
    "expression_switch_statement": "inside switch",
    "match_statement": "inside match",
}

_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_ASSIGN_NODE_TYPES = frozenset(
    {
        "assignment",
        "augmented_assignment",
        "annotated_assignment",
        "assignment_expression",
        "augmented_assignment_expression",
        "assignment_statement",
        "short_var_declaration",
        "variable_declarator",
        "init_declarator",
    }
)


def _grammar_key(language: str, rel_path: str) -> str:
    lg = language.lower()
    if lg == "typescript" and rel_path.lower().endswith(".tsx"):
        return "tsx"
    return lg


def _node_text(node: Any, src_bytes: bytes) -> str:
    return src_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _compact_one_line(txt: str, limit: int = 120) -> str:
    s = " ".join(txt.strip().splitlines()).strip()
    if len(s) > limit:
        return s[: limit - 3] + "..."
    return s


def _collect_identifiers(node: Any, src_bytes: bytes, line_idx0: int | None = None) -> list[str]:
    out: list[str] = []
    stack = [node]
    while stack:
        cur = stack.pop()
        if line_idx0 is not None and (cur.end_point[0] < line_idx0 or cur.start_point[0] > line_idx0):
            continue
        if (
            cur.type in ("identifier", "shorthand_field_identifier", "field_identifier", "type_identifier")
            and (line_idx0 is None or cur.start_point[0] == line_idx0)
        ):
            nm = _node_text(cur, src_bytes).strip()
            if nm and nm not in out:
                out.append(nm)
        stack.extend(reversed(cur.children))
    return out


def _extract_reads_writes(
    node: Any, src_bytes: bytes, line_idx0: int
) -> tuple[list[str], list[str], bool]:
    """Extract intra-function name-level variables WRITTEN and READ on `line_idx0`."""
    writes: list[str] = []
    reads: list[str] = []
    approx = False

    def _walk(cur: Any) -> None:
        nonlocal approx
        if cur.start_point[0] != line_idx0:
            return
        if cur.type in _ASSIGN_NODE_TYPES:
            lhs = cur.child_by_field_name("left") or cur.child_by_field_name("name") or (
                cur.children[0] if cur.children else None
            )
            rhs = cur.child_by_field_name("right") or cur.child_by_field_name("value") or (
                cur.children[-1] if len(cur.children) >= 2 else None
            )
            if lhs is not None:
                if lhs.type in ("attribute", "member_expression", "subscript", "subscript_expression", "field_expression", "pointer_expression", "selector_expression"):
                    approx = True
                for nm in _collect_identifiers(lhs, src_bytes, line_idx0):
                    if nm not in writes:
                        writes.append(nm)
                if cur.type in ("augmented_assignment", "augmented_assignment_expression"):
                    for nm in _collect_identifiers(lhs, src_bytes, line_idx0):
                        if nm not in reads:
                            reads.append(nm)
            if rhs is not None and rhs is not lhs:
                for nm in _collect_identifiers(rhs, src_bytes, line_idx0):
                    if nm not in reads:
                        reads.append(nm)
            return

        if cur.type in ("for_statement", "enhanced_for_statement", "for_in_statement"):
            tgt = cur.child_by_field_name("left") or cur.child_by_field_name("name")
            if tgt is not None:
                for nm in _collect_identifiers(tgt, src_bytes, line_idx0):
                    if nm not in writes:
                        writes.append(nm)
            it = cur.child_by_field_name("right") or cur.child_by_field_name("value")
            if it is not None:
                for nm in _collect_identifiers(it, src_bytes, line_idx0):
                    if nm not in reads:
                        reads.append(nm)
            return

        if cur.type in ("attribute", "member_expression", "subscript", "subscript_expression", "pointer_expression"):
            approx = True

        for ch in cur.children:
            _walk(ch)

    _walk(node)
    # Any identifiers referenced on `line_idx0` outside explicit LHS writes count as reads
    all_idents = _collect_identifiers(node, src_bytes, line_idx0)
    for nm in all_idents:
        if nm not in writes and nm not in reads:
            reads.append(nm)
    return reads[:16], writes[:16], approx


_DATA_LANGS = frozenset(
    {"text", "json", "yaml", "yml", "markdown", "toml", "css", "html", "dockerfile", "makefile", "gomod", "shell", "rst", "cmake"}
)


def _describe_data_line(lang: str, line_text: str, ln: int) -> str:
    s = _compact_one_line(line_text, 100)
    low = lang.lower()
    if low == "json":
        if ":" in s:
            k, v = s.split(":", 1)
            return f"JSON field {k.strip()} set to `{v.strip().rstrip(',')}`."
        return f"JSON structure boundary `{s}`."
    if low in ("yaml", "yml"):
        if s.startswith("#"):
            return f"Comment: {s}"
        if ":" in s:
            k, v = s.split(":", 1)
            return f"YAML key `{k.strip()}`" + (f" = `{v.strip()}`." if v.strip() else " section.")
        return f"YAML list/entry `{s}`."
    if low == "markdown":
        if s.startswith("#"):
            return f"Markdown section heading `{s}`."
        return f"Documentation line: `{s}`."
    if low == "toml":
        if s.startswith("["):
            return f"TOML configuration table `{s}`."
        if "=" in s:
            k, v = s.split("=", 1)
            return f"TOML setting `{k.strip()}` = `{v.strip()}`."
    return f"Line {ln}: `{s}`."


def _build_blocks(
    *,
    language: str,
    raw_lines: list[str],
    lo: int,
    hi: int,
    line_items: list[dict[str, Any]],
    tree_root: Any | None,
    calls_by_line: dict[int, list[dict[str, Any]]],
    graph: GraphIR | None,
    rel_path: str,
) -> list[dict[str, Any]]:
    """Group `[lo, hi]` into coherent semantic code/config blocks with plain-English summaries."""
    items_by_ln = {it["line"]: it for it in line_items}
    lang_low = language.lower()
    blocks: list[dict[str, Any]] = []

    # 1. JSON objects/records block grouping
    if lang_low == "json":
        cur_start: int | None = None
        depth = 0
        kv_pairs: list[str] = []
        name_hint = ""
        for ln in range(lo, hi + 1):
            txt = raw_lines[ln - 1] if 1 <= ln <= len(raw_lines) else ""
            st = txt.strip()
            if not st:
                continue
            if cur_start is None:
                cur_start = ln
                kv_pairs = []
                name_hint = ""
            m_kv = re.match(r'^"([^"]+)"\s*:\s*(.+?)\s*,?$', st)
            if m_kv:
                k, v = m_kv.group(1), m_kv.group(2).strip('"')
                if k in ("name", "id", "title", "repo"):
                    name_hint = v
                if len(kv_pairs) < 5:
                    kv_pairs.append(f"{k}={v[:40]}")
            depth += st.count("{") - st.count("}")
            is_end = (st in ("},", "}", "],", "]") and depth <= 0) or (ln == hi)
            if is_end and cur_start is not None:
                code = "\n".join(raw_lines[cur_start - 1 : ln])
                title = f"JSON Record{f': {name_hint}' if name_hint else ''} (L{cur_start}–L{ln})"
                summary = (
                    f"JSON object defining {', '.join(kv_pairs)}."
                    if kv_pairs
                    else f"JSON configuration lines L{cur_start}–L{ln}."
                )
                blocks.append(
                    {
                        "title": title,
                        "kind": "data_record",
                        "start_line": cur_start,
                        "end_line": ln,
                        "summary": summary,
                        "code": code,
                        "lines": [items_by_ln[i] for i in range(cur_start, ln + 1) if i in items_by_ln and not items_by_ln[i]["is_blank"]],
                    }
                )
                cur_start = None
                depth = 0
        return blocks

    # 2. YAML / TOML / Markdown / Text section grouping
    if lang_low in _DATA_LANGS:
        sec_start = lo
        sec_title = f"{language.upper()} Section"
        sec_keys: list[str] = []

        def _flush(end_ln: int) -> None:
            if end_ln < sec_start:
                return
            snippet_lines = [ln_t for ln_t in raw_lines[sec_start - 1 : end_ln] if ln_t.strip()]
            if not snippet_lines:
                return
            blocks.append(
                {
                    "title": f"{sec_title} (L{sec_start}–L{end_ln})",
                    "kind": "config_section",
                    "start_line": sec_start,
                    "end_line": end_ln,
                    "summary": (
                        f"Defines {', '.join(sec_keys[:6])}."
                        if sec_keys
                        else f"Section covering {len(snippet_lines)} non-blank line(s)."
                    ),
                    "code": "\n".join(raw_lines[sec_start - 1 : end_ln]),
                    "lines": [items_by_ln[i] for i in range(sec_start, end_ln + 1) if i in items_by_ln and not items_by_ln[i]["is_blank"]],
                }
            )

        for ln in range(lo, hi + 1):
            txt = raw_lines[ln - 1] if 1 <= ln <= len(raw_lines) else ""
            st = txt.strip()
            is_boundary = False
            new_title = sec_title
            if lang_low == "markdown" and st.startswith("#"):
                is_boundary = ln > sec_start
                new_title = f"Section: {st.lstrip('#').strip()[:50]}"
            elif lang_low == "toml" and st.startswith("[") and st.endswith("]"):
                is_boundary = ln > sec_start
                new_title = f"TOML Table {st}"
            elif lang_low in ("yaml", "yml") and txt and not txt[0].isspace() and ":" in txt and not st.startswith("#"):
                is_boundary = ln > sec_start
                k = txt.split(":", 1)[0].strip()
                new_title = f"YAML Section `{k}`"
            if is_boundary:
                _flush(ln - 1)
                sec_start = ln
                sec_title = new_title
                sec_keys = []
            elif ln == lo:
                sec_title = new_title if new_title != sec_title else f"{language.upper()} Block"
            if ":" in st and not st.startswith("#"):
                sec_keys.append(st.split(":", 1)[0].strip().lstrip("- "))
            elif "=" in st and not st.startswith("#"):
                sec_keys.append(st.split("=", 1)[0].strip())
        _flush(hi)
        return blocks

    # 3. Tier-1 AST code files: group by function/class/control blocks (or imports/statement chunks)
    func_ranges: list[tuple[int, int, NodeRecord]] = []
    if graph is not None:
        files_by_id = {f.id: f for f in graph.files}
        for nd in graph.nodes:
            frec = files_by_id.get(nd.file_id or "")
            if frec and frec.repo_rel_path == rel_path and nd.start_line is not None:
                el = nd.end_line or nd.start_line
                if not (el < lo or nd.start_line > hi) and nd.kind in (NodeKind.FUNCTION, NodeKind.CLASS):
                    func_ranges.append((nd.start_line, el, nd))
        func_ranges.sort(key=lambda x: (x[0], -(x[1] - x[0])))

    cur = lo
    while cur <= hi:
        # Skip leading blanks
        while cur <= hi and not (raw_lines[cur - 1].strip() if cur <= len(raw_lines) else ""):
            cur += 1
        if cur > hi:
            break

        # Check if an import block starts here
        if cur in items_by_ln and "import" in str(items_by_ln[cur]["node_type"]):
            end_imp = cur
            while end_imp + 1 <= hi and (
                not raw_lines[end_imp].strip()
                or (end_imp + 1 in items_by_ln and "import" in str(items_by_ln[end_imp + 1]["node_type"]))
            ):
                end_imp += 1
            while end_imp > cur and not raw_lines[end_imp - 1].strip():
                end_imp -= 1
            mods = [items_by_ln[i]["source_line"].strip() for i in range(cur, end_imp + 1) if i in items_by_ln and items_by_ln[i]["source_line"].strip()]
            blocks.append(
                {
                    "title": f"Imports & Dependencies (L{cur}–L{end_imp})",
                    "kind": "imports",
                    "start_line": cur,
                    "end_line": end_imp,
                    "summary": f"Brings in {len(mods)} module/package dependency statement(s): {'; '.join(mods[:4])}" + ("..." if len(mods) > 4 else "."),
                    "code": "\n".join(raw_lines[cur - 1 : end_imp]),
                    "lines": [items_by_ln[i] for i in range(cur, end_imp + 1) if i in items_by_ln and not items_by_ln[i]["is_blank"]],
                }
            )
            cur = end_imp + 1
            continue

        # Check if a function/class starts cleanly near `cur`, or if `cur` lies inside one
        matched_fn = next((t for t in func_ranges if t[0] == cur), None)
        if matched_fn is not None:
            fs, fe, fnd = matched_fn
            blk_end = min(hi, fe)
            doc_first = (fnd.docstring or "").strip().splitlines()[0] if (fnd.docstring or "").strip() else ""
            blk_reads: list[str] = []
            blk_writes: list[str] = []
            blk_calls: list[str] = []
            for ln in range(cur, blk_end + 1):
                it = items_by_ln.get(ln)
                if it:
                    for v in it.get("writes", []):
                        if v not in blk_writes:
                            blk_writes.append(v)
                    for v in it.get("reads", []):
                        if v not in blk_reads:
                            blk_reads.append(v)
                for c in calls_by_line.get(ln, []):
                    tgt = str(c.get("resolved_target") or c.get("target_name") or "")
                    if tgt and tgt not in blk_calls:
                        blk_calls.append(tgt)
            parts = [
                f"{fnd.kind.value.title()} `{fnd.qualified_name}`"
                + (f": {doc_first}" if doc_first else f" (`{fnd.signature or fnd.name}`).")
            ]
            if blk_calls:
                parts.append(f"Calls {', '.join(f'`{c}`' for c in blk_calls[:5])}.")
            if blk_writes:
                parts.append(f"Updates {', '.join(f'`{w}`' for w in blk_writes[:5])}.")
            blocks.append(
                {
                    "title": f"{fnd.kind.value.title()} `{fnd.name}` (L{cur}–L{blk_end})",
                    "kind": fnd.kind.value,
                    "start_line": cur,
                    "end_line": blk_end,
                    "summary": " ".join(parts),
                    "code": "\n".join(raw_lines[cur - 1 : blk_end]),
                    "lines": [items_by_ln[i] for i in range(cur, blk_end + 1) if i in items_by_ln and not items_by_ln[i]["is_blank"]],
                }
            )
            cur = blk_end + 1
            continue

        # Otherwise group a logical control/statement chunk (up to ~10 lines or until next function/branch/blank break)
        chunk_end = cur
        base_indent = len(raw_lines[cur - 1]) - len(raw_lines[cur - 1].lstrip())
        first_nt = str(items_by_ln[cur]["node_type"]) if cur in items_by_ln else "block"
        while chunk_end + 1 <= hi and (chunk_end - cur) < 10:
            nxt = chunk_end + 1
            if any(fs == nxt for fs, _fe, _fn in func_ranges):
                break
            nxt_txt = raw_lines[nxt - 1]
            if not nxt_txt.strip() and (chunk_end - cur) >= 2:
                break
            if nxt_txt.strip() and (len(nxt_txt) - len(nxt_txt.lstrip())) < base_indent and (chunk_end - cur) >= 1:
                break
            chunk_end = nxt
        while chunk_end > cur and not raw_lines[chunk_end - 1].strip():
            chunk_end -= 1

        step_nars: list[str] = []
        for ln in range(cur, chunk_end + 1):
            it = items_by_ln.get(ln)
            if it and not it["is_blank"] and it["node_type"] not in ("delimiter", "comment"):
                step_nars.append(it["narration"])
        blk_title = (
            f"{first_nt.replace('_', ' ').title()} Block (L{cur}–L{chunk_end})"
            if first_nt not in ("raw_text", "comment", "delimiter")
            else f"Code Block (L{cur}–L{chunk_end})"
        )
        summary = " ".join(step_nars[:3]) if step_nars else f"Comments / formatting lines L{cur}–L{chunk_end}."
        blocks.append(
            {
                "title": blk_title,
                "kind": first_nt,
                "start_line": cur,
                "end_line": chunk_end,
                "summary": summary,
                "code": "\n".join(raw_lines[cur - 1 : chunk_end]),
                "lines": [items_by_ln[i] for i in range(cur, chunk_end + 1) if i in items_by_ln and not items_by_ln[i]["is_blank"]],
            }
        )
        cur = chunk_end + 1

    return blocks


def _build_slots(node: Any, src_bytes: bytes, line_text: str) -> dict[str, str]:
    """Populate formatting slots strictly from source bytes inside `node` / `line_text`."""
    raw_txt = _compact_one_line(_node_text(node, src_bytes) or line_text)
    name_nd = node.child_by_field_name("name") or node.child_by_field_name("declarator")
    params_nd = node.child_by_field_name("parameters") or node.child_by_field_name("formal_parameters")
    bases_nd = node.child_by_field_name("superclasses") or node.child_by_field_name("interfaces")
    cond_nd = node.child_by_field_name("condition")
    left_nd = node.child_by_field_name("left") or (node.children[0] if node.children else None)
    right_nd = node.child_by_field_name("right") or node.child_by_field_name("value") or (
        node.children[-1] if len(node.children) >= 2 else None
    )
    op_nd = node.child_by_field_name("operator")
    func_nd = node.child_by_field_name("function") or node.child_by_field_name("name")
    args_nd = node.child_by_field_name("arguments")
    mod_nd = node.child_by_field_name("module_name")

    name_s = _compact_one_line(_node_text(name_nd, src_bytes), 60) if name_nd else raw_txt[:40]
    params_s = _compact_one_line(_node_text(params_nd, src_bytes), 80) if params_nd else "()"
    bases_s = (
        f" inheriting {_compact_one_line(_node_text(bases_nd, src_bytes), 60)}"
        if bases_nd
        else ""
    )
    cond_s = _compact_one_line(_node_text(cond_nd, src_bytes), 80) if cond_nd else raw_txt
    lhs_s = _compact_one_line(_node_text(left_nd, src_bytes), 60) if left_nd else raw_txt
    rhs_s = _compact_one_line(_node_text(right_nd, src_bytes), 80) if right_nd else raw_txt
    op_s = _compact_one_line(_node_text(op_nd, src_bytes), 16) if op_nd else "="
    callee_s = _compact_one_line(_node_text(func_nd, src_bytes), 60) if func_nd else raw_txt
    args_s = _compact_one_line(_node_text(args_nd, src_bytes), 80) if args_nd else "()"
    mod_s = _compact_one_line(_node_text(mod_nd, src_bytes), 60) if mod_nd else raw_txt

    # Return / raise / throw expression fallback
    expr_s = raw_txt
    for kw in ("return ", "raise ", "throw ", "yield ", "await ", "defer ", "go "):
        if raw_txt.startswith(kw):
            expr_s = raw_txt[len(kw) :].strip() or "none"
            break

    # Import-from names
    names_s = raw_txt
    if node.type == "import_from_statement" and " import " in raw_txt:
        names_s = raw_txt.split(" import ", 1)[1].strip()

    type_nd = node.child_by_field_name("type")
    type_s = _compact_one_line(_node_text(type_nd, src_bytes), 60) if type_nd else "annotated"
    val_clause = f" = {rhs_s}" if right_nd is not None and right_nd is not left_nd else ""

    return {
        "text": raw_txt,
        "name": name_s,
        "params": params_s,
        "bases_clause": bases_s,
        "target": name_s,
        "expr": expr_s,
        "lhs": lhs_s,
        "rhs": rhs_s,
        "op": op_s,
        "type": type_s,
        "val_clause": val_clause,
        "cond": cond_s,
        "subject": rhs_s,
        "pattern": cond_s,
        "iter": rhs_s,
        "exc": raw_txt,
        "items": raw_txt,
        "callee": callee_s,
        "args": args_s,
        "module": mod_s,
        "names": names_s,
    }


def _primary_node_for_line(root: Any, line_idx0: int) -> tuple[Any | None, list[str]]:
    """Find the most specific statement/construct node starting on 0-based `line_idx0` and its enclosing chain."""
    best: Any | None = None
    enclosing_chain: list[str] = []

    def _walk(cur: Any, chain: list[str]) -> None:
        nonlocal best, enclosing_chain
        srow = cur.start_point[0]
        erow = cur.end_point[0]
        if erow < line_idx0 or srow > line_idx0:
            return

        next_chain = list(chain)
        if cur.type in _ENCLOSING_LABELS and srow < line_idx0:
            nm_nd = cur.child_by_field_name("name")
            label = _ENCLOSING_LABELS[cur.type]
            if nm_nd is not None:
                # Will format cleanly below using text if needed
                next_chain.append(f"{label} ({nm_nd.start_point[0] + 1})")
            else:
                next_chain.append(label)

        if (
            srow == line_idx0
            and cur.type not in _CONTAINER_TYPES
            and cur.type not in _DELIMITER_TYPES
        ) and (best is None or best.type in ("expression_statement", "decorated_definition")):
            best = cur
            enclosing_chain = next_chain
        for ch in cur.children:
            _walk(ch, next_chain)

    _walk(root, [])
    return best, enclosing_chain


def _enclosing_multiline_kind(root: Any, line_idx0: int) -> str | None:
    """Return 'comment' or 'string' if `line_idx0` lies strictly inside a multi-line AST node."""
    found: str | None = None

    def _walk(cur: Any) -> None:
        nonlocal found
        if found is not None:
            return
        if cur.end_point[0] < line_idx0 or cur.start_point[0] > line_idx0:
            return
        if cur.start_point[0] < line_idx0 <= cur.end_point[0]:
            t = str(cur.type)
            if "comment" in t:
                found = "comment"
                return
            if "string" in t or "literal" in t:
                found = "string"
                return
        for ch in cur.children:
            _walk(ch)

    _walk(root)
    return found


def explain_lines(
    graph: GraphIR | None,
    *,
    language: str,
    rel_path: str,
    source_text: str,
    start_line: int,
    end_line: int | None = None,
    file_record: FileRecord | None = None,
) -> dict[str, Any]:
    """Produce deterministic line-by-line narration for `[start_line, end_line]`."""
    raw_lines = source_text.splitlines()
    total_lines = len(raw_lines)
    if total_lines == 0:
        lo, hi = 1, 0
    else:
        lo = min(total_lines, max(1, int(start_line)))
        hi = min(total_lines, max(lo, int(end_line if end_line is not None else lo)))

    gkey = _grammar_key(language, rel_path)
    tpl_pack, tpl_hash = load_line_templates(language.lower())
    tpl_nodes: dict[str, str] = dict(tpl_pack.get("nodes", {}) or {})
    tpl_status = str(tpl_pack.get("status", "draft-needs-review"))

    src_bytes = source_text.encode("utf-8", errors="replace")
    tree_root: Any | None = None
    if gkey in ("python", "javascript", "typescript", "tsx", "java", "go", "c", "cpp"):
        try:
            tree = make_parser(gkey).parse(src_bytes)
            tree_root = tree.root_node
        except Exception:
            tree_root = None

    # Index call edges on this file by start_line for fast STATIC_INFERENCE attachment
    calls_by_line: dict[int, list[dict[str, Any]]] = {}
    if graph is not None:
        files_by_id = {f.id: f for f in graph.files}
        nodes_by_id = {n.id: n for n in graph.nodes}
        res_map = {r.edge_id: r for r in graph.edge_resolutions}
        target_fid = file_record.id if file_record is not None else next(
            (f.id for f in graph.files if f.repo_rel_path == rel_path), None
        )
        if target_fid:
            for e in graph.edges:
                if (
                    e.kind == EdgeKind.CALLS
                    and e.call_site is not None
                    and e.call_site.file_id == target_fid
                    and lo <= e.call_site.start_line <= hi
                ):
                    res = res_map.get(e.id)
                    dst_nd = nodes_by_id.get(e.dst or "")
                    dst_file = (
                        files_by_id[dst_nd.file_id].repo_rel_path
                        if (dst_nd and dst_nd.file_id in files_by_id)
                        else ""
                    )
                    cands = [
                        nodes_by_id[cid].qualified_name
                        for cid in e.candidates[:3]
                        if cid in nodes_by_id
                    ]
                    calls_by_line.setdefault(e.call_site.start_line, []).append(
                        {
                            "edge_id": e.id,
                            "target_name": e.target_name or (dst_nd.name if dst_nd else "call"),
                            "status": e.status.value,
                            "method": (res.method if res else e.method) or "syntax",
                            "confidence": (
                                res.confidence.value if (res and res.confidence) else "low"
                            ),
                            "resolved_target": dst_nd.qualified_name if dst_nd else None,
                            "resolved_file": dst_file or None,
                            "resolved_line": dst_nd.start_line if dst_nd else None,
                            "possible_targets": cands,
                            "label": "STATIC_INFERENCE",
                        }
                    )
            for ln in calls_by_line:
                calls_by_line[ln].sort(key=lambda c: str(c["edge_id"]))

    items: list[dict[str, Any]] = []
    narrative_lines: list[str] = []
    fallback_count = 0
    non_blank_count = 0

    for ln in range(lo, hi + 1):
        line_text = raw_lines[ln - 1] if 1 <= ln <= total_lines else ""
        stripped = line_text.strip()
        if not stripped:
            items.append(
                {
                    "line": ln,
                    "source_line": line_text,
                    "is_blank": True,
                    "node_type": "blank",
                    "narration": "",
                    "label": "EXTRACTED_FACT",
                    "reads": [],
                    "writes": [],
                    "reads_writes_approximate": False,
                    "enclosing_chain": [],
                    "calls": [],
                    "is_fallback": False,
                }
            )
            continue

        non_blank_count += 1
        nd, chain = (
            _primary_node_for_line(tree_root, ln - 1) if tree_root is not None else (None, [])
        )
        if nd is None:
            is_delim = bool(re.fullmatch(r"[\}\)\]\(\[\{,;.:\\/*+-]+", stripped))
            ml_kind = _enclosing_multiline_kind(tree_root, ln - 1) if tree_root is not None else None
            if language.lower() in _DATA_LANGS:
                narration = _describe_data_line(language, line_text, ln)
                ntype_fb = language.lower()
                is_fb_none = False
            elif is_delim:
                narration = "Closes or continues an enclosing block or expression."
                ntype_fb = "delimiter"
                is_fb_none = False
            elif ml_kind == "comment":
                narration = f"Comment continuation: `{_compact_one_line(line_text, 80)}`."
                ntype_fb = "comment"
                is_fb_none = False
            elif ml_kind == "string":
                narration = f"Multi-line string/literal continuation: `{_compact_one_line(line_text, 80)}`."
                ntype_fb = "string_continuation"
                is_fb_none = False
            else:
                narration = "This line contains a raw_text construct."
                ntype_fb = "raw_text"
                is_fb_none = True
            items.append(
                {
                    "line": ln,
                    "source_line": line_text,
                    "is_blank": False,
                    "node_type": ntype_fb,
                    "narration": narration,
                    "label": "EXTRACTED_FACT",
                    "reads": [],
                    "writes": [],
                    "reads_writes_approximate": False,
                    "enclosing_chain": chain,
                    "calls": calls_by_line.get(ln, []),
                    "is_fallback": is_fb_none,
                }
            )
            if is_fb_none:
                fallback_count += 1
            narrative_lines.append(f"L{ln}: {narration}")
            continue

        ntype = str(nd.type)
        slots = _build_slots(nd, src_bytes, line_text)
        reads, writes, approx = _extract_reads_writes(nd, src_bytes, ln - 1)
        tpl = tpl_nodes.get(ntype)
        is_fb = False
        if tpl:
            try:
                narration = tpl.format(**slots)
            except Exception:
                narration = f"This line contains a `{ntype}` construct."
                is_fb = True
        else:
            narration = f"This line contains a `{ntype}` construct."
            is_fb = True
        if is_fb:
            fallback_count += 1

        indent = "  " * min(6, len(chain))
        narrative_lines.append(f"{indent}L{ln}: {narration}")
        items.append(
            {
                "line": ln,
                "source_line": line_text,
                "is_blank": False,
                "node_type": ntype,
                "narration": narration,
                "label": "EXTRACTED_FACT",
                "reads": reads,
                "writes": writes,
                "reads_writes_approximate": approx,
                "enclosing_chain": chain,
                "calls": calls_by_line.get(ln, []),
                "is_fallback": is_fb,
            }
        )

    blocks = _build_blocks(
        language=language,
        raw_lines=raw_lines,
        lo=lo,
        hi=hi,
        line_items=items,
        tree_root=tree_root,
        calls_by_line=calls_by_line,
        graph=graph,
        rel_path=rel_path,
    )

    return {
        "file": rel_path,
        "language": language,
        "start_line": lo,
        "end_line": hi,
        "template_hash": tpl_hash,
        "template_status": tpl_status,
        "non_blank_lines": non_blank_count,
        "fallback_count": fallback_count,
        "fallback_rate": round(fallback_count / max(1, non_blank_count), 4),
        "combined_narrative": "\n".join(narrative_lines),
        "blocks": blocks,
        "lines": items,
    }


def measure_template_coverage(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Measure per-language statement template coverage & top fallback AST types on `graph`."""
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    per_lang_tot: Counter[str] = Counter()
    per_lang_fb: Counter[str] = Counter()
    fb_types: dict[str, Counter[str]] = {}

    for f in sorted(graph.files, key=lambda x: x.repo_rel_path):
        lg = f.language.lower()
        if lg not in ("python", "javascript", "typescript", "java", "go", "c", "cpp"):
            continue
        if base is None:
            continue
        fp = base if graph.snapshot.input_kind == "single_file" else base / f.repo_rel_path
        if not fp.is_file():
            continue
        src_txt = fp.read_text(encoding="utf-8", errors="replace")
        res = explain_lines(
            graph,
            language=lg,
            rel_path=f.repo_rel_path,
            source_text=src_txt,
            start_line=1,
            end_line=max(1, len(src_txt.splitlines())),
            file_record=f,
        )
        for item in res["lines"]:
            if item["is_blank"]:
                continue
            per_lang_tot[lg] += 1
            if item["is_fallback"]:
                per_lang_fb[lg] += 1
                fb_types.setdefault(lg, Counter())[str(item["node_type"])] += 1

    summary: dict[str, Any] = {}
    for lg in sorted(per_lang_tot):
        tot = per_lang_tot[lg]
        fb = per_lang_fb[lg]
        summary[lg] = {
            "statements": tot,
            "fallback_count": fb,
            "fallback_rate": round(fb / max(1, tot), 4),
            "top_fallback_types": fb_types.get(lg, Counter()).most_common(10),
        }
    return summary
