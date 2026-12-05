"""JavaScript, JSX, TypeScript, and TSX Tier 1 adapters."""

from __future__ import annotations

import posixpath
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


class _BaseJsTsAdapter(LanguageAdapter):
    """Shared pure stateless extractor parameterized for JS/JSX/TS/TSX."""

    _language: str
    _extractor_name: str
    _is_typescript: bool

    def _grammar_for_path(self, repo_rel_path: str) -> tuple[str, str]:
        if not self._is_typescript:
            return ("javascript", "javascript.scm")
        if repo_rel_path.lower().endswith(".tsx"):
            return ("tsx", "tsx.scm")
        return ("typescript", "typescript.scm")

    def extract(self, source_file: SourceFile) -> ExtractedFacts:
        mod_qname = posixpath.splitext(source_file.repo_rel_path)[0]
        mod_name = posixpath.basename(mod_qname)

        grammar_key, query_file = self._grammar_for_path(source_file.repo_rel_path)
        parser = make_parser(grammar_key)
        raw_bytes = source_file.raw_bytes
        tree = parser.parse(raw_bytes)
        root = tree.root_node

        diagnostics: list[DiagnosticRecord] = []
        if root.has_error:
            parse_status = ParseStatus.PARTIAL
            msg = "Tree-sitter reported syntax errors; partial facts extracted"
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

        matches = run_query(grammar_key, query_file, root)

        raw_defs: list[tuple[NodeKind, str, str, Any, Any]] = []
        import_nodes: list[Any] = []
        call_nodes: list[tuple[str, Any]] = []
        seen_spans: set[tuple[str, int, int]] = set()

        for _, captures in matches:
            if "var_fn.def" in captures and "var_fn.name" in captures and "var_fn.val" in captures:
                def_n = captures["var_fn.def"][0]
                name_n = captures["var_fn.name"][0]
                val_n = captures["var_fn.val"][0]
                key = ("var_fn", int(val_n.start_byte), int(val_n.end_byte))
                if key not in seen_spans:
                    seen_spans.add(key)
                    raw_kind = (
                        "arrow_function"
                        if val_n.type == "arrow_function"
                        else "function_expression"
                    )
                    raw_defs.append(
                        (
                            NodeKind.FUNCTION,
                            raw_kind,
                            node_text(name_n, raw_bytes).strip(),
                            val_n,
                            def_n,
                        )
                    )
                continue

            if (
                "field_fn.def" in captures
                and "field_fn.name" in captures
                and "field_fn.val" in captures
            ):
                def_n = captures["field_fn.def"][0]
                name_n = captures["field_fn.name"][0]
                val_n = captures["field_fn.val"][0]
                key = ("field_fn", int(val_n.start_byte), int(val_n.end_byte))
                if key not in seen_spans:
                    seen_spans.add(key)
                    raw_defs.append(
                        (
                            NodeKind.FUNCTION,
                            "arrow_function" if val_n.type == "arrow_function" else "method",
                            node_text(name_n, raw_bytes).strip(),
                            val_n,
                            def_n,
                        )
                    )
                continue

            for cap_name, nodes in captures.items():
                for node in nodes:
                    key = (cap_name, int(node.start_byte), int(node.end_byte))
                    if key in seen_spans:
                        continue
                    seen_spans.add(key)

                    if cap_name in ("class.def", "interface.def", "enum.def"):
                        name_n = node.child_by_field_name("name")
                        if name_n is not None:
                            rk = cap_name.split(".")[0]
                            raw_defs.append(
                                (
                                    NodeKind.CLASS,
                                    rk,
                                    node_text(name_n, raw_bytes).strip(),
                                    node,
                                    node,
                                )
                            )
                    elif cap_name in ("func.def", "method.def"):
                        name_n = node.child_by_field_name("name")
                        if name_n is not None:
                            rk = "method" if cap_name == "method.def" else "function"
                            raw_defs.append(
                                (
                                    NodeKind.FUNCTION,
                                    rk,
                                    node_text(name_n, raw_bytes).strip(),
                                    node,
                                    node,
                                )
                            )
                    elif cap_name in ("import.stmt", "export_from.stmt"):
                        import_nodes.append(node)
                    elif cap_name in ("call.expr", "new.expr"):
                        call_nodes.append((cap_name, node))

        raw_defs.sort(key=lambda item: (int(item[3].start_byte), -int(item[3].end_byte)))

        scope_entries: list[tuple[int, int, NodeKind, str]] = []
        symbols: list[SymbolFact] = []
        inheritances: list[InheritanceFact] = []

        for kind, raw_kind, sym_name, span_node, sig_node in raw_defs:
            if not sym_name:
                continue
            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(span_node)

            parent_qname: str | None = None
            for p_start, p_end, _p_kind, p_qname in reversed(scope_entries):
                if p_start <= s_byte and e_byte <= p_end:
                    parent_qname = p_qname
                    break

            qname = f"{parent_qname}.{sym_name}" if parent_qname else f"{mod_qname}.{sym_name}"
            scope_entries.append((s_byte, e_byte, kind, qname))

            if kind == NodeKind.CLASS:
                inheritances.extend(
                    _extract_js_ts_inheritance(
                        span_node, qname, raw_bytes, is_ts=self._is_typescript
                    )
                )

            sig = _extract_js_ts_signature(sig_node, raw_bytes)
            vis = (
                _extract_ts_visibility(sig_node, raw_bytes)
                if self._is_typescript
                else Visibility.UNKNOWN
            )
            doc = _extract_leading_jsdoc(sig_node, raw_bytes)
            is_test = source_file.is_test or sym_name.startswith("test")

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

        imports: list[ImportFact] = []
        import_nodes.sort(key=lambda n: int(n.start_byte))
        for imp_node in import_nodes:
            imp = _extract_esm_import(imp_node, raw_bytes)
            if imp is not None:
                imports.append(imp)

        calls: list[CallFact] = []
        call_nodes.sort(key=lambda item: int(item[1].start_byte))
        for cap_name, c_node in call_nodes:
            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(c_node)
            caller_qname: str | None = None
            for p_start, p_end, _p_kind, p_qname in reversed(scope_entries):
                if p_start <= s_byte and e_byte <= p_end:
                    caller_qname = p_qname
                    break

            if cap_name == "new.expr":
                ctor_node = c_node.child_by_field_name("constructor")
                if ctor_node is None:
                    continue
                callee = node_text(ctor_node, raw_bytes).strip()
                if callee:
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
                continue

            fn_node = c_node.child_by_field_name("function")
            if fn_node is None:
                continue
            callee = node_text(fn_node, raw_bytes).strip()
            if not callee:
                continue

            # Dynamic import() or require(...)
            if fn_node.type == "import":
                arg_str = _first_string_arg(c_node, raw_bytes)
                imports.append(
                    ImportFact(
                        raw_statement=node_text(c_node, raw_bytes).strip(),
                        module_specifier=arg_str or callee,
                        is_relative=(arg_str.startswith(".") if arg_str else False),
                        is_dynamic=True,
                        start_line=s_line,
                        start_col=s_col,
                        end_line=e_line,
                        end_col=e_col,
                        start_byte=s_byte,
                        end_byte=e_byte,
                    )
                )
            elif callee == "require":
                arg_str = _first_string_arg(c_node, raw_bytes)
                if arg_str is not None:
                    imports.append(
                        ImportFact(
                            raw_statement=node_text(c_node, raw_bytes).strip(),
                            module_specifier=arg_str,
                            is_relative=arg_str.startswith("."),
                            is_dynamic=False,
                            start_line=s_line,
                            start_col=s_col,
                            end_line=e_line,
                            end_col=e_col,
                            start_byte=s_byte,
                            end_byte=e_byte,
                        )
                    )
                else:
                    imports.append(
                        ImportFact(
                            raw_statement=node_text(c_node, raw_bytes).strip(),
                            module_specifier="require(<dynamic>)",
                            is_dynamic=True,
                            start_line=s_line,
                            start_col=s_col,
                            end_line=e_line,
                            end_col=e_col,
                            start_byte=s_byte,
                            end_byte=e_byte,
                        )
                    )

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
            extractor_version=__version__,
            parse_status=parse_status,
            module_name=mod_name,
            module_qualified_name=mod_qname,
            symbols=symbols,
            imports=imports,
            calls=calls,
            inheritances=inheritances,
            diagnostics=diagnostics,
        )


class JavaScriptAdapter(_BaseJsTsAdapter):
    """Tier 1 adapter for JavaScript and JSX."""

    _language = "javascript"
    _extractor_name = "repolens-javascript"
    _is_typescript = False

    def capabilities(self) -> CapabilityManifest:
        return CapabilityManifest(
            language="javascript",
            tier=Tier.TIER_1,
            extractor_name=self._extractor_name,
            extractor_version=__version__,
            file_extensions=(".js", ".mjs", ".cjs", ".jsx"),
            resolution_depth="partial",
            supports_symbols=True,
            supports_containment=True,
            supports_imports=True,
            supports_calls=True,
            supports_inheritance=True,
            supports_implements=False,
            supports_docstrings=True,
            supports_visibility=False,
            supports_complexity_ast=True,
            supports_member_calls=True,
            supports_receiver_inference=True,
            supports_cha=False,
            supports_overloads_by_arity=False,
        )


class TypeScriptAdapter(_BaseJsTsAdapter):
    """Tier 1 adapter for TypeScript and TSX."""

    _language = "typescript"
    _extractor_name = "repolens-typescript"
    _is_typescript = True

    def capabilities(self) -> CapabilityManifest:
        return CapabilityManifest(
            language="typescript",
            tier=Tier.TIER_1,
            extractor_name=self._extractor_name,
            extractor_version=__version__,
            file_extensions=(".ts", ".mts", ".cts", ".tsx"),
            resolution_depth="full",
            supports_symbols=True,
            supports_containment=True,
            supports_imports=True,
            supports_calls=True,
            supports_inheritance=True,
            supports_implements=True,
            supports_docstrings=True,
            supports_visibility=True,
            supports_complexity_ast=True,
            supports_member_calls=True,
            supports_receiver_inference=True,
            supports_cha=True,
            supports_overloads_by_arity=False,
        )


def _strip_quotes(raw: str) -> str:
    txt = raw.strip()
    if len(txt) >= 2 and txt[0] in ("'", '"', "`") and txt[-1] == txt[0]:
        return txt[1:-1]
    return txt


def _first_string_arg(call_node: Any, raw_bytes: bytes) -> str | None:
    args = call_node.child_by_field_name("arguments")
    if args is None or not args.named_children:
        return None
    first = args.named_children[0]
    if first.type == "string":
        return _strip_quotes(node_text(first, raw_bytes))
    return None


def _extract_esm_import(node: Any, raw_bytes: bytes) -> ImportFact | None:
    source_node = node.child_by_field_name("source")
    if source_node is None:
        return None
    spec = _strip_quotes(node_text(source_node, raw_bytes))
    s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)
    return ImportFact(
        raw_statement=node_text(node, raw_bytes).strip(),
        module_specifier=spec,
        is_relative=spec.startswith("."),
        start_line=s_line,
        start_col=s_col,
        end_line=e_line,
        end_col=e_col,
        start_byte=s_byte,
        end_byte=e_byte,
    )


def _extract_js_ts_inheritance(
    class_node: Any,
    child_qname: str,
    raw_bytes: bytes,
    *,
    is_ts: bool,
) -> list[InheritanceFact]:
    s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(class_node)
    facts: list[InheritanceFact] = []
    for child in class_node.named_children:
        if child.type == "class_heritage":
            if not is_ts:
                for sub in child.named_children:
                    txt = node_text(sub, raw_bytes).strip()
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
            else:
                for clause in child.named_children:
                    if clause.type == "extends_clause":
                        val = clause.child_by_field_name("value")
                        targets = [val] if val is not None else clause.named_children
                        for t in targets:
                            txt = _clean_type_name(node_text(t, raw_bytes))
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
                    elif clause.type == "implements_clause":
                        for t in clause.named_children:
                            txt = _clean_type_name(node_text(t, raw_bytes))
                            if txt:
                                facts.append(
                                    InheritanceFact(
                                        child_qualified_name=child_qname,
                                        parent_name=txt,
                                        edge_kind=EdgeKind.IMPLEMENTS,
                                        start_line=s_line,
                                        start_col=s_col,
                                        end_line=e_line,
                                        end_col=e_col,
                                        start_byte=s_byte,
                                        end_byte=e_byte,
                                    )
                                )
        elif child.type == "extends_type_clause":
            for t in child.named_children:
                txt = _clean_type_name(node_text(t, raw_bytes))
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


def _clean_type_name(text: str) -> str:
    txt = text.strip()
    if "<" in txt:
        txt = txt.split("<", 1)[0].strip()
    return txt


def _extract_js_ts_signature(node: Any, raw_bytes: bytes) -> str:
    raw = node_text(node, raw_bytes)
    head = raw.split("{", 1)[0].strip()
    return " ".join(head.split())


def _extract_ts_visibility(node: Any, raw_bytes: bytes) -> Visibility:
    for child in node.children:
        if child.type == "accessibility_modifier":
            mod = node_text(child, raw_bytes).strip().lower()
            if mod == "public":
                return Visibility.PUBLIC
            if mod == "private":
                return Visibility.PRIVATE
            if mod == "protected":
                return Visibility.PROTECTED
    return Visibility.UNKNOWN


def _extract_leading_jsdoc(node: Any, raw_bytes: bytes) -> str | None:
    prev = node.prev_named_sibling
    if prev is not None and prev.type == "comment":
        txt = node_text(prev, raw_bytes).strip()
        if txt.startswith("/**"):
            return txt
    return None
