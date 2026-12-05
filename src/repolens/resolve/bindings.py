"""Pure tree-sitter intra-file binding, receiver-type inference, and reference/test extraction."""

from __future__ import annotations

import ast
from bisect import bisect_right
from dataclasses import dataclass, field
from typing import Any

from repolens.adapters.ts_utils import make_parser, node_span, node_text
from repolens.graph.enums import DynamicReason, NodeKind
from repolens.graph.ir import FileRecord, NodeRecord


@dataclass(frozen=True, slots=True)
class ImportBinding:
    """Binds a local identifier (or wildcard) to an imported module/symbol."""

    local_name: str
    module_specifier: str
    imported_symbol: str | None  # None = module/namespace import, '*' = wildcard
    is_relative: bool = False
    relative_level: int = 0
    is_quoted_include: bool = False


@dataclass(frozen=True, slots=True)
class ReferenceSite:
    """A non-call identifier or type-annotation reference inside source code."""

    scope_qname: str | None
    target_name: str
    ref_kind: str  # "type_annotation" | "decorator" | "callback_arg" | "value_ref"
    start_line: int
    start_col: int
    end_line: int
    end_col: int
    start_byte: int
    end_byte: int


@dataclass(frozen=True, slots=True)
class TestMarkerSite:
    """Detected test marker or synthesized C/C++ test macro."""

    name: str
    raw_kind: str
    start_line: int
    start_col: int
    end_line: int
    end_col: int
    start_byte: int
    end_byte: int


@dataclass(slots=True)
class FileBindings:
    """Intra-file static scope bindings, inferred types, dynamic sites, and references."""

    file_id: str
    language: str
    import_bindings: list[ImportBinding] = field(default_factory=list)
    wildcard_reexports: list[str] = field(default_factory=list)
    python_all: list[str] = field(default_factory=list)
    using_namespaces: list[str] = field(default_factory=list)
    # Map (scope_qname_or_empty, var_name) -> tuple of candidate type names
    var_types: dict[tuple[str, str], tuple[str, ...]] = field(default_factory=dict)
    # Map (scope_qname_or_empty, var_name) -> raw aliased name
    var_aliases: dict[tuple[str, str], str] = field(default_factory=dict)
    # Map (class_qname, attr_name) -> tuple of candidate type names
    field_types: dict[tuple[str, str], tuple[str, ...]] = field(default_factory=dict)
    # Map func_qname -> tuple of declared return type names
    func_return_types: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # Map (start_line, start_col) -> DynamicReason
    dynamic_calls: dict[tuple[int, int], DynamicReason] = field(default_factory=dict)
    # Non-call reference sites
    references: list[ReferenceSite] = field(default_factory=list)
    # Framework test markers / synthesized test macros
    test_markers: list[TestMarkerSite] = field(default_factory=list)
    # Annotated test function start lines (e.g. @Test in Java)
    annotated_test_lines: set[int] = field(default_factory=set)
    # Go struct embedded base types: (struct_qname) -> list[embedded_type_name]
    go_embedded_types: dict[str, list[str]] = field(default_factory=dict)
    # Map (scope_qname, var_name) -> call callee for 1-level return-type propagation
    var_call_assigns: dict[tuple[str, str], str] = field(default_factory=dict)
    # C/C++ local/param function-pointer variable names
    func_ptr_vars: set[tuple[str, str]] = field(default_factory=set)


def extract_file_bindings(
    file_rec: FileRecord,
    raw_bytes: bytes,
    file_symbols: list[NodeRecord],
) -> FileBindings:
    """Extract pure intra-file bindings and receiver-type hints without executing code."""
    fb = FileBindings(file_id=file_rec.id, language=file_rec.language)
    lang = file_rec.language
    if lang not in ("python", "javascript", "typescript", "java", "go", "c", "cpp"):
        return fb

    # Map byte spans to enclosing symbol qualified_names
    spans: list[tuple[int, int, NodeKind, str]] = sorted(
        [
            (n.start_byte or 0, n.end_byte or 0, n.kind, n.qualified_name)
            for n in file_symbols
            if n.kind in (NodeKind.CLASS, NodeKind.FUNCTION)
            and n.start_byte is not None
            and n.end_byte is not None
        ],
        key=lambda item: (item[0], -item[1]),
    )

    if lang == "python":
        _extract_python_bindings(fb, raw_bytes, spans)
        return fb

    gkey = "tsx" if (lang == "typescript" and file_rec.repo_rel_path.endswith(".tsx")) else lang
    parser = make_parser(gkey)
    tree = parser.parse(raw_bytes)
    root = tree.root_node

    if lang in ("javascript", "typescript"):
        _extract_js_ts_bindings(fb, root, raw_bytes, spans, is_ts=(lang == "typescript"))
    elif lang == "java":
        _extract_java_bindings(fb, root, raw_bytes, spans)
    elif lang == "go":
        _extract_go_bindings(fb, root, raw_bytes, spans)
    elif lang in ("c", "cpp"):
        _extract_c_cpp_bindings(fb, root, raw_bytes, spans, is_cpp=(lang == "cpp"))
    return fb


def _enclosing_scope(
    spans: list[tuple[int, int, NodeKind, str]],
    s_byte: int,
    e_byte: int,
    *,
    kind_filter: NodeKind | None = None,
    starts: list[int] | None = None,
) -> str:
    hi = bisect_right(starts, s_byte) if starts is not None else len(spans)
    for idx in range(hi - 1, -1, -1):
        _p_s, p_e, p_k, p_q = spans[idx]
        if e_byte <= p_e and (kind_filter is None or p_k == kind_filter):
            return p_q
    return ""


def _clean_type_expr(raw: str) -> str:
    t = raw.strip()
    for ch in ("*", "&", "?"):
        t = t.strip(ch).strip()
    if "[" in t and not t.startswith("["):
        # Python Optional[Foo] or list[Foo]
        head, tail = t.split("[", 1)
        if head.strip() in ("Optional", "Union") and "]" in tail:
            inner = tail.rsplit("]", 1)[0]
            first = inner.split(",")[0].strip()
            if first and first != "None":
                return first
        t = head.strip()
    if "<" in t:
        t = t.split("<", 1)[0].strip()
    if "|" in t:
        parts = [p.strip() for p in t.split("|") if p.strip() not in ("None", "null", "undefined")]
        if parts:
            t = parts[0]
    return t


def _add_type(
    mapping: dict[tuple[str, str], tuple[str, ...]],
    scope: str,
    name: str,
    tname: str,
) -> None:
    clean = _clean_type_expr(tname)
    if not clean or clean in ("Any", "any", "object", "void", "None", "unknown"):
        return
    key = (scope, name)
    existing = mapping.get(key, ())
    if clean not in existing:
        mapping[key] = (*existing, clean)


def _extract_python_bindings(
    fb: FileBindings,
    raw_bytes: bytes,
    spans: list[tuple[int, int, NodeKind, str]],
) -> None:
    # Use tree-sitter for dynamic calls, callbacks, imports, and AST (if valid) for crisp types.
    text = raw_bytes.decode("utf-8", errors="replace")
    parser = make_parser("python")
    ts_tree = parser.parse(raw_bytes)
    _scan_python_ts_calls_and_refs(fb, ts_tree.root_node, raw_bytes, spans)

    try:
        py_ast = ast.parse(text)
    except SyntaxError:
        return

    # Build quick line -> enclosing scope lookup from spans via tree-sitter line starts
    def _scope_for_ast(node: ast.AST) -> tuple[str, str]:
        # Match by line/col against symbol spans
        lineno = getattr(node, "lineno", 1)
        # Approximate enclosing scope by checking spans via ast walk with explicit scope tracking
        _ = lineno
        return ("", "")

    def walk_stmt(node: ast.AST, func_scope: str, class_scope: str) -> None:
        scope = func_scope or class_scope
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name.split(".", 1)[0]
                fb.import_bindings.append(
                    ImportBinding(
                        local_name=local,
                        module_specifier=alias.name,
                        imported_symbol=None,
                    )
                )
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            lvl = node.level or 0
            for alias in node.names:
                if alias.name == "*":
                    fb.import_bindings.append(
                        ImportBinding(
                            local_name="*",
                            module_specifier=mod,
                            imported_symbol="*",
                            is_relative=lvl > 0,
                            relative_level=lvl,
                        )
                    )
                    fb.wildcard_reexports.append(mod)
                else:
                    local = alias.asname or alias.name
                    fb.import_bindings.append(
                        ImportBinding(
                            local_name=local,
                            module_specifier=mod,
                            imported_symbol=alias.name,
                            is_relative=lvl > 0,
                            relative_level=lvl,
                        )
                    )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Find matching function qname by line number
            matched_q = _match_qname_by_line(spans, node.lineno, NodeKind.FUNCTION) or func_scope
            if node.returns is not None:
                ret_t = _clean_type_expr(ast.unparse(node.returns))
                if ret_t:
                    fb.func_return_types[matched_q] = (ret_t,)
            for arg in (
                list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs)
            ):
                if arg.annotation is not None:
                    _add_type(fb.var_types, matched_q, arg.arg, ast.unparse(arg.annotation))
            if node.decorator_list:
                for dec in node.decorator_list:
                    dec_name = ast.unparse(dec).split("(", 1)[0].strip()
                    fb.references.append(
                        ReferenceSite(
                            scope_qname=matched_q or None,
                            target_name=dec_name,
                            ref_kind="decorator",
                            start_line=dec.lineno,
                            start_col=dec.col_offset,
                            end_line=getattr(dec, "end_lineno", dec.lineno) or dec.lineno,
                            end_col=getattr(dec, "end_col_offset", dec.col_offset)
                            or dec.col_offset,
                            start_byte=0,
                            end_byte=0,
                        )
                    )
            for child in node.body:
                walk_stmt(child, matched_q, class_scope)
            return
        elif isinstance(node, ast.ClassDef):
            matched_c = _match_qname_by_line(spans, node.lineno, NodeKind.CLASS) or class_scope
            for child in node.body:
                walk_stmt(child, "", matched_c)
            return
        elif isinstance(node, ast.AnnAssign) and node.annotation is not None:
            t_str = ast.unparse(node.annotation)
            if isinstance(node.target, ast.Name):
                _add_type(fb.var_types, scope, node.target.id, t_str)
            elif (
                isinstance(node.target, ast.Attribute)
                and isinstance(node.target.value, ast.Name)
                and node.target.value.id in ("self", "cls")
                and class_scope
            ):
                _add_type(fb.field_types, class_scope, node.target.attr, t_str)
        elif isinstance(node, ast.Assign):
            # Capture __all__ = [...]
            if (
                not scope
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "__all__"
                and isinstance(node.value, (ast.List, ast.Tuple, ast.Set))
            ):
                for elt in node.value.elts:
                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                        fb.python_all.append(elt.value)

            # Capture aliasing (f = g) and constructor/call assignments (x = Foo())
            if len(node.targets) == 1:
                tgt = node.targets[0]
                if isinstance(tgt, ast.Name):
                    if isinstance(node.value, (ast.Name, ast.Attribute)):
                        fb.var_aliases[(scope, tgt.id)] = ast.unparse(node.value)
                    elif isinstance(node.value, ast.Call):
                        callee = ast.unparse(node.value.func)
                        fb.var_call_assigns[(scope, tgt.id)] = callee
                elif (
                    isinstance(tgt, ast.Attribute)
                    and isinstance(tgt.value, ast.Name)
                    and tgt.value.id in ("self", "cls")
                    and class_scope
                    and isinstance(node.value, ast.Call)
                ):
                    callee = ast.unparse(node.value.func)
                    _add_type(fb.field_types, class_scope, tgt.attr, callee)

        for sub_node in ast.iter_child_nodes(node):
            if isinstance(sub_node, ast.stmt):
                walk_stmt(sub_node, func_scope, class_scope)

    for top in py_ast.body:
        walk_stmt(top, "", "")


def _match_qname_by_line(
    spans: list[tuple[int, int, NodeKind, str]],
    lineno: int,
    kind: NodeKind,
) -> str | None:
    # spans doesn't store line numbers; match lazily if needed via suffix or fallback
    _ = lineno
    _ = kind
    return None


def _scan_python_ts_calls_and_refs(
    fb: FileBindings,
    root: Any,
    raw_bytes: bytes,
    spans: list[tuple[int, int, NodeKind, str]],
) -> None:
    """Scan tree-sitter AST for dynamic calls, callback args, and line->qname mapping."""
    # Also attach line-matched qnames via a second pass using tree-sitter node_span
    func_by_line: dict[int, str] = {}
    class_by_line: dict[int, str] = {}
    starts = [s[0] for s in spans]
    span_exact = {(p_s, p_e): (p_k, p_q) for p_s, p_e, p_k, p_q in spans}
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type in ("function_definition", "class_definition"):
            s_line, _, _, _, s_b, e_b = node_span(node)
            hit = span_exact.get((s_b, e_b))
            if hit is not None:
                p_k, p_q = hit
                if p_k == NodeKind.FUNCTION:
                    func_by_line[s_line] = p_q
                elif p_k == NodeKind.CLASS:
                    class_by_line[s_line] = p_q
        elif node.type == "call":
            s_line, s_col, e_line, e_col, s_b, e_b = node_span(node)
            fn_node = node.child_by_field_name("function")
            if fn_node is not None:
                callee = node_text(fn_node, raw_bytes).strip()
                if callee in ("getattr", "setattr", "delattr", "hasattr"):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.REFLECTION
                elif callee in ("eval", "exec", "compile"):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.EVAL_OR_EXEC
                elif callee in ("__import__", "importlib.import_module", "import_module"):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.DYNAMIC_IMPORT
                elif callee in ("globals", "locals"):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.FUNCTION_POINTER_OR_CALLBACK

            # Non-call identifier/attribute arguments inside call(...) -> callback REFERENCES
            args = node.child_by_field_name("arguments")
            if args is not None:
                scope = _enclosing_scope(spans, s_b, e_b, starts=starts) or None
                for arg in args.named_children:
                    if arg.type in ("identifier", "attribute"):
                        as_l, as_c, ae_l, ae_c, as_b, ae_b = node_span(arg)
                        tgt = node_text(arg, raw_bytes).strip()
                        if tgt and tgt not in ("self", "cls", "True", "False", "None"):
                            fb.references.append(
                                ReferenceSite(
                                    scope_qname=scope,
                                    target_name=tgt,
                                    ref_kind="callback_arg",
                                    start_line=as_l,
                                    start_col=as_c,
                                    end_line=ae_l,
                                    end_col=ae_c,
                                    start_byte=as_b,
                                    end_byte=ae_b,
                                )
                            )
        stack.extend(node.children)

    # Enrich Python AST matching using exact line maps
    text = raw_bytes.decode("utf-8", errors="replace")
    try:
        py_ast = ast.parse(text)
    except SyntaxError:
        return

    def walk_py(node: ast.AST, f_scope: str, c_scope: str) -> None:
        scope = f_scope or c_scope
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fq = func_by_line.get(node.lineno, f_scope)
            if node.returns is not None:
                rt = _clean_type_expr(ast.unparse(node.returns))
                if rt:
                    fb.func_return_types[fq] = (rt,)
            for arg in (
                list(node.args.posonlyargs) + list(node.args.args) + list(node.args.kwonlyargs)
            ):
                if arg.annotation is not None:
                    _add_type(fb.var_types, fq, arg.arg, ast.unparse(arg.annotation))
            for ch in node.body:
                walk_py(ch, fq, c_scope)
            return
        if isinstance(node, ast.ClassDef):
            cq = class_by_line.get(node.lineno, c_scope)
            for ch in node.body:
                walk_py(ch, "", cq)
            return
        if isinstance(node, ast.AnnAssign) and node.annotation is not None:
            t_str = ast.unparse(node.annotation)
            if isinstance(node.target, ast.Name):
                _add_type(fb.var_types, scope, node.target.id, t_str)
            elif (
                isinstance(node.target, ast.Attribute)
                and isinstance(node.target.value, ast.Name)
                and node.target.value.id in ("self", "cls")
                and c_scope
            ):
                _add_type(fb.field_types, c_scope, node.target.attr, t_str)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            tgt = node.targets[0]
            if isinstance(tgt, ast.Name):
                if isinstance(node.value, (ast.Name, ast.Attribute)):
                    fb.var_aliases[(scope, tgt.id)] = ast.unparse(node.value)
                elif isinstance(node.value, ast.Call):
                    callee = ast.unparse(node.value.func)
                    fb.var_call_assigns[(scope, tgt.id)] = callee
            elif (
                isinstance(tgt, ast.Attribute)
                and isinstance(tgt.value, ast.Name)
                and tgt.value.id in ("self", "cls")
                and c_scope
                and isinstance(node.value, ast.Call)
            ):
                _add_type(fb.field_types, c_scope, tgt.attr, ast.unparse(node.value.func))
        for sub_node in ast.iter_child_nodes(node):
            if isinstance(sub_node, ast.stmt):
                walk_py(sub_node, f_scope, c_scope)

    for top in py_ast.body:
        walk_py(top, "", "")


_JS_TS_TARGET_TYPES = frozenset(
    {
        "import_statement",
        "export_statement",
        "variable_declarator",
        "function_declaration",
        "method_definition",
        "arrow_function",
        "public_field_definition",
        "assignment_expression",
        "call_expression",
    }
)


def _extract_js_ts_bindings(
    fb: FileBindings,
    root: Any,
    raw_bytes: bytes,
    spans: list[tuple[int, int, NodeKind, str]],
    *,
    is_ts: bool,
) -> None:
    starts = [s[0] for s in spans]
    stack = [root]
    while stack:
        node = stack.pop()
        ntype = node.type
        if ntype not in _JS_TS_TARGET_TYPES:
            stack.extend(node.children)
            continue
        s_line, s_col, _e_line, _e_col, s_b, e_b = node_span(node)
        scope = _enclosing_scope(spans, s_b, e_b, starts=starts)

        if ntype == "import_statement":
            src_node = node.child_by_field_name("source")
            if src_node is not None:
                spec = node_text(src_node, raw_bytes).strip().strip("'\"`")
                is_rel = spec.startswith(".")
                for ch in node.named_children:
                    if ch.type == "import_clause":
                        _parse_js_import_clause(fb, ch, spec, is_rel, raw_bytes)
        elif node.type == "export_statement":
            src_node = node.child_by_field_name("source")
            if src_node is not None:
                spec = node_text(src_node, raw_bytes).strip().strip("'\"`")
                txt = node_text(node, raw_bytes)
                if "*" in txt.split("from", 1)[0]:
                    fb.wildcard_reexports.append(spec)
                for ch in node.named_children:
                    if ch.type == "export_clause":
                        for es in ch.named_children:
                            if es.type == "export_specifier":
                                nm = es.child_by_field_name("name")
                                al = es.child_by_field_name("alias")
                                if nm is not None:
                                    orig = node_text(nm, raw_bytes).strip()
                                    local = node_text(al, raw_bytes).strip() if al else orig
                                    fb.import_bindings.append(
                                        ImportBinding(
                                            local_name=local,
                                            module_specifier=spec,
                                            imported_symbol=orig,
                                            is_relative=spec.startswith("."),
                                        )
                                    )
        elif node.type == "variable_declarator":
            name_n = node.child_by_field_name("name")
            val_n = node.child_by_field_name("value")
            type_n = node.child_by_field_name("type")
            if is_ts and name_n is not None and type_n is not None and name_n.type == "identifier":
                _add_type(
                    fb.var_types,
                    scope,
                    node_text(name_n, raw_bytes).strip(),
                    node_text(type_n, raw_bytes).lstrip(":"),
                )
            if name_n is not None and val_n is not None:
                if val_n.type == "new_expression":
                    ctor = val_n.child_by_field_name("constructor")
                    if ctor is not None and name_n.type == "identifier":
                        _add_type(
                            fb.var_types,
                            scope,
                            node_text(name_n, raw_bytes).strip(),
                            node_text(ctor, raw_bytes),
                        )
                elif val_n.type == "call_expression":
                    fn_n = val_n.child_by_field_name("function")
                    if fn_n is not None:
                        callee = node_text(fn_n, raw_bytes).strip()
                        if callee == "require":
                            args = val_n.child_by_field_name("arguments")
                            if args is not None and args.named_children:
                                first = args.named_children[0]
                                if first.type == "string":
                                    spec = node_text(first, raw_bytes).strip().strip("'\"`")
                                    if name_n.type == "identifier":
                                        fb.import_bindings.append(
                                            ImportBinding(
                                                local_name=node_text(name_n, raw_bytes).strip(),
                                                module_specifier=spec,
                                                imported_symbol=None,
                                                is_relative=spec.startswith("."),
                                            )
                                        )
                                    elif name_n.type == "object_pattern":
                                        for pat in name_n.named_children:
                                            if pat.type == "shorthand_property_identifier_pattern":
                                                nm = node_text(pat, raw_bytes).strip()
                                                fb.import_bindings.append(
                                                    ImportBinding(
                                                        nm, spec, nm, spec.startswith(".")
                                                    )
                                                )
                                            elif pat.type == "pair_pattern":
                                                k_n = pat.child_by_field_name("key")
                                                v_n = pat.child_by_field_name("value")
                                                if k_n and v_n:
                                                    fb.import_bindings.append(
                                                        ImportBinding(
                                                            node_text(v_n, raw_bytes).strip(),
                                                            spec,
                                                            node_text(k_n, raw_bytes).strip(),
                                                            spec.startswith("."),
                                                        )
                                                    )
                        elif name_n.type == "identifier":
                            fb.var_call_assigns[(scope, node_text(name_n, raw_bytes).strip())] = (
                                callee
                            )
                elif (
                    val_n.type in ("identifier", "member_expression")
                    and name_n.type == "identifier"
                ):
                    fb.var_aliases[(scope, node_text(name_n, raw_bytes).strip())] = node_text(
                        val_n, raw_bytes
                    ).strip()
        elif node.type in ("function_declaration", "method_definition", "arrow_function"):
            # Formal parameter types (TS) & return type
            fn_scope = (
                _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.FUNCTION, starts=starts)
                or scope
            )
            params = node.child_by_field_name("parameters")
            if is_ts and params is not None:
                for p in params.named_children:
                    pname_n = p.child_by_field_name("pattern") or p.child_by_field_name("name")
                    ptype_n = p.child_by_field_name("type")
                    if pname_n is not None and ptype_n is not None:
                        _add_type(
                            fb.var_types,
                            fn_scope,
                            node_text(pname_n, raw_bytes).strip(),
                            node_text(ptype_n, raw_bytes).lstrip(":"),
                        )
            ret_n = node.child_by_field_name("return_type")
            if is_ts and ret_n is not None and fn_scope:
                rt = _clean_type_expr(node_text(ret_n, raw_bytes).lstrip(":"))
                if rt:
                    fb.func_return_types[fn_scope] = (rt,)
        elif node.type == "public_field_definition" and is_ts:
            cls_scope = _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.CLASS, starts=starts)
            name_n = node.child_by_field_name("name")
            type_n = node.child_by_field_name("type")
            if cls_scope and name_n is not None and type_n is not None:
                _add_type(
                    fb.field_types,
                    cls_scope,
                    node_text(name_n, raw_bytes).strip(),
                    node_text(type_n, raw_bytes).lstrip(":"),
                )
        elif node.type == "assignment_expression":
            left = node.child_by_field_name("left")
            right = node.child_by_field_name("right")
            cls_scope = _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.CLASS, starts=starts)
            if left is not None and right is not None and left.type == "member_expression":
                l_txt = node_text(left, raw_bytes).strip()
                if l_txt.startswith("this.") and cls_scope and right.type == "new_expression":
                    ctor = right.child_by_field_name("constructor")
                    if ctor is not None:
                        _add_type(fb.field_types, cls_scope, l_txt[5:], node_text(ctor, raw_bytes))
        elif node.type == "call_expression":
            fn_n = node.child_by_field_name("function")
            if fn_n is not None:
                callee = node_text(fn_n, raw_bytes).strip()
                if callee in ("eval", "Function"):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.EVAL_OR_EXEC
                elif fn_n.type == "import":
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.DYNAMIC_IMPORT
                elif callee == "require":
                    args = node.child_by_field_name("arguments")
                    if (
                        args is None
                        or not args.named_children
                        or args.named_children[0].type != "string"
                    ):
                        fb.dynamic_calls[(s_line, s_col)] = DynamicReason.DYNAMIC_IMPORT
                elif callee.endswith((".bind", ".call", ".apply")):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.THIS_REBINDING
                elif fn_n.type == "subscript_expression":
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.FUNCTION_POINTER_OR_CALLBACK
                elif callee in ("describe", "it", "test"):
                    fb.annotated_test_lines.add(s_line)

            args = node.child_by_field_name("arguments")
            if args is not None:
                for arg in args.named_children:
                    if arg.type in ("identifier", "member_expression"):
                        as_l, as_c, ae_l, ae_c, as_b, ae_b = node_span(arg)
                        tgt = node_text(arg, raw_bytes).strip()
                        if tgt and tgt not in ("this", "true", "false", "null", "undefined"):
                            fb.references.append(
                                ReferenceSite(
                                    scope_qname=scope or None,
                                    target_name=tgt,
                                    ref_kind="callback_arg",
                                    start_line=as_l,
                                    start_col=as_c,
                                    end_line=ae_l,
                                    end_col=ae_c,
                                    start_byte=as_b,
                                    end_byte=ae_b,
                                )
                            )

        stack.extend(node.children)


def _parse_js_import_clause(
    fb: FileBindings,
    clause: Any,
    spec: str,
    is_rel: bool,
    raw_bytes: bytes,
) -> None:
    for ch in clause.named_children:
        if ch.type == "identifier":
            fb.import_bindings.append(
                ImportBinding(node_text(ch, raw_bytes).strip(), spec, "default", is_rel)
            )
        elif ch.type == "namespace_import":
            for sub in ch.named_children:
                if sub.type == "identifier":
                    fb.import_bindings.append(
                        ImportBinding(node_text(sub, raw_bytes).strip(), spec, None, is_rel)
                    )
        elif ch.type == "named_imports":
            for imp_spec in ch.named_children:
                if imp_spec.type == "import_specifier":
                    nm = imp_spec.child_by_field_name("name")
                    al = imp_spec.child_by_field_name("alias")
                    if nm is not None:
                        orig = node_text(nm, raw_bytes).strip()
                        local = node_text(al, raw_bytes).strip() if al else orig
                        fb.import_bindings.append(ImportBinding(local, spec, orig, is_rel))


_JAVA_TARGET_TYPES = frozenset(
    {
        "import_declaration",
        "field_declaration",
        "local_variable_declaration",
        "method_declaration",
        "constructor_declaration",
        "method_invocation",
    }
)


def _extract_java_bindings(
    fb: FileBindings,
    root: Any,
    raw_bytes: bytes,
    spans: list[tuple[int, int, NodeKind, str]],
) -> None:
    starts = [s[0] for s in spans]
    stack = [root]
    while stack:
        node = stack.pop()
        ntype = node.type
        if ntype not in _JAVA_TARGET_TYPES:
            stack.extend(node.children)
            continue
        s_line, s_col, _e_line, _e_col, s_b, e_b = node_span(node)

        if ntype == "import_declaration":
            raw = node_text(node, raw_bytes).strip()
            spec = (
                raw.removeprefix("import")
                .strip()
                .removeprefix("static")
                .strip()
                .rstrip(";")
                .strip()
            )
            if spec.endswith(".*"):
                fb.import_bindings.append(ImportBinding("*", spec, "*"))
            elif "." in spec:
                short = spec.rsplit(".", 1)[-1]
                fb.import_bindings.append(ImportBinding(short, spec, short))
        elif ntype == "field_declaration":
            cls_scope = _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.CLASS, starts=starts)
            if cls_scope:
                t_node = node.child_by_field_name("type")
                if t_node is not None:
                    t_str = node_text(t_node, raw_bytes)
                    for ch in node.named_children:
                        if ch.type == "variable_declarator":
                            nm = ch.child_by_field_name("name")
                            if nm is not None:
                                _add_type(
                                    fb.field_types,
                                    cls_scope,
                                    node_text(nm, raw_bytes).strip(),
                                    t_str,
                                )
        elif ntype == "local_variable_declaration":
            scope = _enclosing_scope(spans, s_b, e_b, starts=starts)
            t_node = node.child_by_field_name("type")
            if t_node is not None:
                t_str = node_text(t_node, raw_bytes).strip()
                for ch in node.named_children:
                    if ch.type == "variable_declarator":
                        nm = ch.child_by_field_name("name")
                        val = ch.child_by_field_name("value")
                        if nm is not None:
                            vname = node_text(nm, raw_bytes).strip()
                            if t_str != "var":
                                _add_type(fb.var_types, scope, vname, t_str)
                            elif val is not None and val.type == "object_creation_expression":
                                ct = val.child_by_field_name("type")
                                if ct is not None:
                                    _add_type(fb.var_types, scope, vname, node_text(ct, raw_bytes))
                            elif val is not None and val.type == "method_invocation":
                                m_nm = val.child_by_field_name("name")
                                if m_nm is not None:
                                    fb.var_call_assigns[(scope, vname)] = node_text(
                                        m_nm, raw_bytes
                                    ).strip()
        elif ntype in ("method_declaration", "constructor_declaration"):
            fn_scope = _enclosing_scope(
                spans, s_b, e_b, kind_filter=NodeKind.FUNCTION, starts=starts
            ) or _enclosing_scope(spans, s_b, e_b, starts=starts)
            if node.type == "method_declaration":
                ret_n = node.child_by_field_name("type")
                if ret_n is not None and fn_scope:
                    rt = _clean_type_expr(node_text(ret_n, raw_bytes))
                    if rt:
                        fb.func_return_types[fn_scope] = (rt,)
            params = node.child_by_field_name("parameters")
            if params is not None:
                for p in params.named_children:
                    if p.type in ("formal_parameter", "spread_parameter"):
                        pt = p.child_by_field_name("type")
                        pn = p.child_by_field_name("name")
                        if pt is not None and pn is not None:
                            _add_type(
                                fb.var_types,
                                fn_scope,
                                node_text(pn, raw_bytes).strip(),
                                node_text(pt, raw_bytes),
                            )
            # Check annotations for @Test / @ParameterizedTest
            for ch in node.named_children:
                if ch.type == "modifiers":
                    mtxt = node_text(ch, raw_bytes)
                    if "@Test" in mtxt or "@ParameterizedTest" in mtxt or "@RepeatedTest" in mtxt:
                        fb.annotated_test_lines.add(s_line)
        elif node.type == "method_invocation":
            obj_n = node.child_by_field_name("object")
            name_n = node.child_by_field_name("name")
            if name_n is not None:
                mname = node_text(name_n, raw_bytes).strip()
                full = f"{node_text(obj_n, raw_bytes).strip()}.{mname}" if obj_n else mname
                if full in ("Class.forName", "MethodHandles.lookup") or mname in (
                    "invoke",
                    "getMethod",
                    "getDeclaredMethod",
                ):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.REFLECTION

        stack.extend(node.children)


_GO_TARGET_TYPES = frozenset(
    {
        "import_spec",
        "type_spec",
        "function_declaration",
        "method_declaration",
        "short_var_declaration",
        "call_expression",
    }
)


def _extract_go_bindings(
    fb: FileBindings,
    root: Any,
    raw_bytes: bytes,
    spans: list[tuple[int, int, NodeKind, str]],
) -> None:
    starts = [s[0] for s in spans]
    stack = [root]
    while stack:
        node = stack.pop()
        ntype = node.type
        if ntype not in _GO_TARGET_TYPES:
            stack.extend(node.children)
            continue
        s_line, s_col, _e_line, _e_col, s_b, e_b = node_span(node)
        scope = _enclosing_scope(spans, s_b, e_b, starts=starts)

        if ntype == "import_spec":
            p_n = node.child_by_field_name("path")
            if p_n is not None:
                spec = node_text(p_n, raw_bytes).strip().strip('"`')
                al_n = node.child_by_field_name("name")
                alias = node_text(al_n, raw_bytes).strip() if al_n else spec.rsplit("/", 1)[-1]
                fb.import_bindings.append(ImportBinding(alias, spec, None, spec.startswith(".")))
        elif node.type == "type_spec":
            cls_scope = _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.CLASS)
            t_n = node.child_by_field_name("type")
            if cls_scope and t_n is not None and t_n.type == "struct_type":
                for fl in t_n.named_children:
                    if fl.type == "field_declaration_list":
                        for fd in fl.named_children:
                            if fd.type == "field_declaration":
                                fn = fd.child_by_field_name("name")
                                ft = fd.child_by_field_name("type")
                                if fn is not None and ft is not None:
                                    _add_type(
                                        fb.field_types,
                                        cls_scope,
                                        node_text(fn, raw_bytes).strip(),
                                        node_text(ft, raw_bytes),
                                    )
                                elif fn is None and ft is not None:
                                    # Embedded struct in Go
                                    emb = _clean_type_expr(node_text(ft, raw_bytes))
                                    if emb:
                                        fb.go_embedded_types.setdefault(cls_scope, []).append(emb)
        elif node.type in ("function_declaration", "method_declaration"):
            fn_scope = _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.FUNCTION) or scope
            if node.type == "method_declaration":
                recv = node.child_by_field_name("receiver")
                if recv is not None:
                    for pd in recv.named_children:
                        rn = pd.child_by_field_name("name")
                        rt = pd.child_by_field_name("type")
                        if rn is not None and rt is not None:
                            _add_type(
                                fb.var_types,
                                fn_scope,
                                node_text(rn, raw_bytes).strip(),
                                node_text(rt, raw_bytes),
                            )
            params = node.child_by_field_name("parameters")
            if params is not None:
                for pd in params.named_children:
                    if pd.type == "parameter_declaration":
                        pt = pd.child_by_field_name("type")
                        if pt is not None:
                            t_txt = node_text(pt, raw_bytes)
                            for ch in pd.named_children:
                                if ch.type == "identifier":
                                    _add_type(
                                        fb.var_types,
                                        fn_scope,
                                        node_text(ch, raw_bytes).strip(),
                                        t_txt,
                                    )
            res_n = node.child_by_field_name("result")
            if res_n is not None and fn_scope:
                rt = _clean_type_expr(node_text(res_n, raw_bytes).strip("()"))
                if rt:
                    fb.func_return_types[fn_scope] = (rt,)
        elif node.type == "short_var_declaration":
            lhs = node.child_by_field_name("left")
            rhs = node.child_by_field_name("right")
            if lhs is not None and rhs is not None:
                l_names = [
                    node_text(c, raw_bytes).strip()
                    for c in lhs.named_children
                    if c.type == "identifier"
                ]
                r_exprs = list(rhs.named_children)
                if len(l_names) == 1 and len(r_exprs) == 1:
                    r0 = r_exprs[0]
                    r_txt = node_text(r0, raw_bytes).strip()
                    if r0.type == "composite_literal":
                        ct = r0.child_by_field_name("type")
                        if ct is not None:
                            _add_type(fb.var_types, scope, l_names[0], node_text(ct, raw_bytes))
                    elif r0.type == "unary_expression" and r_txt.startswith("&"):
                        _add_type(fb.var_types, scope, l_names[0], r_txt[1:].split("{", 1)[0])
                    elif r0.type == "call_expression":
                        fn_n = r0.child_by_field_name("function")
                        if fn_n is not None:
                            fb.var_call_assigns[(scope, l_names[0])] = node_text(
                                fn_n, raw_bytes
                            ).strip()
        elif node.type == "call_expression":
            fn_n = node.child_by_field_name("function")
            if fn_n is not None:
                callee = node_text(fn_n, raw_bytes).strip()
                if callee.startswith("reflect."):
                    fb.dynamic_calls[(s_line, s_col)] = DynamicReason.REFLECTION

        stack.extend(node.children)


_C_CPP_TARGET_TYPES = frozenset(
    {
        "preproc_include",
        "using_declaration",
        "declaration",
        "field_declaration",
        "parameter_declaration",
        "call_expression",
    }
)


def _extract_c_cpp_bindings(
    fb: FileBindings,
    root: Any,
    raw_bytes: bytes,
    spans: list[tuple[int, int, NodeKind, str]],
    *,
    is_cpp: bool,
) -> None:
    starts = [s[0] for s in spans]
    stack = [root]
    pending_c_calls: list[tuple[Any, str, int, int]] = []
    while stack:
        node = stack.pop()
        ntype = node.type
        if ntype not in _C_CPP_TARGET_TYPES:
            stack.extend(node.children)
            continue
        s_line, s_col, e_line, e_col, s_b, e_b = node_span(node)
        scope = _enclosing_scope(spans, s_b, e_b, starts=starts)

        if ntype == "preproc_include":
            p_n = node.child_by_field_name("path")
            if p_n is not None:
                raw_p = node_text(p_n, raw_bytes).strip()
                is_q = raw_p.startswith('"')
                spec = raw_p.strip('"').strip("<>").strip()
                fb.import_bindings.append(
                    ImportBinding(spec, spec, None, is_relative=is_q, is_quoted_include=is_q)
                )
        elif is_cpp and node.type == "using_declaration":
            txt = node_text(node, raw_bytes).strip().rstrip(";").strip()
            if txt.startswith("using namespace "):
                fb.using_namespaces.append(txt[len("using namespace ") :].strip())
            elif txt.startswith("using "):
                tgt = txt[len("using ") :].strip()
                short = tgt.rsplit("::", 1)[-1]
                fb.import_bindings.append(ImportBinding(short, tgt, short))
        elif node.type == "declaration":
            t_n = node.child_by_field_name("type")
            d_n = node.child_by_field_name("declarator")
            if t_n is not None and d_n is not None:
                t_str = node_text(t_n, raw_bytes)
                if _is_func_ptr_declarator(d_n):
                    fp_name = _c_func_ptr_name(d_n, raw_bytes)
                    if fp_name:
                        fb.func_ptr_vars.add((scope, fp_name))
                else:
                    vname = _c_decl_ident(d_n, raw_bytes)
                    if vname and d_n.type != "function_declarator":
                        _add_type(fb.var_types, scope, vname, t_str)
        elif node.type == "field_declaration":
            cls_scope = _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.CLASS, starts=starts)
            if cls_scope:
                t_n = node.child_by_field_name("type")
                d_n = node.child_by_field_name("declarator")
                if t_n is not None and d_n is not None and d_n.type != "function_declarator":
                    vname = _c_decl_ident(d_n, raw_bytes)
                    if vname:
                        _add_type(fb.field_types, cls_scope, vname, node_text(t_n, raw_bytes))
        elif node.type == "parameter_declaration":
            fn_scope = (
                _enclosing_scope(spans, s_b, e_b, kind_filter=NodeKind.FUNCTION, starts=starts)
                or scope
            )
            t_n = node.child_by_field_name("type")
            d_n = node.child_by_field_name("declarator")
            if t_n is not None and d_n is not None:
                if _is_func_ptr_declarator(d_n):
                    fp_name = _c_func_ptr_name(d_n, raw_bytes)
                    if fp_name:
                        fb.func_ptr_vars.add((fn_scope, fp_name))
                else:
                    vname = _c_decl_ident(d_n, raw_bytes)
                    if vname:
                        _add_type(fb.var_types, fn_scope, vname, node_text(t_n, raw_bytes))
        elif node.type == "call_expression":
            fn_n = node.child_by_field_name("function")
            if fn_n is not None:
                callee = node_text(fn_n, raw_bytes).strip()
                pending_c_calls.append((fn_n, scope, s_line, s_col))
                if callee in ("TEST", "TEST_F", "TEST_P", "TEST_CASE", "SCENARIO"):
                    args = node.child_by_field_name("arguments")
                    test_name = f"test_{s_line}"
                    if args is not None and args.named_children:
                        raw_t = "_".join(
                            node_text(a, raw_bytes).strip().strip('"').replace(" ", "_")
                            for a in args.named_children[:2]
                        )
                        if raw_t:
                            test_name = raw_t
                    fb.test_markers.append(
                        TestMarkerSite(
                            name=test_name,
                            raw_kind="test_macro",
                            start_line=s_line,
                            start_col=s_col,
                            end_line=e_line,
                            end_col=e_col,
                            start_byte=s_b,
                            end_byte=e_b,
                        )
                    )

        stack.extend(node.children)

    for fn_n, c_scope, c_line, c_col in pending_c_calls:
        callee = node_text(fn_n, raw_bytes).strip()
        if (
            fn_n.type == "parenthesized_expression"
            or callee.startswith("(*")
            or (c_scope, callee) in fb.func_ptr_vars
        ):
            fb.dynamic_calls[(c_line, c_col)] = DynamicReason.FUNCTION_POINTER_OR_CALLBACK


def _c_decl_ident(decl: Any, raw_bytes: bytes) -> str:
    curr = decl
    while curr is not None:
        if curr.type in ("identifier", "field_identifier"):
            return node_text(curr, raw_bytes).strip()
        if curr.type == "init_declarator":
            curr = curr.child_by_field_name("declarator")
            continue
        if curr.type in ("pointer_declarator", "reference_declarator", "array_declarator"):
            curr = curr.child_by_field_name("declarator")
            continue
        break
    return ""


def _is_func_ptr_declarator(decl: Any) -> bool:
    curr = decl
    if curr.type == "init_declarator":
        curr = curr.child_by_field_name("declarator")
    if curr is not None and curr.type == "function_declarator":
        inner = curr.child_by_field_name("declarator")
        if inner is not None and inner.type == "parenthesized_declarator":
            return True
    return False


def _c_func_ptr_name(decl: Any, raw_bytes: bytes) -> str:
    curr = decl
    if curr.type == "init_declarator":
        curr = curr.child_by_field_name("declarator")
    while curr is not None:
        if curr.type in ("identifier", "field_identifier"):
            return node_text(curr, raw_bytes).strip()
        if curr.type == "parenthesized_declarator" and curr.named_children:
            curr = curr.named_children[0]
            continue
        sub = curr.child_by_field_name("declarator")
        if sub is not None:
            curr = sub
            continue
        break
    return ""
