"""Deterministic GraphIR builder merging DiscoveryResult + per-file ExtractedFacts."""

from __future__ import annotations

import posixpath
from collections.abc import Sequence

from repolens import __version__
from repolens.adapters.base import EdgeProvider, ExtractedFacts
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind, ParseStatus, Tier, Visibility
from repolens.graph.ids import (
    compute_graph_hash,
    make_diagnostic_id,
    make_edge_id,
    make_external_node_id,
    make_node_id,
)
from repolens.graph.imports import RepoImportIndex, parse_go_module_name
from repolens.graph.ir import (
    DiagnosticRecord,
    EdgeRecord,
    FileRecord,
    GraphIR,
    NodeRecord,
    SourceLocation,
)
from repolens.ingest.discovery import DiscoveryResult
from repolens.ingest.snapshot import build_snapshot_record


def build_graph(
    discovery: DiscoveryResult,
    facts_by_file_id: dict[str, ExtractedFacts],
    edge_providers: Sequence[EdgeProvider] = (),
) -> GraphIR:
    """Assemble a deterministic GraphIR from ingested files and adapter facts."""
    nodes: list[NodeRecord] = []
    edges: list[EdgeRecord] = []
    diagnostics: list[DiagnosticRecord] = list(discovery.diagnostics)

    # Update FileRecords if adapter marked syntax errors (ParseStatus.PARTIAL)
    updated_files: list[FileRecord] = []
    for f in discovery.files:
        facts = facts_by_file_id.get(f.id)
        if facts is not None and facts.parse_status != f.parse_status:
            updated_files.append(
                FileRecord(
                    id=f.id,
                    repo_rel_path=f.repo_rel_path,
                    language=f.language,
                    tier=facts.tier,
                    size_bytes=f.size_bytes,
                    content_hash=f.content_hash,
                    encoding=f.encoding,
                    loc_total=f.loc_total,
                    loc_code=f.loc_code,
                    loc_comment=f.loc_comment,
                    loc_blank=f.loc_blank,
                    parse_status=facts.parse_status,
                    is_test=f.is_test,
                )
            )
        else:
            updated_files.append(f)
        if facts is not None:
            diagnostics.extend(facts.diagnostics)

    # Detect go.mod module name if present
    go_mod_path: str | None = None
    for src in discovery.sources:
        if src.file_record.repo_rel_path == "go.mod":
            go_mod_path = parse_go_module_name(src.content)
            break

    import_index = RepoImportIndex(updated_files, go_module_path=go_mod_path)

    edge_ordinals: dict[tuple[str, str, str, int, int, str], int] = {}

    def next_edge_ordinal(
        src: str,
        kind: EdgeKind,
        call_site: SourceLocation | None,
        target_name: str | None,
    ) -> int:
        key = (
            src,
            kind.value,
            call_site.file_id if call_site else "",
            call_site.start_line if call_site else -1,
            call_site.start_col if call_site else -1,
            target_name or "",
        )
        ord_val = edge_ordinals.get(key, 0)
        edge_ordinals[key] = ord_val + 1
        return ord_val

    def add_edge(
        *,
        src: str,
        dst: str | None,
        kind: EdgeKind,
        status: EdgeStatus,
        provenance: str,
        call_site: SourceLocation | None,
        target_name: str | None = None,
        candidates: tuple[str, ...] = (),
    ) -> None:
        ordinal = next_edge_ordinal(src, kind, call_site, target_name)
        eid = make_edge_id(
            src,
            kind,
            call_site.file_id if call_site else None,
            call_site.start_line if call_site else None,
            call_site.start_col if call_site else None,
            target_name,
            ordinal,
        )
        edges.append(
            EdgeRecord(
                id=eid,
                src=src,
                dst=dst,
                kind=kind,
                status=status,
                provenance=provenance,
                call_site=call_site,
                target_name=target_name,
                candidates=candidates,
                ordinal=ordinal,
            )
        )

    # 1. Repository root node
    repo_node = NodeRecord(
        id=make_node_id(".", NodeKind.REPOSITORY, discovery.root_name),
        kind=NodeKind.REPOSITORY,
        raw_kind=discovery.input_kind,
        name=discovery.root_name,
        qualified_name=discovery.root_name,
        language="multi",
        file_id=None,
        start_line=None,
        start_col=None,
        end_line=None,
        end_col=None,
        start_byte=None,
        end_byte=None,
        signature=None,
        docstring=None,
        visibility=Visibility.PUBLIC,
        is_test=False,
        content_hash=None,
        tier=Tier.TIER_0,
        extractor_name="repolens-ingest",
        extractor_version=__version__,
    )
    nodes.append(repo_node)

    # 2. Directory hierarchy nodes
    dir_nodes: dict[str, NodeRecord] = {}
    all_dir_paths: set[str] = set()
    for f in updated_files:
        parent = posixpath.dirname(f.repo_rel_path)
        while parent:
            all_dir_paths.add(parent)
            parent = posixpath.dirname(parent)

    for d_path in sorted(all_dir_paths):
        d_name = posixpath.basename(d_path)
        d_node = NodeRecord(
            id=make_node_id(d_path, NodeKind.DIRECTORY, d_path),
            kind=NodeKind.DIRECTORY,
            raw_kind="directory",
            name=d_name,
            qualified_name=d_path,
            language="multi",
            file_id=None,
            start_line=None,
            start_col=None,
            end_line=None,
            end_col=None,
            start_byte=None,
            end_byte=None,
            signature=None,
            docstring=None,
            visibility=Visibility.PUBLIC,
            is_test=False,
            content_hash=None,
            tier=Tier.TIER_0,
            extractor_name="repolens-ingest",
            extractor_version=__version__,
        )
        dir_nodes[d_path] = d_node
        nodes.append(d_node)
        parent_dir = posixpath.dirname(d_path)
        parent_node = dir_nodes[parent_dir] if parent_dir else repo_node
        add_edge(
            src=parent_node.id,
            dst=d_node.id,
            kind=EdgeKind.CONTAINS,
            status=EdgeStatus.RESOLVED,
            provenance=f"repolens-ingest@{__version__}",
            call_site=None,
            target_name=d_path,
        )

    # 3. File nodes, Module nodes, and Symbol nodes (in deterministic sorted file order)
    file_target_node_id: dict[str, str] = {}
    symbol_by_qname: dict[tuple[str, str], NodeRecord] = {}
    class_nodes_by_qname: dict[str, list[NodeRecord]] = {}
    class_nodes_by_name: dict[str, list[NodeRecord]] = {}

    # Track per-file facts for second pass (imports, calls, inheritance)
    parsed_file_contexts: list[
        tuple[FileRecord, NodeRecord, ExtractedFacts, dict[str, NodeRecord]]
    ] = []

    for f in sorted(updated_files, key=lambda x: x.repo_rel_path):
        if f.parse_status in (ParseStatus.SKIPPED, ParseStatus.ERROR):
            continue

        facts = facts_by_file_id.get(f.id)
        ext_name = facts.extractor_name if facts else "tier0-text"
        ext_ver = facts.extractor_version if facts else __version__
        provenance = f"{ext_name}@{ext_ver}"

        file_node = NodeRecord(
            id=make_node_id(f.repo_rel_path, NodeKind.FILE, f.repo_rel_path),
            kind=NodeKind.FILE,
            raw_kind="file",
            name=posixpath.basename(f.repo_rel_path),
            qualified_name=f.repo_rel_path,
            language=f.language,
            file_id=f.id,
            start_line=1 if f.loc_total > 0 else None,
            start_col=0 if f.loc_total > 0 else None,
            end_line=f.loc_total if f.loc_total > 0 else None,
            end_col=0 if f.loc_total > 0 else None,
            start_byte=0,
            end_byte=f.size_bytes,
            signature=None,
            docstring=None,
            visibility=Visibility.PUBLIC,
            is_test=f.is_test,
            content_hash=f.content_hash,
            tier=f.tier,
            extractor_name=ext_name,
            extractor_version=ext_ver,
        )
        nodes.append(file_node)
        file_target_node_id[f.repo_rel_path] = file_node.id

        parent_dir = posixpath.dirname(f.repo_rel_path)
        parent_container = dir_nodes[parent_dir] if parent_dir else repo_node
        add_edge(
            src=parent_container.id,
            dst=file_node.id,
            kind=EdgeKind.CONTAINS,
            status=EdgeStatus.RESOLVED,
            provenance=provenance,
            call_site=None,
            target_name=f.repo_rel_path,
        )

        if facts is None or f.tier == Tier.TIER_0:
            continue

        mod_name = facts.module_name or posixpath.splitext(posixpath.basename(f.repo_rel_path))[0]
        mod_qname = facts.module_qualified_name or posixpath.splitext(f.repo_rel_path)[0]
        mod_node = NodeRecord(
            id=make_node_id(f.repo_rel_path, NodeKind.MODULE, mod_qname),
            kind=NodeKind.MODULE,
            raw_kind="module",
            name=mod_name,
            qualified_name=mod_qname,
            language=f.language,
            file_id=f.id,
            start_line=1 if f.loc_total > 0 else 1,
            start_col=0,
            end_line=max(1, f.loc_total),
            end_col=0,
            start_byte=0,
            end_byte=f.size_bytes,
            signature=None,
            docstring=None,
            visibility=Visibility.PUBLIC,
            is_test=f.is_test,
            content_hash=f.content_hash,
            tier=facts.tier,
            extractor_name=ext_name,
            extractor_version=ext_ver,
        )
        nodes.append(mod_node)
        file_target_node_id[f.repo_rel_path] = mod_node.id
        add_edge(
            src=file_node.id,
            dst=mod_node.id,
            kind=EdgeKind.CONTAINS,
            status=EdgeStatus.RESOLVED,
            provenance=provenance,
            call_site=None,
            target_name=mod_qname,
        )

        # Sort symbols in source-position order before assigning ordinals
        sorted_symbols = sorted(
            facts.symbols,
            key=lambda s: (s.start_line, s.start_col, s.start_byte, s.kind.value, s.qualified_name),
        )
        sym_ordinals: dict[tuple[NodeKind, str], int] = {}
        file_symbol_map: dict[str, NodeRecord] = {}
        file_symbol_exact: dict[tuple[NodeKind, str, int], NodeRecord] = {}

        for sym in sorted_symbols:
            okey = (sym.kind, sym.qualified_name)
            ord_val = sym_ordinals.get(okey, 0)
            sym_ordinals[okey] = ord_val + 1

            s_node = NodeRecord(
                id=make_node_id(f.repo_rel_path, sym.kind, sym.qualified_name, ord_val),
                kind=sym.kind,
                raw_kind=sym.raw_kind,
                name=sym.name,
                qualified_name=sym.qualified_name,
                language=f.language,
                file_id=f.id,
                start_line=sym.start_line,
                start_col=sym.start_col,
                end_line=sym.end_line,
                end_col=sym.end_col,
                start_byte=sym.start_byte,
                end_byte=sym.end_byte,
                signature=sym.signature,
                docstring=sym.docstring,
                visibility=sym.visibility,
                is_test=sym.is_test or f.is_test,
                content_hash=None,
                tier=facts.tier,
                extractor_name=ext_name,
                extractor_version=ext_ver,
                ordinal=ord_val,
            )
            nodes.append(s_node)
            file_symbol_exact[(sym.kind, sym.qualified_name, sym.start_byte)] = s_node
            # First occurrence in source order wins as lookup anchor for child containment
            if sym.qualified_name not in file_symbol_map:
                file_symbol_map[sym.qualified_name] = s_node
                symbol_by_qname[(f.id, sym.qualified_name)] = s_node
            if sym.kind == NodeKind.CLASS:
                class_nodes_by_qname.setdefault(sym.qualified_name, []).append(s_node)
                class_nodes_by_name.setdefault(sym.name, []).append(s_node)

        # Build containment edges for symbols
        for sym in sorted_symbols:
            child_node = file_symbol_exact.get((sym.kind, sym.qualified_name, sym.start_byte))
            if child_node is None:
                continue
            if sym.parent_qualified_name and sym.parent_qualified_name in file_symbol_map:
                parent_sym_node = file_symbol_map[sym.parent_qualified_name]
            else:
                parent_sym_node = mod_node

            add_edge(
                src=parent_sym_node.id,
                dst=child_node.id,
                kind=EdgeKind.CONTAINS,
                status=EdgeStatus.RESOLVED,
                provenance=provenance,
                call_site=SourceLocation(
                    file_id=f.id,
                    start_line=sym.start_line,
                    start_col=sym.start_col,
                    end_line=sym.end_line,
                    end_col=sym.end_col,
                    start_byte=sym.start_byte,
                    end_byte=sym.end_byte,
                ),
                target_name=sym.qualified_name,
            )

        parsed_file_contexts.append((f, mod_node, facts, file_symbol_map))

    # 4. Second pass: imports (creating deduplicated EXTERNAL nodes), inheritance, and raw calls
    external_nodes: dict[str, NodeRecord] = {}

    for f, mod_node, facts, file_symbol_map in parsed_file_contexts:
        provenance = f"{facts.extractor_name}@{facts.extractor_version}"

        # Imports (src is ALWAYS module node)
        sorted_imports = sorted(
            facts.imports,
            key=lambda i: (i.start_line, i.start_col, i.start_byte, i.module_specifier),
        )
        for imp in sorted_imports:
            loc = SourceLocation(
                file_id=f.id,
                start_line=imp.start_line,
                start_col=imp.start_col,
                end_line=imp.end_line,
                end_col=imp.end_col,
                start_byte=imp.start_byte,
                end_byte=imp.end_byte,
            )
            res = import_index.resolve(f, imp)
            if res.status == EdgeStatus.DYNAMIC:
                target_label = imp.module_specifier or imp.raw_statement
                add_edge(
                    src=mod_node.id,
                    dst=None,
                    kind=EdgeKind.IMPORTS,
                    status=EdgeStatus.DYNAMIC,
                    provenance=provenance,
                    call_site=loc,
                    target_name=target_label,
                )
                diagnostics.append(
                    DiagnosticRecord(
                        id=make_diagnostic_id(
                            f.repo_rel_path,
                            "graph",
                            "DYNAMIC_IMPORT",
                            f"Dynamic import at line {imp.start_line}: {target_label}",
                            imp.start_line,
                        ),
                        file_path=f.repo_rel_path,
                        stage="graph",
                        severity="info",
                        reason_code="DYNAMIC_IMPORT",
                        message=f"Dynamic import at line {imp.start_line}: {target_label}",
                    )
                )
            elif res.status == EdgeStatus.RESOLVED:
                target_path = res.target_paths[0]
                dst_id = file_target_node_id.get(target_path)
                if dst_id is not None:
                    add_edge(
                        src=mod_node.id,
                        dst=dst_id,
                        kind=EdgeKind.IMPORTS,
                        status=EdgeStatus.RESOLVED,
                        provenance=provenance,
                        call_site=loc,
                        target_name=imp.module_specifier,
                    )
                else:
                    ext_node = _get_or_create_external(
                        external_nodes,
                        f.language,
                        imp.module_specifier or target_path,
                        facts.extractor_name,
                        facts.extractor_version,
                    )
                    add_edge(
                        src=mod_node.id,
                        dst=ext_node.id,
                        kind=EdgeKind.IMPORTS,
                        status=EdgeStatus.UNRESOLVED,
                        provenance=provenance,
                        call_site=loc,
                        target_name=imp.module_specifier,
                    )
            elif res.status == EdgeStatus.AMBIGUOUS:
                cand_ids = tuple(
                    file_target_node_id[p] for p in res.target_paths if p in file_target_node_id
                )
                add_edge(
                    src=mod_node.id,
                    dst=None,
                    kind=EdgeKind.IMPORTS,
                    status=EdgeStatus.AMBIGUOUS,
                    provenance=provenance,
                    call_site=loc,
                    target_name=imp.module_specifier,
                    candidates=cand_ids,
                )
            else:
                ext_label = res.external_name or imp.module_specifier or "<unknown>"
                ext_node = _get_or_create_external(
                    external_nodes,
                    f.language,
                    ext_label,
                    facts.extractor_name,
                    facts.extractor_version,
                )
                add_edge(
                    src=mod_node.id,
                    dst=ext_node.id,
                    kind=EdgeKind.IMPORTS,
                    status=EdgeStatus.UNRESOLVED,
                    provenance=provenance,
                    call_site=loc,
                    target_name=imp.module_specifier,
                )

        # Inheritance / Implements
        sorted_inh = sorted(
            facts.inheritances,
            key=lambda h: (h.start_line, h.start_col, h.start_byte, h.parent_name),
        )
        for inh in sorted_inh:
            child_node = file_symbol_map.get(inh.child_qualified_name)
            if child_node is None:
                continue
            loc = SourceLocation(
                file_id=f.id,
                start_line=inh.start_line,
                start_col=inh.start_col,
                end_line=inh.end_line,
                end_col=inh.end_col,
                start_byte=inh.start_byte,
                end_byte=inh.end_byte,
            )
            dst_id, status, candidates = _resolve_class_target(
                inh.parent_name,
                mod_node.qualified_name,
                file_symbol_map,
                class_nodes_by_qname,
                class_nodes_by_name,
            )
            add_edge(
                src=child_node.id,
                dst=dst_id,
                kind=inh.edge_kind,
                status=status,
                provenance=provenance,
                call_site=loc,
                target_name=inh.parent_name,
                candidates=candidates,
            )

        # Raw call sites (Phase 1 leaves CALLS unresolved; module node used for top-level calls)
        sorted_calls = sorted(
            facts.calls,
            key=lambda c: (c.start_line, c.start_col, c.start_byte, c.callee_name),
        )
        for call in sorted_calls:
            caller_node = (
                file_symbol_map.get(call.caller_qualified_name)
                if call.caller_qualified_name
                else None
            )
            src_node = caller_node if caller_node is not None else mod_node
            loc = SourceLocation(
                file_id=f.id,
                start_line=call.start_line,
                start_col=call.start_col,
                end_line=call.end_line,
                end_col=call.end_col,
                start_byte=call.start_byte,
                end_byte=call.end_byte,
            )
            add_edge(
                src=src_node.id,
                dst=None,
                kind=EdgeKind.CALLS,
                status=EdgeStatus.UNRESOLVED,
                provenance=provenance,
                call_site=loc,
                target_name=call.callee_name,
            )

    nodes.extend(sorted(external_nodes.values(), key=lambda n: n.id))
    nodes.sort(key=lambda n: n.id)
    edges.sort(key=lambda e: e.id)
    diagnostics.sort(key=lambda d: (d.file_path, d.reason_code, d.id))

    # Build initial snapshot before Phase 2 EdgeProvider hook
    temp_hash = compute_graph_hash(nodes, edges)
    snapshot = build_snapshot_record(
        DiscoveryResult(
            input_kind=discovery.input_kind,
            root_name=discovery.root_name,
            root_path=discovery.root_path,
            git_commit=discovery.git_commit,
            files=updated_files,
            sources=discovery.sources,
            diagnostics=diagnostics,
        ),
        temp_hash,
    )

    if edge_providers:
        edge_map: dict[str, EdgeRecord] = {e.id: e for e in edges}
        for provider in edge_providers:
            provided = provider.provide_edges(
                snapshot, nodes, list(edge_map.values()), updated_files
            )
            for pe in provided:
                edge_map[pe.id] = pe
        edges = sorted(edge_map.values(), key=lambda e: e.id)
        final_hash = compute_graph_hash(nodes, edges)
        snapshot = build_snapshot_record(
            DiscoveryResult(
                input_kind=discovery.input_kind,
                root_name=discovery.root_name,
                root_path=discovery.root_path,
                git_commit=discovery.git_commit,
                files=updated_files,
                sources=discovery.sources,
                diagnostics=diagnostics,
            ),
            final_hash,
        )

    return GraphIR(
        snapshot=snapshot,
        files=updated_files,
        nodes=nodes,
        edges=edges,
        diagnostics=diagnostics,
    )


def _get_or_create_external(
    external_nodes: dict[str, NodeRecord],
    language: str,
    qualified_name: str,
    extractor_name: str,
    extractor_version: str,
) -> NodeRecord:
    ext_id = make_external_node_id(language, qualified_name)
    if ext_id not in external_nodes:
        short_name = qualified_name.rsplit(".", 1)[-1].rsplit("/", 1)[-1]
        external_nodes[ext_id] = NodeRecord(
            id=ext_id,
            kind=NodeKind.EXTERNAL,
            raw_kind="external",
            name=short_name,
            qualified_name=qualified_name,
            language=language,
            file_id=None,
            start_line=None,
            start_col=None,
            end_line=None,
            end_col=None,
            start_byte=None,
            end_byte=None,
            signature=None,
            docstring=None,
            visibility=Visibility.UNKNOWN,
            is_test=False,
            content_hash=None,
            tier=Tier.TIER_1,
            extractor_name=extractor_name,
            extractor_version=extractor_version,
        )
    return external_nodes[ext_id]


def _resolve_class_target(
    parent_name: str,
    module_qname: str,
    file_symbol_map: dict[str, NodeRecord],
    class_nodes_by_qname: dict[str, list[NodeRecord]],
    class_nodes_by_name: dict[str, list[NodeRecord]],
) -> tuple[str | None, EdgeStatus, tuple[str, ...]]:
    clean = parent_name.strip()
    # 1. Exact same-file match
    local_qname = f"{module_qname}.{clean}"
    if local_qname in file_symbol_map and file_symbol_map[local_qname].kind == NodeKind.CLASS:
        return (file_symbol_map[local_qname].id, EdgeStatus.RESOLVED, ())
    if clean in file_symbol_map and file_symbol_map[clean].kind == NodeKind.CLASS:
        return (file_symbol_map[clean].id, EdgeStatus.RESOLVED, ())

    # 2. Exact repo-wide qualified_name match
    q_matches = class_nodes_by_qname.get(clean, [])
    if len(q_matches) == 1:
        return (q_matches[0].id, EdgeStatus.RESOLVED, ())
    if len(q_matches) > 1:
        return (None, EdgeStatus.AMBIGUOUS, tuple(sorted(m.id for m in q_matches)))

    # 3. Short name match across repo
    short = clean.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
    n_matches = class_nodes_by_name.get(short, [])
    if len(n_matches) == 1:
        return (n_matches[0].id, EdgeStatus.RESOLVED, ())
    if len(n_matches) > 1:
        return (None, EdgeStatus.AMBIGUOUS, tuple(sorted(m.id for m in n_matches)))

    return (None, EdgeStatus.UNRESOLVED, ())
