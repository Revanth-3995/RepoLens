"""Java Tier 1 adapter."""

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


class JavaAdapter(LanguageAdapter):
    """Pure, stateless extractor for Java (.java)."""

    EXTRACTOR_NAME = "repolens-java"
    EXTRACTOR_VERSION = __version__

    def capabilities(self) -> CapabilityManifest:
        return CapabilityManifest(
            language="java",
            tier=Tier.TIER_1,
            extractor_name=self.EXTRACTOR_NAME,
            extractor_version=self.EXTRACTOR_VERSION,
            file_extensions=(".java",),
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
            supports_overloads_by_arity=True,
        )

    def extract(self, source_file: SourceFile) -> ExtractedFacts:
        parser = make_parser("java")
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

        matches = run_query("java", "java.scm", root)
        package_name: str | None = None
        def_nodes: list[tuple[NodeKind, str, Any]] = []
        import_nodes: list[Any] = []
        call_nodes: list[tuple[str, Any]] = []
        seen_spans: set[tuple[str, int, int]] = set()

        for _, captures in matches:
            for cap_name, nodes in captures.items():
                for node in nodes:
                    key = (cap_name, int(node.start_byte), int(node.end_byte))
                    if key in seen_spans:
                        continue
                    seen_spans.add(key)
                    if cap_name == "package.decl":
                        pkg_txt = node_text(node, raw_bytes).strip()
                        if pkg_txt.startswith("package "):
                            package_name = pkg_txt[len("package ") :].rstrip(";").strip()
                    elif cap_name == "import.decl":
                        import_nodes.append(node)
                    elif cap_name in ("class.def", "interface.def", "enum.def", "record.def"):
                        def_nodes.append((NodeKind.CLASS, cap_name.split(".")[0], node))
                    elif cap_name == "method.def":
                        def_nodes.append((NodeKind.FUNCTION, "method", node))
                    elif cap_name == "ctor.def":
                        def_nodes.append((NodeKind.FUNCTION, "constructor", node))
                    elif cap_name in ("call.expr", "new.expr"):
                        call_nodes.append((cap_name, node))

        stem = posixpath.splitext(posixpath.basename(source_file.repo_rel_path))[0]
        mod_qname = f"{package_name}.{stem}" if package_name else stem

        def_nodes.sort(key=lambda item: (int(item[2].start_byte), -int(item[2].end_byte)))
        scope_entries: list[tuple[int, int, NodeKind, str]] = []
        symbols: list[SymbolFact] = []
        inheritances: list[InheritanceFact] = []

        for kind, raw_kind, node in def_nodes:
            name_node = node.child_by_field_name("name")
            if name_node is None:
                continue
            sym_name = node_text(name_node, raw_bytes).strip()
            if not sym_name:
                continue

            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)
            parent_qname: str | None = None
            for p_start, p_end, _p_kind, p_qname in reversed(scope_entries):
                if p_start <= s_byte and e_byte <= p_end:
                    parent_qname = p_qname
                    break

            if kind == NodeKind.CLASS:
                if parent_qname is not None:
                    qname = f"{parent_qname}.{sym_name}"
                elif package_name:
                    qname = f"{package_name}.{sym_name}"
                else:
                    qname = sym_name
                inheritances.extend(_extract_java_inheritance(node, qname, raw_bytes))
            else:
                param_sig = _extract_java_param_types(node, raw_bytes)
                base_prefix = parent_qname if parent_qname else mod_qname
                qname = f"{base_prefix}.{sym_name}({param_sig})"

            scope_entries.append((s_byte, e_byte, kind, qname))
            vis = _extract_java_visibility(node, raw_bytes)
            sig = _extract_java_signature(node, raw_bytes)
            doc = _extract_javadoc(node, raw_bytes)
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
            raw_stmt = node_text(imp_node, raw_bytes).strip()
            spec = raw_stmt
            if spec.startswith("import "):
                spec = spec[len("import ") :].strip()
            if spec.startswith("static "):
                spec = spec[len("static ") :].strip()
            spec = spec.rstrip(";").strip()
            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(imp_node)
            imports.append(
                ImportFact(
                    raw_statement=raw_stmt,
                    module_specifier=spec,
                    start_line=s_line,
                    start_col=s_col,
                    end_line=e_line,
                    end_col=e_col,
                    start_byte=s_byte,
                    end_byte=e_byte,
                )
            )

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
                t_node = c_node.child_by_field_name("type")
                callee = node_text(t_node, raw_bytes).strip() if t_node else ""
            else:
                obj_node = c_node.child_by_field_name("object")
                name_node = c_node.child_by_field_name("name")
                if name_node is None:
                    continue
                m_name = node_text(name_node, raw_bytes).strip()
                if obj_node is not None:
                    callee = f"{node_text(obj_node, raw_bytes).strip()}.{m_name}"
                else:
                    callee = m_name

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

        return ExtractedFacts(
            language="java",
            tier=Tier.TIER_1,
            extractor_name=self.EXTRACTOR_NAME,
            extractor_version=self.EXTRACTOR_VERSION,
            parse_status=parse_status,
            module_name=stem,
            module_qualified_name=mod_qname,
            symbols=symbols,
            imports=imports,
            calls=calls,
            inheritances=inheritances,
            diagnostics=diagnostics,
        )


def _extract_java_param_types(node: Any, raw_bytes: bytes) -> str:
    params = node.child_by_field_name("parameters")
    if params is None:
        return ""
    types: list[str] = []
    for child in params.named_children:
        if child.type in ("formal_parameter", "spread_parameter"):
            t_node = child.child_by_field_name("type")
            if t_node is not None:
                t_txt = "".join(node_text(t_node, raw_bytes).split())
                if child.type == "spread_parameter":
                    t_txt += "..."
                types.append(t_txt)
            else:
                # Fallback for spread_parameter without 'type' field
                raw_p = node_text(child, raw_bytes).strip()
                parts = raw_p.rsplit(" ", 1)
                types.append("".join(parts[0].split()) if len(parts) > 1 else raw_p)
    return ",".join(types)


def _extract_java_inheritance(
    node: Any,
    child_qname: str,
    raw_bytes: bytes,
) -> list[InheritanceFact]:
    s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)
    facts: list[InheritanceFact] = []
    for child in node.named_children:
        if child.type == "superclass":
            for t in child.named_children:
                txt = _clean_java_type(node_text(t, raw_bytes))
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
        elif child.type == "super_interfaces":
            for tl in child.named_children:
                targets = tl.named_children if tl.type == "type_list" else [tl]
                for t in targets:
                    txt = _clean_java_type(node_text(t, raw_bytes))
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
        elif child.type == "extends_interfaces":
            for tl in child.named_children:
                targets = tl.named_children if tl.type == "type_list" else [tl]
                for t in targets:
                    txt = _clean_java_type(node_text(t, raw_bytes))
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


def _clean_java_type(text: str) -> str:
    txt = text.strip()
    if "<" in txt:
        txt = txt.split("<", 1)[0].strip()
    return txt


def _extract_java_visibility(node: Any, raw_bytes: bytes) -> Visibility:
    for child in node.named_children:
        if child.type == "modifiers":
            txt = node_text(child, raw_bytes)
            if "public" in txt:
                return Visibility.PUBLIC
            if "private" in txt:
                return Visibility.PRIVATE
            if "protected" in txt:
                return Visibility.PROTECTED
            return Visibility.PACKAGE
    return Visibility.PACKAGE


def _extract_java_signature(node: Any, raw_bytes: bytes) -> str:
    raw = node_text(node, raw_bytes)
    head = raw.split("{", 1)[0].rstrip(";").strip()
    return " ".join(head.split())


def _extract_javadoc(node: Any, raw_bytes: bytes) -> str | None:
    prev = node.prev_named_sibling
    if prev is not None and prev.type == "block_comment":
        txt = node_text(prev, raw_bytes).strip()
        if txt.startswith("/**"):
            return txt
    return None
