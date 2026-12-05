"""Go Tier 1 adapter."""

from __future__ import annotations

import posixpath
from typing import Any

from repolens import __version__
from repolens.adapters.base import (
    CallFact,
    CapabilityManifest,
    ExtractedFacts,
    ImportFact,
    LanguageAdapter,
    SourceFile,
    SymbolFact,
)
from repolens.adapters.ts_utils import make_parser, node_span, node_text, run_query
from repolens.graph.enums import NodeKind, ParseStatus, Tier, Visibility
from repolens.graph.ids import make_diagnostic_id
from repolens.graph.ir import DiagnosticRecord


class GoAdapter(LanguageAdapter):
    """Pure, stateless extractor for Go (.go)."""

    EXTRACTOR_NAME = "repolens-go"
    EXTRACTOR_VERSION = __version__

    def capabilities(self) -> CapabilityManifest:
        return CapabilityManifest(
            language="go",
            tier=Tier.TIER_1,
            extractor_name=self.EXTRACTOR_NAME,
            extractor_version=self.EXTRACTOR_VERSION,
            file_extensions=(".go",),
            resolution_depth="full",
            supports_symbols=True,
            supports_containment=True,
            supports_imports=True,
            supports_calls=True,
            supports_inheritance=False,
            supports_implements=True,
            supports_docstrings=True,
            supports_visibility=True,
            supports_complexity_ast=True,
            supports_member_calls=True,
            supports_receiver_inference=True,
            supports_cha=True,
            supports_overloads_by_arity=False,
        )

    def extract(self, source_file: SourceFile) -> ExtractedFacts:
        parser = make_parser("go")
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

        matches = run_query("go", "go.scm", root)
        package_name: str | None = None
        def_nodes: list[tuple[NodeKind, str, Any]] = []
        import_nodes: list[Any] = []
        call_nodes: list[Any] = []
        seen_spans: set[tuple[str, int, int]] = set()

        for _, captures in matches:
            for cap_name, nodes in captures.items():
                for node in nodes:
                    key = (cap_name, int(node.start_byte), int(node.end_byte))
                    if key in seen_spans:
                        continue
                    seen_spans.add(key)

                    if cap_name == "package.clause":
                        for sub in node.named_children:
                            if sub.type == "package_identifier":
                                package_name = node_text(sub, raw_bytes).strip()
                    elif cap_name == "import.spec":
                        import_nodes.append(node)
                    elif cap_name == "type.spec":
                        t_node = node.child_by_field_name("type")
                        t_kind = "type"
                        if t_node is not None:
                            if t_node.type == "struct_type":
                                t_kind = "struct"
                            elif t_node.type == "interface_type":
                                t_kind = "interface"
                        def_nodes.append((NodeKind.CLASS, t_kind, node))
                    elif cap_name == "iface_method.def":
                        def_nodes.append((NodeKind.FUNCTION, "method", node))
                    elif cap_name == "func.def":
                        def_nodes.append((NodeKind.FUNCTION, "function", node))
                    elif cap_name == "method.def":
                        def_nodes.append((NodeKind.FUNCTION, "method", node))
                    elif cap_name == "call.expr":
                        call_nodes.append(node)

        dir_part = posixpath.dirname(source_file.repo_rel_path)
        fallback_qname = package_name or posixpath.splitext(source_file.repo_rel_path)[0]
        mod_qname = dir_part if dir_part else fallback_qname
        mod_name = package_name or posixpath.basename(mod_qname)

        def_nodes.sort(key=lambda item: (int(item[2].start_byte), -int(item[2].end_byte)))
        scope_entries: list[tuple[int, int, NodeKind, str]] = []
        symbols: list[SymbolFact] = []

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

            if node.type == "method_declaration":
                recv_type = _extract_go_receiver_type(node, raw_bytes)
                if recv_type:
                    qname = f"{mod_qname}.({recv_type}).{sym_name}"
                    candidate_struct = f"{mod_qname}.{recv_type}"
                    parent_qname = candidate_struct
                else:
                    qname = f"{mod_qname}.{sym_name}"
            elif parent_qname is not None:
                qname = f"{parent_qname}.{sym_name}"
            else:
                qname = f"{mod_qname}.{sym_name}"

            scope_entries.append((s_byte, e_byte, kind, qname))
            vis = Visibility.PUBLIC if sym_name[:1].isupper() else Visibility.PACKAGE
            sig = _extract_go_signature(node, raw_bytes)
            doc = _extract_go_doc(node, raw_bytes)
            is_test = (
                source_file.is_test
                or sym_name.startswith("Test")
                or sym_name.startswith("Benchmark")
            )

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
            path_node = imp_node.child_by_field_name("path")
            if path_node is None:
                continue
            spec = node_text(path_node, raw_bytes).strip().strip('"').strip("`")
            alias_node = imp_node.child_by_field_name("name")
            alias = node_text(alias_node, raw_bytes).strip() if alias_node else None
            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(imp_node)
            imports.append(
                ImportFact(
                    raw_statement=node_text(imp_node, raw_bytes).strip(),
                    module_specifier=spec,
                    alias=alias,
                    is_relative=spec.startswith("."),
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
            language="go",
            tier=Tier.TIER_1,
            extractor_name=self.EXTRACTOR_NAME,
            extractor_version=self.EXTRACTOR_VERSION,
            parse_status=parse_status,
            module_name=mod_name,
            module_qualified_name=mod_qname,
            symbols=symbols,
            imports=imports,
            calls=calls,
            inheritances=[],
            diagnostics=diagnostics,
        )


def _extract_go_receiver_type(method_node: Any, raw_bytes: bytes) -> str | None:
    recv = method_node.child_by_field_name("receiver")
    if recv is None:
        return None
    for child in recv.named_children:
        if child.type == "parameter_declaration":
            t_node = child.child_by_field_name("type")
            if t_node is not None:
                txt = node_text(t_node, raw_bytes).strip()
                txt = txt.lstrip("*")
                if "[" in txt:
                    txt = txt.split("[", 1)[0].strip()
                return txt
    return None


def _extract_go_signature(node: Any, raw_bytes: bytes) -> str:
    raw = node_text(node, raw_bytes)
    head = raw.split("{", 1)[0].strip()
    return " ".join(head.split())


def _extract_go_doc(node: Any, raw_bytes: bytes) -> str | None:
    is_type_decl = node.parent is not None and node.parent.type == "type_declaration"
    target = node.parent if is_type_decl else node
    prev = target.prev_named_sibling
    comments: list[str] = []
    while prev is not None and prev.type == "comment":
        comments.append(node_text(prev, raw_bytes).strip())
        prev = prev.prev_named_sibling
    if not comments:
        return None
    comments.reverse()
    return "\n".join(comments)
