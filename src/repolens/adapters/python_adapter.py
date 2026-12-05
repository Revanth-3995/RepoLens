"""Python Tier 1 adapter: tree-sitter structural extraction + stdlib ast enrichment."""

from __future__ import annotations

import ast
import posixpath
from dataclasses import dataclass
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


@dataclass(frozen=True, slots=True)
class _AstEnrichment:
    decorators: tuple[str, ...]
    docstring: str | None
    bases: tuple[str, ...]


class PythonAdapter(LanguageAdapter):
    """Pure, stateless extractor for Python (.py, .pyi)."""

    EXTRACTOR_NAME = "repolens-python"
    EXTRACTOR_VERSION = __version__

    def capabilities(self) -> CapabilityManifest:
        return CapabilityManifest(
            language="python",
            tier=Tier.TIER_1,
            extractor_name=self.EXTRACTOR_NAME,
            extractor_version=self.EXTRACTOR_VERSION,
            file_extensions=(".py", ".pyi"),
            resolution_depth="full",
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
            supports_overloads_by_arity=False,
        )

    def extract(self, source_file: SourceFile) -> ExtractedFacts:
        mod_qname, mod_name = _python_module_names(source_file.repo_rel_path)
        parser = make_parser("python")
        tree = parser.parse(source_file.raw_bytes)
        root = tree.root_node

        has_ts_error = bool(root.has_error)
        diagnostics: list[DiagnosticRecord] = []

        ast_map, ast_failed = _build_ast_enrichment(source_file.content)
        if has_ts_error or ast_failed:
            parse_status = ParseStatus.PARTIAL
            msg = (
                "Partial parse due to syntax error (tree-sitter fallback)"
                if ast_failed
                else "Tree-sitter reported syntax errors; partial facts extracted"
            )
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

        matches = run_query("python", "python.scm", root)
        raw_bytes = source_file.raw_bytes

        # Collect raw tree-sitter definition nodes first so we can compute hierarchical qnames.
        def_nodes: list[tuple[NodeKind, Any]] = []
        import_nodes: list[tuple[str, Any]] = []
        call_nodes: list[Any] = []

        seen_spans: set[tuple[str, int, int]] = set()
        for _, captures in matches:
            for cap_name, nodes in captures.items():
                for node in nodes:
                    key = (cap_name, int(node.start_byte), int(node.end_byte))
                    if key in seen_spans:
                        continue
                    seen_spans.add(key)
                    if cap_name == "class.def":
                        def_nodes.append((NodeKind.CLASS, node))
                    elif cap_name == "func.def":
                        def_nodes.append((NodeKind.FUNCTION, node))
                    elif cap_name in ("import.stmt", "import_from.stmt"):
                        import_nodes.append((cap_name, node))
                    elif cap_name == "call.expr":
                        call_nodes.append(node)

        def_nodes.sort(key=lambda item: (int(item[1].start_byte), -int(item[1].end_byte)))

        # Build enclosing scope stack using byte spans
        scope_entries: list[tuple[int, int, NodeKind, str]] = []
        symbols: list[SymbolFact] = []
        inheritances: list[InheritanceFact] = []

        for kind, node in def_nodes:
            name_node = node.child_by_field_name("name")
            if name_node is None:
                continue
            sym_name = node_text(name_node, raw_bytes).strip()
            if not sym_name:
                continue

            s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)

            # Find innermost enclosing definition
            parent_qname: str | None = None
            parent_kind: NodeKind | None = None
            for p_start, p_end, p_kind, p_qname in reversed(scope_entries):
                if p_start <= s_byte and e_byte <= p_end:
                    parent_qname = p_qname
                    parent_kind = p_kind
                    break

            qname = f"{parent_qname}.{sym_name}" if parent_qname else f"{mod_qname}.{sym_name}"
            scope_entries.append((s_byte, e_byte, kind, qname))

            enrich = ast_map.get((s_line, s_col))
            decorators = enrich.decorators if enrich else ()
            docstring = enrich.docstring if enrich else _ts_python_docstring(node, raw_bytes)

            if kind == NodeKind.CLASS:
                raw_kind = "class"
                signature = _ts_class_signature(node, raw_bytes)
                bases = enrich.bases if enrich else _ts_python_bases(node, raw_bytes)
                for base in bases:
                    inheritances.append(
                        InheritanceFact(
                            child_qualified_name=qname,
                            parent_name=base,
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
                raw_kind = "method" if parent_kind == NodeKind.CLASS else "function"
                signature = _ts_func_signature(node, raw_bytes)

            vis = _python_visibility(sym_name)
            is_test = source_file.is_test or sym_name.startswith("test_")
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
                    signature=signature,
                    docstring=docstring,
                    visibility=vis,
                    is_test=is_test,
                    decorators=decorators,
                )
            )

        # Extract static imports
        imports: list[ImportFact] = []
        import_nodes.sort(key=lambda item: int(item[1].start_byte))
        for cap_name, node in import_nodes:
            if cap_name == "import.stmt":
                imports.extend(_extract_import_statement(node, raw_bytes))
            else:
                imp = _extract_import_from_statement(node, raw_bytes)
                if imp is not None:
                    imports.append(imp)

        # Extract call sites (and dynamic imports like importlib.import_module / __import__)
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

            if callee in ("__import__", "importlib.import_module", "import_module"):
                imports.append(
                    ImportFact(
                        raw_statement=node_text(c_node, raw_bytes),
                        module_specifier=callee,
                        is_dynamic=True,
                        start_line=s_line,
                        start_col=s_col,
                        end_line=e_line,
                        end_col=e_col,
                        start_byte=s_byte,
                        end_byte=e_byte,
                    )
                )

        return ExtractedFacts(
            language="python",
            tier=Tier.TIER_1,
            extractor_name=self.EXTRACTOR_NAME,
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


def _python_module_names(repo_rel_path: str) -> tuple[str, str]:
    no_ext = posixpath.splitext(repo_rel_path)[0]
    if no_ext.startswith("src/") and len(no_ext) > 4:
        no_ext = no_ext[4:]
    parts = [p for p in no_ext.split("/") if p]
    if parts and parts[-1] == "__init__" and len(parts) > 1:
        parts = parts[:-1]
    qname = ".".join(parts) if parts else repo_rel_path
    short = parts[-1] if parts else repo_rel_path
    return (qname, short)


def _python_visibility(name: str) -> Visibility:
    if name.startswith("__") and not name.endswith("__"):
        return Visibility.PRIVATE
    if name.startswith("_") and not (name.startswith("__") and name.endswith("__")):
        return Visibility.INTERNAL
    return Visibility.PUBLIC


def _iter_def_nodes(root: ast.AST) -> list[ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef]:
    """Traverse only statement containers to collect class/function defs without scanning exprs."""
    found: list[ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef] = []
    stack: list[ast.AST] = [root]
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.append(node)
        for field_name in ("body", "orelse", "finalbody", "handlers", "cases"):
            children = getattr(node, field_name, None)
            if isinstance(children, list):
                stack.extend(children)
    return found


def _build_ast_enrichment(content: str) -> tuple[dict[tuple[int, int], _AstEnrichment], bool]:
    if not content.strip():
        return ({}, False)
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return ({}, True)

    mapping: dict[tuple[int, int], _AstEnrichment] = {}
    for node in _iter_def_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decs = tuple(ast.unparse(d) for d in node.decorator_list)
            doc = ast.get_docstring(node, clean=False)
            mapping[(node.lineno, node.col_offset)] = _AstEnrichment(
                decorators=decs,
                docstring=doc,
                bases=(),
            )
        else:
            decs = tuple(ast.unparse(d) for d in node.decorator_list)
            doc = ast.get_docstring(node, clean=False)
            bases = tuple(ast.unparse(b) for b in node.bases)
            mapping[(node.lineno, node.col_offset)] = _AstEnrichment(
                decorators=decs,
                docstring=doc,
                bases=bases,
            )
    return (mapping, False)


def _ts_class_signature(node: Any, raw_bytes: bytes) -> str:
    header = raw_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")
    return header.split(":", 1)[0].strip()


def _ts_func_signature(node: Any, raw_bytes: bytes) -> str:
    body = node.child_by_field_name("body")
    end_b = int(body.start_byte) if body is not None else int(node.end_byte)
    sig = raw_bytes[node.start_byte : end_b].decode("utf-8", errors="replace").strip()
    if sig.endswith(":"):
        sig = sig[:-1].strip()
    return " ".join(sig.split())


def _ts_python_bases(node: Any, raw_bytes: bytes) -> tuple[str, ...]:
    supers = node.child_by_field_name("superclasses")
    if supers is None:
        return ()
    bases: list[str] = []
    for child in supers.named_children:
        if child.type != "keyword_argument":
            txt = node_text(child, raw_bytes).strip()
            if txt:
                bases.append(txt)
    return tuple(bases)


def _ts_python_docstring(node: Any, raw_bytes: bytes) -> str | None:
    body = node.child_by_field_name("body")
    if body is None or not body.named_children:
        return None
    first = body.named_children[0]
    if first.type == "expression_statement" and first.named_children:
        expr = first.named_children[0]
        if expr.type == "string":
            raw = node_text(expr, raw_bytes).strip()
            for q in ('"""', "'''", '"', "'"):
                if raw.startswith(q) and raw.endswith(q) and len(raw) >= 2 * len(q):
                    return raw[len(q) : -len(q)]
            return raw
    return None


def _extract_import_statement(node: Any, raw_bytes: bytes) -> list[ImportFact]:
    raw_stmt = node_text(node, raw_bytes).strip()
    s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)
    facts: list[ImportFact] = []
    for child in node.named_children:
        if child.type == "dotted_name":
            mod = node_text(child, raw_bytes).strip()
            facts.append(
                ImportFact(
                    raw_statement=raw_stmt,
                    module_specifier=mod,
                    start_line=s_line,
                    start_col=s_col,
                    end_line=e_line,
                    end_col=e_col,
                    start_byte=s_byte,
                    end_byte=e_byte,
                )
            )
        elif child.type == "aliased_import":
            name_node = child.child_by_field_name("name")
            alias_node = child.child_by_field_name("alias")
            if name_node is not None:
                facts.append(
                    ImportFact(
                        raw_statement=raw_stmt,
                        module_specifier=node_text(name_node, raw_bytes).strip(),
                        alias=node_text(alias_node, raw_bytes).strip() if alias_node else None,
                        start_line=s_line,
                        start_col=s_col,
                        end_line=e_line,
                        end_col=e_col,
                        start_byte=s_byte,
                        end_byte=e_byte,
                    )
                )
    return facts


def _extract_import_from_statement(node: Any, raw_bytes: bytes) -> ImportFact | None:
    raw_stmt = node_text(node, raw_bytes).strip()
    s_line, s_col, e_line, e_col, s_byte, e_byte = node_span(node)
    mod_node = node.child_by_field_name("module_name")
    if mod_node is None:
        return None

    is_rel = False
    rel_level = 0
    mod_spec = ""
    if mod_node.type == "relative_import":
        is_rel = True
        for sub in mod_node.named_children:
            if sub.type == "import_prefix":
                rel_level = node_text(sub, raw_bytes).count(".")
            elif sub.type == "dotted_name":
                mod_spec = node_text(sub, raw_bytes).strip()
    else:
        mod_spec = node_text(mod_node, raw_bytes).strip()

    imported: list[str] = []
    for child in node.children_by_field_name("name"):
        if child.type == "aliased_import":
            n = child.child_by_field_name("name")
            if n is not None:
                imported.append(node_text(n, raw_bytes).strip())
        else:
            imported.append(node_text(child, raw_bytes).strip())

    return ImportFact(
        raw_statement=raw_stmt,
        module_specifier=mod_spec,
        imported_names=tuple(imported),
        is_relative=is_rel,
        relative_level=rel_level,
        start_line=s_line,
        start_col=s_col,
        end_line=e_line,
        end_col=e_col,
        start_byte=s_byte,
        end_byte=e_byte,
    )
