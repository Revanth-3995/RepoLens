"""C and C++ Tier 1 adapters with deterministic macro-neutralisation retry-parse."""

from __future__ import annotations

import bisect
import posixpath
import re
from typing import Any

from repolens import __version__
from repolens.adapters.base import (
    CallFact,
    CapabilityManifest,
    ExtractedFacts,
    ImportFact,
    InheritanceFact,
    LanguageAdapter,
    SourceFile,
    SymbolFact,
)
from repolens.adapters.ts_utils import make_parser, node_span, node_text, run_query
from repolens.graph.enums import EdgeKind, NodeKind, ParseStatus, Tier, Visibility
from repolens.graph.ids import make_diagnostic_id
from repolens.graph.ir import DiagnosticRecord

_HEADER_EXTS: tuple[str, ...] = (".h", ".hpp", ".hh", ".hxx")

# Built-in export/calling-convention/attribute/namespace macros that confuse tree-sitter C/C++.
# Replaced with equal-length ASCII spaces ONLY on retry-parse when initial parse has errors.
BUILTIN_MACRO_TOKENS: frozenset[str] = frozenset(
    {
        "CJSON_CDECL",
        "CJSON_STDCALL",
        "__cdecl",
        "__stdcall",
        "__fastcall",
        "FMT_BEGIN_NAMESPACE",
        "FMT_END_NAMESPACE",
        "FMT_BEGIN_EXPORT",
        "FMT_END_EXPORT",
        "FMT_CONSTEXPR",
        "FMT_CONSTEXPR20",
        "FMT_CONSTEXPR_STRING",
        "FMT_API",
        "FMT_NODISCARD",
        "FMT_INLINE",
        "FMT_HEADER_ONLY",
        "FMT_DEPRECATED",
        "FMT_NORETURN",
        "DOCTEST_INTERFACE",
        "DOCTEST_INTERFACE_DECL",
        "DOCTEST_INTERFACE_DEF",
        "DOCTEST_NOINLINE",
        "DOCTEST_CONSTEXPR",
        "DOCTEST_SYMBOL_EXPORT",
        "DOCTEST_SYMBOL_IMPORT",
        "DOCTEST_SUPPRESS_PRIVATE_WARNINGS_PUSH",
        "DOCTEST_SUPPRESS_PRIVATE_WARNINGS_POP",
        "DOCTEST_SUPPRESS_COMMON_WARNINGS_PUSH",
        "DOCTEST_SUPPRESS_COMMON_WARNINGS_POP",
        "DOCTEST_NORETURN",
        "DOCTEST_NODISCARD",
    }
)

_RETURN_WRAPPER_MACRO_RE = re.compile(r"\b(CJSON_PUBLIC)\s*\(([^()\n]*)\)")
_MACRO_CALL_RE = re.compile(
    r"\b(?:DOCTEST_MSVC_SUPPRESS_WARNING|DOCTEST_CLANG_SUPPRESS_WARNING"
    r"|DOCTEST_GCC_SUPPRESS_WARNING|DOCTEST_DEFINE_DEFAULTS|FMT_ENABLE_IF"
    r"|__declspec|__attribute__)\s*\([^()\n]*\)"
)
_ALLCAPS_MACRO_LINE_RE = re.compile(r"(?m)^([ \t]*)([A-Z][A-Z0-9_]{3,}(?:\([^()\n]*\))?)[ \t]*$")


def neutralise_macros_preserve_offsets(
    raw_bytes: bytes,
    extra_macros: frozenset[str] = frozenset(),
) -> tuple[bytes, int]:
    """Replace known attribute/export/standalone macros with equal-length spaces.

    Preserves every newline and byte offset so source coordinates match the original file.
    Returns (neutralised_bytes, replacement_count).
    """
    text = raw_bytes.decode("latin-1")
    replacements = 0
    tokens = BUILTIN_MACRO_TOKENS | extra_macros

    def _space_match(m: re.Match[str]) -> str:
        nonlocal replacements
        replacements += 1
        return " " * len(m.group(0))

    def _unwrap_return_type(m: re.Match[str]) -> str:
        nonlocal replacements
        replacements += 1
        full = m.group(0)
        inner = m.group(2)
        inner_start = m.start(2) - m.start(0)
        inner_end = m.end(2) - m.start(0)
        return (" " * inner_start) + inner + (" " * (len(full) - inner_end))

    # 1. Unwrap return-type wrapper macros like CJSON_PUBLIC(cJSON *) -> spaces + cJSON * + space
    text = _RETURN_WRAPPER_MACRO_RE.sub(_unwrap_return_type, text)

    # 2. Neutralise parenthesized export/warning macros on a single line
    text = _MACRO_CALL_RE.sub(_space_match, text)

    # 2. Neutralise known token macros (word-boundary safe)
    if tokens:
        joined = "|".join(re.escape(t) for t in sorted(tokens, key=len, reverse=True))
        tok_pat = re.compile(r"\b(?:" + joined + r")\b")
        text = tok_pat.sub(_space_match, text)

    # 3. Neutralise standalone ALL_CAPS macro lines (like DOCTEST_SUPPRESS_... without semicolons)
    def _line_macro(m: re.Match[str]) -> str:
        nonlocal replacements
        tok = m.group(2)
        if tok.startswith(("TRUE", "FALSE", "NULL", "EOF")):
            return m.group(0)
        replacements += 1
        return m.group(1) + (" " * len(tok))

    text = _ALLCAPS_MACRO_LINE_RE.sub(_line_macro, text)
    return (text.encode("latin-1"), replacements)


class _BaseCCppAdapter(LanguageAdapter):
    """Pure, stateless extractor shared by C and C++."""

    _language: str
    _extractor_name: str
    _grammar_key: str
    _query_file: str
    _is_cpp: bool
    EXTRACTOR_VERSION = __version__

    def extract(
        self,
        source_file: SourceFile,
        *,
        extra_macros: frozenset[str] = frozenset(),
        enable_macro_retry: bool = True,
    ) -> ExtractedFacts:
        mod_qname = posixpath.splitext(source_file.repo_rel_path)[0]
        mod_name = posixpath.basename(mod_qname)
        is_header = source_file.repo_rel_path.lower().endswith(_HEADER_EXTS)

        parser = make_parser(self._grammar_key)
        raw_bytes = source_file.raw_bytes
        tree = parser.parse(raw_bytes)
        root = tree.root_node

        diagnostics: list[DiagnosticRecord] = []
        used_retry = False

        if root.has_error and enable_macro_retry:
            neutral_bytes, rep_count = neutralise_macros_preserve_offsets(
                raw_bytes, extra_macros=extra_macros
            )
            if rep_count > 0:
                retry_tree = parser.parse(neutral_bytes)
                orig_errs = _count_ts_errors(root)
                retry_errs = _count_ts_errors(retry_tree.root_node)
                if retry_errs < orig_errs:
                    root = retry_tree.root_node
                    raw_bytes = neutral_bytes
                    used_retry = True
                    msg_r = (
                        f"Neutralised {rep_count} macro tokens (errors {orig_errs}->{retry_errs})"
                    )
                    diagnostics.append(
                        DiagnosticRecord(
                            id=make_diagnostic_id(
                                source_file.repo_rel_path,
                                "parse",
                                "MACRO_NEUTRALISED_REPARSE",
                                msg_r,
                            ),
                            file_path=source_file.repo_rel_path,
                            stage="parse",
                            severity="info",
                            reason_code="MACRO_NEUTRALISED_REPARSE",
                            message=msg_r,
                        )
                    )

        if root.has_error:
            parse_status = ParseStatus.PARTIAL
            msg = "Tree-sitter reported syntax errors; partial facts extracted"
            if used_retry:
                msg = "Tree-sitter reported remaining syntax errors after macro neutralisation"
            diagnostics.append(
                DiagnosticRecord(
                    id=make_diagnostic_id(
                        source_file.repo_rel_path,
                        "parse",
                        "SYNTAX_ERROR_PARTIAL",
                        msg,
                    ),
                    file_path=source_file.repo_rel_path,
                    stage="parse",
                    severity="warning",
                    reason_code="SYNTAX_ERROR_PARTIAL",
                    message=msg,
                )
            )
        else:
            parse_status = ParseStatus.PARSED

        matches = run_query(self._grammar_key, self._query_file, root)

        namespace_spans: list[tuple[int, int, str]] = []
        def_nodes: list[tuple[NodeKind, str, Any]] = []
        decl_nodes: list[Any] = []
        include_nodes: list[Any] = []
        call_nodes: list[Any] = []
        seen_spans: set[tuple[str, int, int]] = set()

        for _, captures in matches:
            for cap_name, nodes in captures.items():
                for node in nodes:
                    key = (cap_name, int(node.start_byte), int(node.end_byte))
                    if key in seen_spans:
                        continue
                    seen_spans.add(key)

                    if cap_name == "include.stmt":
                        include_nodes.append(node)
                    elif cap_name == "namespace.def":
                        n_node = node.child_by_field_name("name")
                        if n_node is not None:
                            ns = node_text(n_node, raw_bytes).strip()
                            if ns:
                                namespace_spans.append(
                                    (int(node.start_byte), int(node.end_byte), ns)
                                )
                    elif cap_name in ("class.def", "struct.def", "union.def", "enum.def"):
                        def_nodes.append((NodeKind.CLASS, cap_name.split(".")[0], node))
                    elif cap_name == "func.def":
                        def_nodes.append((NodeKind.FUNCTION, "function", node))
                    elif cap_name == "func.decl":
                        decl_nodes.append(node)
                    elif cap_name == "call.expr":
                        call_nodes.append(node)

        namespace_spans.sort(key=lambda item: (item[0], -item[1]))
        def_nodes.sort(key=lambda item: (int(item[2].start_byte), -int(item[2].end_byte)))

        # Pre-compute access_specifier byte tables per class/struct body for O(log M) visibility
        access_tables: dict[int, tuple[list[int], list[Visibility]]] = {}
        if self._is_cpp:
            for kind, _rk, cnode in def_nodes:
                if kind == NodeKind.CLASS:
                    body = cnode.child_by_field_name("body")
                    if body is not None:
                        positions: list[int] = []
                        vises: list[Visibility] = []
                        for ch in body.named_children:
                            if ch.type == "access_specifier":
                                spec = node_text(ch, raw_bytes).strip().rstrip(":").lower()
                                v = (
                                    Visibility.PRIVATE
                                    if spec == "private"
                                    else Visibility.PROTECTED
                                    if spec == "protected"
                                    else Visibility.PUBLIC
                                )
                                positions.append(int(ch.start_byte))
                                vises.append(v)
                        if positions:
                            access_tables[int(body.start_byte)] = (positions, vises)

        scope_entries: list[tuple[int, int, NodeKind, str]] = []
        symbols: list[SymbolFact] = []
        inheritances: list[InheritanceFact] = []
        defined_qnames: set[str] = set()

        def process_symbol(kind: NodeKind, raw_kind: str, node: Any) -> None:
            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)

            if kind == NodeKind.CLASS:
                name_node = node.child_by_field_name("name")
                if name_node is None:
                    return
                sym_name = node_text(name_node, raw_bytes).strip()
                param_sig = ""
            else:
                fn_decl = _find_function_declarator(node)
                if fn_decl is None:
                    return
                sym_name = _extract_declarator_name(fn_decl, raw_bytes)
                param_sig = _extract_c_param_types(fn_decl, raw_bytes) if self._is_cpp else ""

            if not sym_name:
                return

            parent_qname: str | None = None
            parent_kind: NodeKind | None = None
            for p_start, p_end, p_kind, p_qname in reversed(scope_entries):
                if p_start <= s_byte and e_byte <= p_end:
                    parent_qname = p_qname
                    parent_kind = p_kind
                    break

            sep = "::" if self._is_cpp else "."
            if parent_qname is not None:
                prefix = parent_qname
            elif self._is_cpp:
                ns_parts = [
                    ns for ns_s, ns_e, ns in namespace_spans if ns_s <= s_byte and e_byte <= ns_e
                ]
                prefix = "::".join([mod_qname, *ns_parts])
            else:
                prefix = mod_qname

            if kind == NodeKind.CLASS:
                qname = f"{prefix}{sep}{sym_name}"
                if self._is_cpp:
                    inheritances.extend(_extract_cpp_inheritance(node, qname, raw_bytes))
            elif self._is_cpp:
                qname = f"{prefix}::{sym_name}({param_sig})"
            else:
                qname = f"{prefix}.{sym_name}"

            if raw_kind == "function" and parent_kind == NodeKind.CLASS:
                raw_kind = "method"
            if node.parent is not None and node.parent.type == "template_declaration":
                raw_kind = f"template_{raw_kind}"

            scope_entries.append((s_byte, e_byte, kind, qname))
            defined_qnames.add(qname)
            vis = _extract_c_cpp_visibility_fast(
                node, raw_bytes, is_cpp=self._is_cpp, access_tables=access_tables
            )
            sig = _extract_c_cpp_signature(node, raw_bytes)
            doc = _extract_leading_comment(node, raw_bytes)
            is_test = source_file.is_test or sym_name.lower().startswith("test")

            symbols.append(
                SymbolFact(
                    kind=kind,
                    raw_kind=raw_kind,
                    name=sym_name,
                    qualified_name=qname,
                    parent_qualified_name=parent_qname,
                    start_line=s_line,
                    start_col=s_col,
                    end_line=e_line,
                    end_col=e_col,
                    start_byte=s_byte,
                    end_byte=e_byte,
                    signature=sig,
                    docstring=doc,
                    visibility=vis,
                    is_test=is_test,
                )
            )

        for kind, raw_kind, node in def_nodes:
            process_symbol(kind, raw_kind, node)

        if is_header:
            decl_nodes.sort(key=lambda n: int(n.start_byte))
            for d_node in decl_nodes:
                fn_decl = _find_function_declarator(d_node)
                if fn_decl is None:
                    continue
                sym_name = _extract_declarator_name(fn_decl, raw_bytes)
                if not sym_name:
                    continue
                if any(q.endswith(f".{sym_name}") or f"::{sym_name}(" in q for q in defined_qnames):
                    continue
                process_symbol(NodeKind.FUNCTION, "declaration", d_node)

        imports: list[ImportFact] = []
        include_nodes.sort(key=lambda n: int(n.start_byte))
        for inc_node in include_nodes:
            path_node = inc_node.child_by_field_name("path")
            if path_node is None:
                continue
            raw_path = node_text(path_node, raw_bytes).strip()
            is_quoted = raw_path.startswith('"')
            spec = raw_path.strip('"').strip("<>").strip()
            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(inc_node)
            imports.append(
                ImportFact(
                    raw_statement=node_text(inc_node, raw_bytes).strip(),
                    module_specifier=spec,
                    is_relative=is_quoted,
                    is_quoted_include=is_quoted,
                    start_line=s_line,
                    start_col=s_col,
                    end_line=e_line,
                    end_col=e_col,
                    start_byte=s_byte,
                    end_byte=e_byte,
                )
            )

        calls: list[CallFact] = []
        call_nodes.sort(key=lambda n: int(n.start_byte))
        for c_node in call_nodes:
            fn_node = c_node.child_by_field_name("function")
            if fn_node is None:
                continue
            callee = node_text(fn_node, raw_bytes).strip()
            if not callee:
                continue
            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(c_node)
            caller_qname: str | None = None
            for p_start, p_end, _p_kind, p_qname in reversed(scope_entries):
                if p_start <= s_byte and e_byte <= p_end:
                    caller_qname = p_qname
                    break
            calls.append(
                CallFact(
                    caller_qualified_name=caller_qname,
                    callee_name=callee,
                    start_line=s_line,
                    start_col=s_col,
                    end_line=e_line,
                    end_col=e_col,
                    start_byte=s_byte,
                    end_byte=e_byte,
                )
            )

        return ExtractedFacts(
            language=self._language,
            tier=Tier.TIER_1,
            extractor_name=self._extractor_name,
            extractor_version=self.EXTRACTOR_VERSION,
            parse_status=parse_status,
            module_name=mod_name,
            module_qualified_name=mod_qname,
            symbols=symbols,
            imports=imports,
            calls=calls,
            inheritances=inheritances,
            diagnostics=diagnostics,
        )


class CAdapter(_BaseCCppAdapter):
    """Tier 1 adapter for C (.c, .h)."""

    _language = "c"
    _extractor_name = "repolens-c"
    _grammar_key = "c"
    _query_file = "c.scm"
    _is_cpp = False

    def capabilities(self) -> CapabilityManifest:
        return CapabilityManifest(
            language="c",
            tier=Tier.TIER_1,
            extractor_name=self._extractor_name,
            extractor_version=self.EXTRACTOR_VERSION,
            file_extensions=(".c", ".h"),
            resolution_depth="partial",
            supports_symbols=True,
            supports_containment=True,
            supports_imports=True,
            supports_calls=True,
            supports_inheritance=False,
            supports_implements=False,
            supports_docstrings=True,
            supports_visibility=True,
            supports_complexity_ast=True,
            supports_member_calls=False,
            supports_receiver_inference=False,
            supports_cha=False,
            supports_overloads_by_arity=False,
        )


class CppAdapter(_BaseCCppAdapter):
    """Tier 1 adapter for C++ (.cpp, .cc, .cxx, .hpp, .hh, .hxx)."""

    _language = "cpp"
    _extractor_name = "repolens-cpp"
    _grammar_key = "cpp"
    _query_file = "cpp.scm"
    _is_cpp = True

    def capabilities(self) -> CapabilityManifest:
        return CapabilityManifest(
            language="cpp",
            tier=Tier.TIER_1,
            extractor_name=self._extractor_name,
            extractor_version=self.EXTRACTOR_VERSION,
            file_extensions=(".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx", ".ipp", ".tpp"),
            resolution_depth="partial",
            supports_symbols=True,
            supports_containment=True,
            supports_imports=True,
            supports_calls=True,
            supports_inheritance=True,
            supports_implements=False,
            supports_docstrings=True,
            supports_visibility=True,
            supports_complexity_ast=True,
            supports_member_calls=True,
            supports_receiver_inference=True,
            supports_cha=True,
            supports_overloads_by_arity=True,
        )


def _count_ts_errors(root: Any) -> int:
    count = 0
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type == "ERROR" or node.is_missing:
            count += 1
        elif node.has_error:
            stack.extend(node.children)
    return count


def _find_function_declarator(node: Any) -> Any | None:
    if node.type == "function_declarator":
        return node
    decl = node.child_by_field_name("declarator")
    while decl is not None:
        if decl.type == "function_declarator":
            return decl
        decl = decl.child_by_field_name("declarator")
    return None


def _extract_declarator_name(fn_decl: Any, raw_bytes: bytes) -> str:
    target = fn_decl.child_by_field_name("declarator")
    while target is not None and target.type in ("pointer_declarator", "reference_declarator"):
        target = target.child_by_field_name("declarator")
    if target is None:
        return ""
    return node_text(target, raw_bytes).strip()


def _extract_c_param_types(fn_decl: Any, raw_bytes: bytes) -> str:
    params = fn_decl.child_by_field_name("parameters")
    if params is None:
        return ""
    types: list[str] = []
    for child in params.named_children:
        if child.type in ("parameter_declaration", "optional_parameter_declaration"):
            t_node = child.child_by_field_name("type")
            if t_node is not None:
                types.append("".join(node_text(t_node, raw_bytes).split()))
        elif child.type == "variadic_parameter_declaration":
            types.append("...")
    return ",".join(types)


def _extract_cpp_inheritance(
    node: Any, child_qname: str, raw_bytes: bytes
) -> list[InheritanceFact]:
    s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)
    facts: list[InheritanceFact] = []
    for child in node.named_children:
        if child.type == "base_class_clause":
            for sub in child.named_children:
                if sub.type in ("type_identifier", "qualified_identifier", "template_type"):
                    txt = node_text(sub, raw_bytes).strip()
                    if "<" in txt:
                        txt = txt.split("<", 1)[0].strip()
                    if txt:
                        facts.append(
                            InheritanceFact(
                                child_qualified_name=child_qname,
                                parent_name=txt,
                                edge_kind=EdgeKind.INHERITS,
                                start_line=s_line,
                                start_col=s_col,
                                end_line=e_line,
                                end_col=e_col,
                                start_byte=s_byte,
                                end_byte=e_byte,
                            )
                        )
    return facts


def _extract_c_cpp_visibility_fast(
    node: Any,
    raw_bytes: bytes,
    *,
    is_cpp: bool,
    access_tables: dict[int, tuple[list[int], list[Visibility]]],
) -> Visibility:
    for child in node.named_children:
        if (
            child.type == "storage_class_specifier"
            and node_text(child, raw_bytes).strip() == "static"
        ):
            return Visibility.PRIVATE
    if is_cpp and node.parent is not None:
        table = access_tables.get(int(node.parent.start_byte))
        if table is not None:
            positions, vises = table
            idx = bisect.bisect_right(positions, int(node.start_byte)) - 1
            if idx >= 0:
                return vises[idx]
    return Visibility.PUBLIC


def _extract_c_cpp_signature(node: Any, raw_bytes: bytes) -> str:
    raw = node_text(node, raw_bytes)
    head = raw.split("{", 1)[0].rstrip(";").strip()
    return " ".join(head.split())


def _extract_leading_comment(node: Any, raw_bytes: bytes) -> str | None:
    prev = node.prev_named_sibling
    if prev is not None and prev.type == "comment":
        return node_text(prev, raw_bytes).strip()
    return None
