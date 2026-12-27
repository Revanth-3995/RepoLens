"""Native polyglot Tier-2 resolution provider (Tasks D1-D6 and E1-E3)."""

from __future__ import annotations

import posixpath
import re
from pathlib import Path

from repolens import __version__
from repolens.graph.enums import (
    METHOD_CONFIDENCE_MAP,
    Confidence,
    EdgeKind,
    EdgeStatus,
    NodeKind,
    ParseStatus,
    ResolutionMethod,
    Tier,
    UnresolvedReason,
    Visibility,
)
from repolens.graph.ids import make_diagnostic_id, make_edge_id, make_node_id
from repolens.graph.ir import (
    DiagnosticRecord,
    EdgeRecord,
    EdgeResolutionRecord,
    FileRecord,
    GraphIR,
    NodeRecord,
    SourceLocation,
)
from repolens.resolve.base import ProviderOutput, ResolutionOptions, ResolutionProvider
from repolens.resolve.bindings import FileBindings, extract_file_bindings
from repolens.resolve.project_config import ProjectConfigs, load_project_configs
from repolens.resolve.stdlib_data import is_builtin_symbol, is_stdlib_module
from repolens.resolve.symbol_table import SymbolTable

_ALL_CAPS_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")
_MAX_AMBIGUOUS = 10
_MAX_STRUCTURAL_IMPL = 500
_MAX_REFS_PER_FILE = 500


class NativeResolutionProvider(ResolutionProvider):
    """Deterministic multi-language scope, import, MRO, receiver-type, and CHA resolver."""

    name = "native"
    version = __version__
    languages = ("python", "javascript", "typescript", "java", "go", "c", "cpp")
    depends_on = ()

    def resolve(
        self,
        graph: GraphIR,
        options: ResolutionOptions,
    ) -> ProviderOutput:
        table = SymbolTable(graph)
        root_dir = Path(graph.snapshot.root_path)
        if graph.snapshot.input_kind == "single_file":
            root_dir = root_dir.parent

        all_paths = {f.repo_rel_path for f in graph.files}
        proj_cfg = load_project_configs(
            root_dir,
            all_paths,
            compile_commands_path=options.compile_commands,
        )

        # Group symbols by file_id for binding extraction
        syms_by_file: dict[str, list[NodeRecord]] = {}
        for n in graph.nodes:
            if n.file_id is not None and n.kind in (NodeKind.CLASS, NodeKind.FUNCTION):
                syms_by_file.setdefault(n.file_id, []).append(n)

        # Extract per-file bindings purely from on-disk bytes (sorted file order)
        bindings_by_file: dict[str, FileBindings] = {}
        raw_bytes_by_file: dict[str, bytes] = {}
        files_by_stem: dict[str, list[FileRecord]] = {}
        for f in sorted(graph.files, key=lambda x: x.repo_rel_path):
            stem = posixpath.splitext(posixpath.basename(f.repo_rel_path))[0]
            files_by_stem.setdefault(stem, []).append(f)
            if f.language not in self.languages or f.parse_status in (
                ParseStatus.SKIPPED,
                ParseStatus.ERROR,
            ):
                continue
            fpath = (
                Path(graph.snapshot.root_path)
                if graph.snapshot.input_kind == "single_file"
                else root_dir / f.repo_rel_path
            )
            try:
                raw_bytes = fpath.read_bytes()
            except OSError:
                continue
            raw_bytes_by_file[f.id] = raw_bytes
            bindings_by_file[f.id] = extract_file_bindings(f, raw_bytes, syms_by_file.get(f.id, []))

        table.file_bindings = bindings_by_file

        # Build resolved import edges lookup: (src_file_id, raw_specifier) -> target_file_id
        # For Go, also track multi-file package directories for AMBIGUOUS package imports.
        resolved_imports_by_file: dict[str, dict[str, str]] = {}
        go_pkg_imports_by_file: dict[str, dict[str, str]] = {}
        for e in graph.edges:
            if e.kind == EdgeKind.IMPORTS and e.call_site is not None and e.target_name:
                if e.dst is not None:
                    dst_node = table.nodes_by_id.get(e.dst)
                    if dst_node is not None and dst_node.file_id is not None:
                        resolved_imports_by_file.setdefault(e.call_site.file_id, {})[
                            e.target_name
                        ] = dst_node.file_id
                        frec = table.files_by_id.get(dst_node.file_id)
                        if frec and frec.language == "go":
                            go_pkg_imports_by_file.setdefault(e.call_site.file_id, {})[
                                e.target_name
                            ] = posixpath.dirname(frec.repo_rel_path)
                elif e.candidates:
                    first_dst = table.nodes_by_id.get(e.candidates[0])
                    if first_dst and first_dst.file_id:
                        frec = table.files_by_id.get(first_dst.file_id)
                        if frec and frec.language == "go":
                            go_pkg_imports_by_file.setdefault(e.call_site.file_id, {})[
                                e.target_name
                            ] = posixpath.dirname(frec.repo_rel_path)

        # One-level return-type propagation for var_call_assigns
        _propagate_return_types(bindings_by_file, table)

        # Build C/C++ header basename index for unique header fallback
        header_by_basename: dict[str, list[str]] = {}
        for p in sorted(all_paths):
            if p.lower().endswith((".h", ".hpp", ".hh", ".hxx")):
                header_by_basename.setdefault(posixpath.basename(p), []).append(p)

        output = ProviderOutput(provider_name=self.name)
        sid = graph.snapshot.id

        # Build Go/TS structural IMPLEMENTS & C++ test macros (Task E1 / E3)
        if options.emit_extras:
            self._emit_test_macro_nodes(graph, table, bindings_by_file, output)
            self._emit_structural_implements(graph, table, bindings_by_file, output)

        # Pass 1: Re-resolve IMPORTS, INHERITS, IMPLEMENTS first so MRO/CHA & imports are complete
        for edge in sorted(graph.edges, key=lambda e: e.id):
            if edge.kind == EdgeKind.IMPORTS:
                res = self._resolve_import_edge(
                    sid, edge, table, proj_cfg, header_by_basename, all_paths
                )
                output.resolutions.append(res)
                if res.status == EdgeStatus.RESOLVED and res.dst is not None and edge.call_site:
                    dst_n = table.nodes_by_id.get(res.dst)
                    if dst_n and dst_n.file_id and edge.target_name:
                        resolved_imports_by_file.setdefault(edge.call_site.file_id, {})[
                            edge.target_name
                        ] = dst_n.file_id
            elif edge.kind in (EdgeKind.INHERITS, EdgeKind.IMPLEMENTS):
                res = self._resolve_inheritance_edge(
                    sid, edge, table, bindings_by_file, resolved_imports_by_file
                )
                output.resolutions.append(res)
                if res.status == EdgeStatus.RESOLVED and res.dst is not None:
                    if edge.kind == EdgeKind.INHERITS:
                        table.direct_parents.setdefault(edge.src, []).append(res.dst)
                        table.direct_children.setdefault(res.dst, []).append(edge.src)
                    else:
                        table.impl_parents.setdefault(edge.src, []).append(res.dst)
                        table.impl_children.setdefault(res.dst, []).append(edge.src)

        # Pass 2: Resolve CALLS edges using full scope, MRO, CHA, imports, receiver inference
        for edge in sorted(graph.edges, key=lambda e: e.id):
            if edge.kind == EdgeKind.CALLS:
                res = self._resolve_call_edge(
                    sid,
                    edge,
                    table,
                    bindings_by_file,
                    resolved_imports_by_file,
                    go_pkg_imports_by_file,
                    options,
                    raw_bytes_by_file,
                    files_by_stem,
                )
                output.resolutions.append(res)

        # Pass 3: REFERENCES and static TESTS edges (Task E2 & E3)
        if options.emit_extras:
            self._emit_reference_edges(
                graph, table, bindings_by_file, resolved_imports_by_file, options, output
            )
            self._emit_test_edges(graph, table, bindings_by_file, resolved_imports_by_file, output)

        return output

    def _resolve_import_edge(
        self,
        snapshot_id: str,
        edge: EdgeRecord,
        table: SymbolTable,
        proj_cfg: ProjectConfigs,
        header_by_basename: dict[str, list[str]],
        all_paths: set[str],
    ) -> EdgeResolutionRecord:
        src_node = table.nodes_by_id.get(edge.src)
        lang = src_node.language if src_node else ""
        spec = (edge.target_name or "").strip()

        if edge.status == EdgeStatus.DYNAMIC:
            return EdgeResolutionRecord(
                snapshot_id=snapshot_id,
                edge_id=edge.id,
                provider=self.name,
                dst=None,
                status=EdgeStatus.DYNAMIC,
                method=ResolutionMethod.IMPORT_BINDING.value,
                reason="DYNAMIC_IMPORT",
                candidate_count=0,
                candidates=(),
                rank_info={},
                confidence=Confidence.HIGH,
            )

        # Already resolved to an internal file/module node in Phase 1
        if edge.status == EdgeStatus.RESOLVED and edge.dst is not None:
            dst_node = table.nodes_by_id.get(edge.dst)
            if dst_node is not None and dst_node.kind != NodeKind.EXTERNAL:
                return EdgeResolutionRecord(
                    snapshot_id=snapshot_id,
                    edge_id=edge.id,
                    provider=self.name,
                    dst=edge.dst,
                    status=EdgeStatus.RESOLVED,
                    method=ResolutionMethod.IMPORT_BINDING.value,
                    reason=None,
                    candidate_count=1,
                    candidates=(edge.dst,),
                    rank_info={},
                    confidence=Confidence.HIGH,
                )

        # Try tsconfig paths / package.json workspaces for JS/TS (D2)
        if lang in ("javascript", "typescript") and spec and not spec.startswith("."):
            ts_hit = _resolve_ts_alias(spec, proj_cfg, all_paths)
            if ts_hit is not None:
                mod = _module_for_path(ts_hit, table)
                if mod is not None:
                    return EdgeResolutionRecord(
                        snapshot_id=snapshot_id,
                        edge_id=edge.id,
                        provider=self.name,
                        dst=mod.id,
                        status=EdgeStatus.RESOLVED,
                        method=ResolutionMethod.IMPORT_BINDING.value,
                        reason=None,
                        candidate_count=1,
                        candidates=(mod.id,),
                        rank_info={"via": "tsconfig_or_workspace"},
                        confidence=Confidence.HIGH,
                    )

        # Try compile_commands.json -I dirs or unique header basename for C/C++ (D5)
        if lang in ("c", "cpp") and spec:
            for inc_dir in proj_cfg.c_include_dirs:
                cand = posixpath.normpath(posixpath.join(inc_dir, spec))
                if cand in all_paths:
                    mod = _module_for_path(cand, table)
                    if mod is not None:
                        return EdgeResolutionRecord(
                            snapshot_id=snapshot_id,
                            edge_id=edge.id,
                            provider=self.name,
                            dst=mod.id,
                            status=EdgeStatus.RESOLVED,
                            method=ResolutionMethod.SAME_HEADER_DECL.value,
                            reason=None,
                            candidate_count=1,
                            candidates=(mod.id,),
                            rank_info={"via": "compile_commands"},
                            confidence=Confidence.HIGH,
                        )
            # Quoted include unique basename fallback
            if not is_stdlib_module(lang, spec):
                bname = posixpath.basename(spec)
                hits = header_by_basename.get(bname, [])
                if len(hits) == 1:
                    mod = _module_for_path(hits[0], table)
                    if mod is not None:
                        return EdgeResolutionRecord(
                            snapshot_id=snapshot_id,
                            edge_id=edge.id,
                            provider=self.name,
                            dst=mod.id,
                            status=EdgeStatus.RESOLVED,
                            method=ResolutionMethod.SAME_HEADER_DECL.value,
                            reason=None,
                            candidate_count=1,
                            candidates=(mod.id,),
                            rank_info={"via": "unique_header_basename"},
                            confidence=Confidence.MEDIUM,
                        )

        if edge.status == EdgeStatus.AMBIGUOUS and edge.candidates:
            cands = edge.candidates[:_MAX_AMBIGUOUS]
            return EdgeResolutionRecord(
                snapshot_id=snapshot_id,
                edge_id=edge.id,
                provider=self.name,
                dst=None,
                status=EdgeStatus.AMBIGUOUS,
                method=ResolutionMethod.IMPORT_BINDING.value,
                reason=None,
                candidate_count=len(edge.candidates),
                candidates=cands,
                rank_info={},
                confidence=Confidence.MEDIUM,
            )

        # Bundled and script-style Python modules may use sibling imports.
        # Only resolve an exact sibling path, never a global basename match.
        if lang == "python" and spec and edge.call_site and not spec.startswith("."):
            src_file = table.files_by_id.get(edge.call_site.file_id)
            if src_file is not None:
                sibling = posixpath.normpath(posixpath.join(
                    posixpath.dirname(src_file.repo_rel_path), spec.replace(".", "/")
                ))
                for candidate in (sibling + ".py", sibling + "/__init__.py"):
                    mod = _module_for_path(candidate, table)
                    if mod is not None:
                        return EdgeResolutionRecord(
                            snapshot_id=snapshot_id, edge_id=edge.id, provider=self.name,
                            dst=mod.id, status=EdgeStatus.RESOLVED,
                            method=ResolutionMethod.IMPORT_BINDING.value, reason=None,
                            candidate_count=1, candidates=(mod.id,),
                            rank_info={"via": "python_sibling_module"},
                            confidence=Confidence.MEDIUM,
                        )

        # External or stdlib classification (D6)
        reason = (
            UnresolvedReason.BUILTIN_OR_STDLIB.value
            if is_stdlib_module(lang, spec)
            else UnresolvedReason.EXTERNAL_PACKAGE.value
        )
        return EdgeResolutionRecord(
            snapshot_id=snapshot_id,
            edge_id=edge.id,
            provider=self.name,
            dst=edge.dst,  # External node if present
            status=EdgeStatus.UNRESOLVED,
            method=ResolutionMethod.IMPORT_BINDING.value,
            reason=reason,
            candidate_count=0,
            candidates=(),
            rank_info={},
            confidence=Confidence.HIGH,
        )

    def _resolve_inheritance_edge(
        self,
        snapshot_id: str,
        edge: EdgeRecord,
        table: SymbolTable,
        bindings_by_file: dict[str, FileBindings],
        resolved_imports_by_file: dict[str, dict[str, str]],
    ) -> EdgeResolutionRecord:
        if edge.status == EdgeStatus.RESOLVED and edge.dst is not None:
            return EdgeResolutionRecord(
                snapshot_id=snapshot_id,
                edge_id=edge.id,
                provider=self.name,
                dst=edge.dst,
                status=EdgeStatus.RESOLVED,
                method=edge.method or ResolutionMethod.QUALIFIED_NAME.value,
                reason=None,
                candidate_count=1,
                candidates=(edge.dst,),
                rank_info={},
                confidence=Confidence.HIGH,
            )

        src_node = table.nodes_by_id.get(edge.src)
        lang = src_node.language if src_node else ""
        file_id = (
            edge.call_site.file_id if edge.call_site else (src_node.file_id if src_node else None)
        )
        target = (edge.target_name or "").strip()
        short = target.rsplit(".", 1)[-1].rsplit("::", 1)[-1]

        # Try import bindings in source file first
        if file_id and file_id in bindings_by_file:
            fb = bindings_by_file[file_id]
            for imp in fb.import_bindings:
                if imp.local_name == short or imp.local_name == target.split(".", 1)[0]:
                    tgt_fid = resolved_imports_by_file.get(file_id, {}).get(imp.module_specifier)
                    if tgt_fid:
                        tgt_mod = table.module_by_file_id.get(tgt_fid)
                        if tgt_mod is not None:
                            hits = table.top_level_by_module_id.get(tgt_mod.id, {}).get(short, [])
                            cls_hits = [h for h in hits if h.kind == NodeKind.CLASS]
                            if len(cls_hits) == 1:
                                return EdgeResolutionRecord(
                                    snapshot_id=snapshot_id,
                                    edge_id=edge.id,
                                    provider=self.name,
                                    dst=cls_hits[0].id,
                                    status=EdgeStatus.RESOLVED,
                                    method=ResolutionMethod.IMPORT_BINDING.value,
                                    reason=None,
                                    candidate_count=1,
                                    candidates=(cls_hits[0].id,),
                                    rank_info={},
                                    confidence=Confidence.HIGH,
                                )

        if is_builtin_symbol(lang, short):
            return EdgeResolutionRecord(
                snapshot_id=snapshot_id,
                edge_id=edge.id,
                provider=self.name,
                dst=None,
                status=EdgeStatus.UNRESOLVED,
                method=ResolutionMethod.RAW_UNRESOLVED.value,
                reason=UnresolvedReason.BUILTIN_OR_STDLIB.value,
                candidate_count=0,
                candidates=(),
                rank_info={},
                confidence=Confidence.HIGH,
            )

        cands = table.global_classes_by_lang_name.get((lang, short), [])
        if len(cands) == 1:
            return EdgeResolutionRecord(
                snapshot_id=snapshot_id,
                edge_id=edge.id,
                provider=self.name,
                dst=cands[0].id,
                status=EdgeStatus.RESOLVED,
                method=ResolutionMethod.GLOBAL_UNIQUE_NAME.value,
                reason=None,
                candidate_count=1,
                candidates=(cands[0].id,),
                rank_info={},
                confidence=Confidence.LOW,
            )
        if len(cands) > 1:
            capped = tuple(c.id for c in cands[:_MAX_AMBIGUOUS])
            return EdgeResolutionRecord(
                snapshot_id=snapshot_id,
                edge_id=edge.id,
                provider=self.name,
                dst=None,
                status=EdgeStatus.AMBIGUOUS,
                method=ResolutionMethod.GLOBAL_UNIQUE_NAME.value,
                reason=None,
                candidate_count=len(cands),
                candidates=capped,
                rank_info={},
                confidence=Confidence.LOW,
            )

        return EdgeResolutionRecord(
            snapshot_id=snapshot_id,
            edge_id=edge.id,
            provider=self.name,
            dst=None,
            status=EdgeStatus.UNRESOLVED,
            method=ResolutionMethod.RAW_UNRESOLVED.value,
            reason=UnresolvedReason.NO_CANDIDATE.value,
            candidate_count=0,
            candidates=(),
            rank_info={},
            confidence=Confidence.LOW,
        )

    def _resolve_call_edge(
        self,
        snapshot_id: str,
        edge: EdgeRecord,
        table: SymbolTable,
        bindings_by_file: dict[str, FileBindings],
        resolved_imports_by_file: dict[str, dict[str, str]],
        go_pkg_imports_by_file: dict[str, dict[str, str]],
        options: ResolutionOptions,
        raw_bytes_by_file: dict[str, bytes],
        files_by_stem: dict[str, list[FileRecord]],
    ) -> EdgeResolutionRecord:
        src_node = table.nodes_by_id.get(edge.src)
        lang = src_node.language if src_node else ""
        file_id = (
            edge.call_site.file_id
            if edge.call_site is not None
            else (src_node.file_id if src_node else None)
        )
        file_rec = table.files_by_id.get(file_id) if file_id else None
        fb = bindings_by_file.get(file_id) if file_id else None
        callee = (edge.target_name or "").strip()

        def make_res(
            dst: str | None,
            status: EdgeStatus,
            method: ResolutionMethod,
            reason: str | None = None,
            cands: tuple[str, ...] = (),
            total_cands: int | None = None,
            rank_info: dict[str, object] | None = None,
            conf_override: Confidence | None = None,
        ) -> EdgeResolutionRecord:
            conf = conf_override or METHOD_CONFIDENCE_MAP[method]
            return EdgeResolutionRecord(
                snapshot_id=snapshot_id,
                edge_id=edge.id,
                provider=self.name,
                dst=dst,
                status=status,
                method=method.value,
                reason=reason,
                candidate_count=total_cands if total_cands is not None else len(cands),
                candidates=cands[:_MAX_AMBIGUOUS],
                rank_info=rank_info or {},
                confidence=conf,
            )

        # 1. Dynamic site detection
        if fb is not None and edge.call_site is not None:
            dyn = fb.dynamic_calls.get((edge.call_site.start_line, edge.call_site.start_col))
            if dyn is not None:
                return make_res(
                    None,
                    EdgeStatus.DYNAMIC,
                    ResolutionMethod.LOCAL_BINDING,
                    reason=dyn.value,
                    conf_override=Confidence.HIGH,
                )

        if not callee:
            return make_res(
                None,
                EdgeStatus.UNRESOLVED,
                ResolutionMethod.RAW_UNRESOLVED,
                reason=UnresolvedReason.NO_CANDIDATE.value,
            )

        # Parse call arity from in-memory source slice (for Java/C++ overload selection)
        call_arity = (
            _infer_call_arity(edge, file_id, raw_bytes_by_file) if lang in ("java", "cpp") else None
        )

        scope_qname = (
            src_node.qualified_name if src_node and src_node.kind != NodeKind.MODULE else ""
        )
        enclosing_cls = table.enclosing_class(edge.src) if src_node else None
        if enclosing_cls is None and src_node and src_node.kind == NodeKind.CLASS:
            enclosing_cls = src_node

        # Normalize Python super().method()
        if lang == "python" and callee.startswith("super().") and enclosing_cls is not None:
            m_name = callee[len("super().") :]
            for base_id in table.compute_mro(enclosing_cls.id)[1:]:
                hits = table.members_by_class_id.get(base_id, {}).get(m_name, [])
                if len(hits) == 1:
                    return make_res(
                        hits[0].id,
                        EdgeStatus.RESOLVED,
                        ResolutionMethod.INHERITED_MEMBER,
                        cands=(hits[0].id,),
                    )
                if len(hits) > 1:
                    return make_res(
                        None,
                        EdgeStatus.AMBIGUOUS,
                        ResolutionMethod.INHERITED_MEMBER,
                        cands=tuple(h.id for h in hits),
                    )

        # Normalize Java / JS / TS super.method()
        if (
            lang in ("java", "javascript", "typescript")
            and callee.startswith("super.")
            and enclosing_cls is not None
        ):
            m_name = callee[len("super.") :]
            for base_id in table.compute_mro(enclosing_cls.id)[1:]:
                hits = _filter_by_arity(
                    table.members_by_class_id.get(base_id, {}).get(m_name, []), call_arity
                )
                if len(hits) == 1:
                    return make_res(
                        hits[0].id,
                        EdgeStatus.RESOLVED,
                        ResolutionMethod.INHERITED_MEMBER,
                        cands=(hits[0].id,),
                    )
                if len(hits) > 1:
                    return make_res(
                        None,
                        EdgeStatus.AMBIGUOUS,
                        ResolutionMethod.INHERITED_MEMBER,
                        cands=tuple(h.id for h in hits),
                    )

        # Resolve local alias chain (e.g. f = g)
        if fb is not None and "." not in callee and "::" not in callee:
            aliased = fb.var_aliases.get((scope_qname, callee)) or fb.var_aliases.get(("", callee))
            if aliased:
                callee = aliased

        # Check C/C++ template or macro calls
        if lang in ("c", "cpp"):
            if "<" in callee and ">" in callee and "::" not in callee.split("<", 1)[0]:
                pass
            if "<" in callee and ">" in callee:
                # Try stripping template args first; if unresolved, label TEMPLATE_OR_GENERIC
                pass
            if _ALL_CAPS_RE.match(callee):
                return make_res(
                    None,
                    EdgeStatus.UNRESOLVED,
                    ResolutionMethod.RAW_UNRESOLVED,
                    reason=UnresolvedReason.MACRO.value,
                )

        # Split receiver vs member (handle -> in C/C++, :: in C++, . otherwise)
        if lang in ("c", "cpp") and "->" in callee:
            sep: str | None = "->"
        elif lang == "cpp" and "::" in callee:
            sep = "::"
        elif "." in callee:
            sep = "."
        else:
            sep = None

        if sep is None:
            # --- BARE / FREE CALL ---
            # 2a. Nested local function inside enclosing function
            if src_node is not None and src_node.kind == NodeKind.FUNCTION:
                nested = [
                    ch
                    for ch in table.children_by_parent_id.get(src_node.id, [])
                    if ch.kind == NodeKind.FUNCTION and ch.name == callee
                ]
                if len(nested) == 1:
                    return make_res(
                        nested[0].id,
                        EdgeStatus.RESOLVED,
                        ResolutionMethod.LOCAL_BINDING,
                        cands=(nested[0].id,),
                    )

            # 2b. Enclosing class method (Java / C++ implicit `this`)
            if enclosing_cls is not None and lang in ("java", "cpp"):
                hits, inherited = table.lookup_member(enclosing_cls.id, callee)
                hits = _filter_by_arity(hits, call_arity)
                if len(hits) == 1:
                    m = (
                        ResolutionMethod.INHERITED_MEMBER
                        if inherited
                        else ResolutionMethod.SELF_THIS_MEMBER
                    )
                    return make_res(hits[0].id, EdgeStatus.RESOLVED, m, cands=(hits[0].id,))
                if len(hits) > 1:
                    return make_res(
                        None,
                        EdgeStatus.AMBIGUOUS,
                        ResolutionMethod.INHERITED_MEMBER
                        if inherited
                        else ResolutionMethod.SELF_THIS_MEMBER,
                        cands=tuple(h.id for h in hits),
                    )

            # 2c. Same module top-level symbol (function or class constructor)
            mod_node = table.module_by_file_id.get(file_id) if file_id else None
            if mod_node is not None:
                mod_hits = table.top_level_by_module_id.get(mod_node.id, {}).get(callee, [])
                res_mod = _resolve_symbol_list(
                    mod_hits,
                    lang,
                    call_arity,
                    table,
                    ResolutionMethod.LOCAL_BINDING,
                )
                if res_mod is not None:
                    return make_res(*res_mod)

            # 2d. Imported symbol binding (`from mod import fn`, `import { fn }`, `import static`)
            if fb is not None and file_id is not None:
                imp_res = self._resolve_imported_symbol(
                    callee, lang, file_id, fb, table, resolved_imports_by_file, call_arity
                )
                if imp_res is not None:
                    return make_res(*imp_res)

            # 2e. Same package / same TU included headers (Java / Go / C / C++)
            pkg_res = self._resolve_same_package_or_headers(
                callee,
                lang,
                file_rec,
                fb,
                table,
                resolved_imports_by_file,
                call_arity,
                files_by_stem,
            )
            if pkg_res is not None:
                return make_res(*pkg_res)

            # 2f. Builtin check (before global fallback!)
            if is_builtin_symbol(lang, callee):
                return make_res(
                    None,
                    EdgeStatus.UNRESOLVED,
                    ResolutionMethod.RAW_UNRESOLVED,
                    reason=UnresolvedReason.BUILTIN_OR_STDLIB.value,
                )

            # 2g. Check if bound to an external import -> EXTERNAL_PACKAGE
            if fb is not None and _is_external_import_name(
                callee, lang, file_id, fb, resolved_imports_by_file
            ):
                return make_res(
                    None,
                    EdgeStatus.UNRESOLVED,
                    ResolutionMethod.IMPORT_BINDING,
                    reason=UnresolvedReason.EXTERNAL_PACKAGE.value,
                )

        else:
            # --- MEMBER / QUALIFIED CALL (receiver.member or Cls::member) ---
            recv, member = callee.rsplit(sep, 1)
            recv = recv.strip()
            member = member.strip()

            # 3a. self.method() / cls.method() / this.method() / this->method()
            if (
                recv in ("self", "cls", "this")
                or (lang == "cpp" and recv == "this->")
                or (lang == "go" and _is_go_receiver_var(recv, scope_qname, fb))
            ):
                target_cls = enclosing_cls
                if target_cls is None and lang == "go" and fb is not None:
                    rtypes = fb.var_types.get((scope_qname, recv), ())
                    if rtypes:
                        cands = table.global_classes_by_lang_name.get(("go", rtypes[0]), [])
                        if len(cands) == 1:
                            target_cls = cands[0]
                if target_cls is not None:
                    hits, inherited = table.lookup_member(target_cls.id, member)
                    hits = _filter_by_arity(hits, call_arity)
                    if len(hits) == 1:
                        m = (
                            ResolutionMethod.INHERITED_MEMBER
                            if inherited
                            else ResolutionMethod.SELF_THIS_MEMBER
                        )
                        return make_res(hits[0].id, EdgeStatus.RESOLVED, m, cands=(hits[0].id,))
                    if len(hits) > 1:
                        return make_res(
                            None,
                            EdgeStatus.AMBIGUOUS,
                            ResolutionMethod.INHERITED_MEMBER
                            if inherited
                            else ResolutionMethod.SELF_THIS_MEMBER,
                            cands=tuple(h.id for h in hits),
                        )

            # 3b. Module/namespace-qualified call (`mod.fn()` or `pkg.Func()` or `Cls::fn()`)
            if fb is not None and file_id is not None:
                qual_res = self._resolve_qualified_receiver(
                    recv,
                    member,
                    lang,
                    file_id,
                    fb,
                    table,
                    resolved_imports_by_file,
                    go_pkg_imports_by_file,
                    call_arity,
                )
                if qual_res is not None:
                    return make_res(*qual_res)

            # 3c. Receiver-type inference (`obj.method()` where `obj` has inferred type(s))
            if fb is not None and file_id is not None:
                recv_res = self._resolve_via_receiver_inference(
                    recv,
                    member,
                    lang,
                    scope_qname,
                    enclosing_cls,
                    file_id,
                    fb,
                    bindings_by_file,
                    table,
                    resolved_imports_by_file,
                    call_arity,
                )
                if recv_res is not None:
                    return make_res(*recv_res)

            # 3d. Builtin or external module receiver (`fmt.Println`, `json.dumps`, etc.)
            if is_builtin_symbol(lang, callee) or is_builtin_symbol(lang, recv.split(".")[0]):
                return make_res(
                    None,
                    EdgeStatus.UNRESOLVED,
                    ResolutionMethod.RAW_UNRESOLVED,
                    reason=UnresolvedReason.BUILTIN_OR_STDLIB.value,
                )
            if fb is not None and _is_external_import_name(
                recv.split(sep, 1)[0],
                lang,
                file_id,
                fb,
                resolved_imports_by_file,
                go_pkg_imports_by_file,
            ):
                reason = (
                    UnresolvedReason.BUILTIN_OR_STDLIB.value
                    if is_stdlib_module(lang, _bound_spec(recv.split(sep, 1)[0], fb))
                    else UnresolvedReason.EXTERNAL_PACKAGE.value
                )
                return make_res(
                    None,
                    EdgeStatus.UNRESOLVED,
                    ResolutionMethod.IMPORT_BINDING,
                    reason=reason,
                )

        # 4. Global fallback (`--fallback-name-match off|unique|all`)
        simple = callee.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
        if options.fallback_name_match != "off":
            cands = table.global_by_lang_name.get((lang, simple), [])
            cands = _filter_by_arity(cands, call_arity)
            if len(cands) == 1:
                tgt = _maybe_python_init(cands[0], table)
                return make_res(
                    tgt.id,
                    EdgeStatus.RESOLVED,
                    ResolutionMethod.GLOBAL_UNIQUE_NAME,
                    cands=(tgt.id,),
                    conf_override=Confidence.LOW,
                )
            if len(cands) > 1:
                return make_res(
                    None,
                    EdgeStatus.AMBIGUOUS,
                    ResolutionMethod.GLOBAL_UNIQUE_NAME,
                    cands=tuple(c.id for c in cands[:_MAX_AMBIGUOUS]),
                    total_cands=len(cands),
                    conf_override=Confidence.LOW,
                )

        # 5. Unresolved reason classification
        if "<" in callee and ">" in callee and lang in ("cpp", "java"):
            reason_final = UnresolvedReason.TEMPLATE_OR_GENERIC.value
        elif file_rec is not None and file_rec.parse_status == ParseStatus.PARTIAL:
            reason_final = UnresolvedReason.PARSE_PARTIAL.value
        else:
            reason_final = UnresolvedReason.NO_CANDIDATE.value

        return make_res(
            None,
            EdgeStatus.UNRESOLVED,
            ResolutionMethod.RAW_UNRESOLVED,
            reason=reason_final,
        )

    def _resolve_imported_symbol(
        self,
        name: str,
        lang: str,
        file_id: str,
        fb: FileBindings,
        table: SymbolTable,
        resolved_imports_by_file: dict[str, dict[str, str]],
        call_arity: int | None,
        files_by_stem: dict[str, list[FileRecord]] | None = None,
    ) -> tuple[str | None, EdgeStatus, ResolutionMethod, str | None, tuple[str, ...]] | None:
        imp_map = resolved_imports_by_file.get(file_id, {})
        for imp in fb.import_bindings:
            if imp.local_name != name and imp.local_name != "*":
                continue
            tgt_fid = imp_map.get(imp.module_specifier)
            if tgt_fid is None:
                continue
            tgt_mod = table.module_by_file_id.get(tgt_fid)
            if tgt_mod is None:
                continue
            lookup_name = (
                imp.imported_symbol
                if imp.imported_symbol and imp.imported_symbol not in ("*", "default")
                else name
            )
            hits = table.top_level_by_module_id.get(tgt_mod.id, {}).get(lookup_name, [])
            res = _resolve_symbol_list(
                hits, lang, call_arity, table, ResolutionMethod.IMPORT_BINDING
            )
            if res is not None:
                return res
            # Follow 1-hop Python __init__.py or JS/TS re-export
            reexp_hits = _follow_reexport(lookup_name, tgt_fid, table, resolved_imports_by_file)
            if reexp_hits:
                res2 = _resolve_symbol_list(
                    reexp_hits, lang, call_arity, table, ResolutionMethod.IMPORT_BINDING
                )
                if res2 is not None:
                    return res2
        return None

    def _resolve_same_package_or_headers(
        self,
        name: str,
        lang: str,
        file_rec: FileRecord | None,
        fb: FileBindings | None,
        table: SymbolTable,
        resolved_imports_by_file: dict[str, dict[str, str]],
        call_arity: int | None,
        files_by_stem: dict[str, list[FileRecord]] | None = None,
    ) -> tuple[str | None, EdgeStatus, ResolutionMethod, str | None, tuple[str, ...]] | None:
        if file_rec is None:
            return None
        if lang == "go":
            pkg_dir = posixpath.dirname(file_rec.repo_rel_path)
            hits = table.go_pkg_funcs.get(pkg_dir, {}).get(name, []) + table.go_pkg_classes.get(
                pkg_dir, {}
            ).get(name, [])
            return _resolve_symbol_list(
                hits, lang, call_arity, table, ResolutionMethod.SAME_PACKAGE
            )
        if lang == "java":
            mod = table.module_by_file_id.get(file_rec.id)
            if mod is not None and "." in mod.qualified_name:
                pkg = mod.qualified_name.rsplit(".", 1)[0]
                hits = table.java_package_classes.get(pkg, {}).get(name, [])
                return _resolve_symbol_list(
                    hits, lang, call_arity, table, ResolutionMethod.SAME_PACKAGE
                )
        if lang in ("c", "cpp") and fb is not None:
            imp_map = resolved_imports_by_file.get(file_rec.id, {})
            hits = []
            # Search included headers and matching .c/.cpp definition files
            for imp in fb.import_bindings:
                tgt_fid = imp_map.get(imp.module_specifier)
                if tgt_fid and tgt_fid in table.module_by_file_id:
                    tmod = table.module_by_file_id[tgt_fid]
                    hits.extend(table.top_level_by_module_id.get(tmod.id, {}).get(name, []))
            # Prefer definitions over header declarations
            defs = [h for h in hits if h.raw_kind != "declaration"]
            chosen = defs if defs else hits
            res = _resolve_symbol_list(
                chosen, lang, call_arity, table, ResolutionMethod.SAME_HEADER_DECL
            )
            if res is not None:
                return res
            # Same-stem header <-> source (e.g. foo.h <-> foo.c) via pre-indexed map
            stem = posixpath.splitext(posixpath.basename(file_rec.repo_rel_path))[0]
            candidates_f = (
                files_by_stem.get(stem, []) if files_by_stem is not None else table.graph.files
            )
            for f in candidates_f:
                if (
                    f.id != file_rec.id
                    and posixpath.splitext(posixpath.basename(f.repo_rel_path))[0] == stem
                ):
                    m2 = table.module_by_file_id.get(f.id)
                    if m2 is not None:
                        h2 = table.top_level_by_module_id.get(m2.id, {}).get(name, [])
                        res2 = _resolve_symbol_list(
                            h2, lang, call_arity, table, ResolutionMethod.SAME_HEADER_DECL
                        )
                        if res2 is not None:
                            return res2
        return None

    def _resolve_qualified_receiver(
        self,
        recv: str,
        member: str,
        lang: str,
        file_id: str,
        fb: FileBindings,
        table: SymbolTable,
        resolved_imports_by_file: dict[str, dict[str, str]],
        go_pkg_imports_by_file: dict[str, dict[str, str]],
        call_arity: int | None,
    ) -> tuple[str | None, EdgeStatus, ResolutionMethod, str | None, tuple[str, ...]] | None:
        imp_map = resolved_imports_by_file.get(file_id, {})
        go_pkg_map = go_pkg_imports_by_file.get(file_id, {})
        root_recv = recv.split(".")[0].split("::")[0]

        # Direct class static call (`User.create()` or `Worker::run()`)
        mod_node = table.module_by_file_id.get(file_id)
        if mod_node is not None:
            cls_hits = [
                n
                for n in table.top_level_by_module_id.get(mod_node.id, {}).get(recv, [])
                if n.kind == NodeKind.CLASS
            ]
            if len(cls_hits) == 1:
                m_hits, inh = table.lookup_member(cls_hits[0].id, member)
                m_hits = _filter_by_arity(m_hits, call_arity)
                res = _resolve_symbol_list(
                    m_hits,
                    lang,
                    call_arity,
                    table,
                    ResolutionMethod.INHERITED_MEMBER if inh else ResolutionMethod.QUALIFIED_NAME,
                )
                if res is not None:
                    return res

        # Imported module/package or imported class
        for imp in fb.import_bindings:
            if imp.local_name != root_recv:
                continue
            if lang == "go" and imp.module_specifier in go_pkg_map:
                pkg_dir = go_pkg_map[imp.module_specifier]
                hits = table.go_pkg_funcs.get(pkg_dir, {}).get(
                    member, []
                ) + table.go_pkg_classes.get(pkg_dir, {}).get(member, [])
                return _resolve_symbol_list(
                    hits, lang, call_arity, table, ResolutionMethod.IMPORT_BINDING
                )
            tgt_fid = imp_map.get(imp.module_specifier)
            if tgt_fid is None:
                continue
            tgt_mod = table.module_by_file_id.get(tgt_fid)
            if tgt_mod is not None:
                if imp.imported_symbol is None:
                    # `import mod; mod.fn()`
                    hits = table.top_level_by_module_id.get(tgt_mod.id, {}).get(member, [])
                    return _resolve_symbol_list(
                        hits, lang, call_arity, table, ResolutionMethod.IMPORT_BINDING
                    )
                # `from mod import Cls; Cls.method()`
                cls_cands = [
                    n
                    for n in table.top_level_by_module_id.get(tgt_mod.id, {}).get(
                        imp.imported_symbol, []
                    )
                    if n.kind == NodeKind.CLASS
                ]
                if len(cls_cands) == 1:
                    m_hits, _ = table.lookup_member(cls_cands[0].id, member)
                    return _resolve_symbol_list(
                        m_hits, lang, call_arity, table, ResolutionMethod.IMPORT_BINDING
                    )
        return None

    def _resolve_via_receiver_inference(
        self,
        recv: str,
        member: str,
        lang: str,
        scope_qname: str,
        enclosing_cls: NodeRecord | None,
        file_id: str,
        fb: FileBindings,
        bindings_by_file: dict[str, FileBindings],
        table: SymbolTable,
        resolved_imports_by_file: dict[str, dict[str, str]],
        call_arity: int | None,
        files_by_stem: dict[str, list[FileRecord]] | None = None,
    ) -> tuple[str | None, EdgeStatus, ResolutionMethod, str | None, tuple[str, ...]] | None:
        inferred_types: tuple[str, ...] = ()
        if recv.startswith(("self.", "this.")) and enclosing_cls is not None:
            attr = recv.split(".", 1)[1]
            inferred_types = fb.field_types.get((enclosing_cls.qualified_name, attr), ())
        else:
            inferred_types = fb.var_types.get((scope_qname, recv), ()) or fb.var_types.get(
                ("", recv), ()
            )
            if not inferred_types and enclosing_cls is not None:
                inferred_types = fb.field_types.get((enclosing_cls.qualified_name, recv), ())

        if not inferred_types:
            return None

        all_member_hits: list[NodeRecord] = []
        used_cha = False
        for tname in inferred_types:
            short_t = tname.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
            cls_nodes = self._find_class_in_context(
                short_t, lang, file_id, fb, table, resolved_imports_by_file
            )
            for cn in cls_nodes:
                # 1. Interface / abstract dispatch via CHA first (Java/Go/TS/C++)
                if cn.raw_kind in ("interface", "abstract_class"):
                    cha_hits = table.lookup_cha_methods(cn.id, member)
                    if cha_hits:
                        used_cha = True
                        all_member_hits.extend(cha_hits)
                        continue
                # 2. Go 1-level embedded struct method promotion (before interface implements)
                if lang == "go" and cn.file_id and cn.file_id in bindings_by_file:
                    direct_go, _ = table.lookup_member(cn.id, member, include_inherited=False)
                    if direct_go:
                        all_member_hits.extend(direct_go)
                        continue
                    embs = bindings_by_file[cn.file_id].go_embedded_types.get(cn.qualified_name, [])
                    emb_hits: list[NodeRecord] = []
                    for emb in embs:
                        for ec in table.global_classes_by_lang_name.get(("go", emb), []):
                            eh, _ = table.lookup_member(ec.id, member, include_inherited=False)
                            emb_hits.extend(eh)
                    if emb_hits:
                        used_cha = True
                        all_member_hits.extend(emb_hits)
                        continue
                # 3. Direct member or MRO on concrete class
                m_hits, inh = table.lookup_member(cn.id, member)
                if m_hits:
                    if inh:
                        used_cha = True
                    all_member_hits.extend(m_hits)
                    continue
                # 4. Polymorphic subtype dispatch if concrete class has subclasses
                if table.get_subtypes(cn.id):
                    cha_hits = table.lookup_cha_methods(cn.id, member)
                    if cha_hits:
                        used_cha = True
                        all_member_hits.extend(cha_hits)
                        continue

        # Deduplicate while preserving order
        dedup: list[NodeRecord] = []
        seen_ids: set[str] = set()
        for h in all_member_hits:
            if h.id not in seen_ids:
                seen_ids.add(h.id)
                dedup.append(h)

        dedup = _filter_by_arity(dedup, call_arity)
        if not dedup:
            return None
        method = ResolutionMethod.INHERITED_MEMBER if used_cha else ResolutionMethod.QUALIFIED_NAME
        if len(dedup) == 1:
            return (dedup[0].id, EdgeStatus.RESOLVED, method, None, (dedup[0].id,))
        return (
            None,
            EdgeStatus.AMBIGUOUS,
            method,
            None,
            tuple(h.id for h in dedup[:_MAX_AMBIGUOUS]),
        )

    def _find_class_in_context(
        self,
        short_name: str,
        lang: str,
        file_id: str,
        fb: FileBindings,
        table: SymbolTable,
        resolved_imports_by_file: dict[str, dict[str, str]],
    ) -> list[NodeRecord]:
        mod = table.module_by_file_id.get(file_id)
        if mod is not None:
            local = [
                n
                for n in table.top_level_by_module_id.get(mod.id, {}).get(short_name, [])
                if n.kind == NodeKind.CLASS
            ]
            if local:
                return local
        imp_map = resolved_imports_by_file.get(file_id, {})
        for imp in fb.import_bindings:
            if imp.local_name == short_name or imp.local_name == "*":
                tgt_fid = imp_map.get(imp.module_specifier)
                if tgt_fid and tgt_fid in table.module_by_file_id:
                    tmod = table.module_by_file_id[tgt_fid]
                    hits = [
                        n
                        for n in table.top_level_by_module_id.get(tmod.id, {}).get(short_name, [])
                        if n.kind == NodeKind.CLASS
                    ]
                    if hits:
                        return hits
        return table.global_classes_by_lang_name.get((lang, short_name), [])

    def _emit_structural_implements(
        self,
        graph: GraphIR,
        table: SymbolTable,
        bindings_by_file: dict[str, FileBindings],
        output: ProviderOutput,
    ) -> None:
        """Task E1: Go structural IMPLEMENTS + optional TS structural IMPLEMENTS fallback."""
        # Collect Go methods by receiver struct name per package/repo
        go_interfaces: list[NodeRecord] = [
            n
            for n in table.classes_by_id.values()
            if n.language == "go" and n.raw_kind == "interface"
        ]
        go_structs: list[NodeRecord] = [
            n for n in table.classes_by_id.values() if n.language == "go" and n.raw_kind == "struct"
        ]

        # Build Go method signature sets: (name, param_count)
        def method_set(cls_id: str, depth: int = 0) -> set[tuple[str, int]]:
            mset: set[tuple[str, int]] = set()
            for m_name, m_nodes in table.members_by_class_id.get(cls_id, {}).items():
                for mn in m_nodes:
                    mset.add((m_name, _count_sig_params(mn.signature)))
            if depth == 0:
                cnode = table.classes_by_id.get(cls_id)
                if cnode and cnode.file_id and cnode.file_id in bindings_by_file:
                    for emb in bindings_by_file[cnode.file_id].go_embedded_types.get(
                        cnode.qualified_name, []
                    ):
                        for ec in table.global_classes_by_lang_name.get(("go", emb), [])[:1]:
                            mset |= method_set(ec.id, depth=1)
            return mset

        emitted = 0
        for iface in go_interfaces:
            imset = method_set(iface.id)
            if not imset:
                continue  # Skip empty interface{} / any
            for st in go_structs:
                if emitted >= _MAX_STRUCTURAL_IMPL:
                    output.new_diagnostics.append(
                        DiagnosticRecord(
                            id=make_diagnostic_id(
                                ".",
                                "resolve",
                                "STRUCTURAL_IMPL_CAPPED",
                                "Capped Go structural implements",
                            ),
                            file_path=".",
                            stage="resolve",
                            severity="info",
                            reason_code="STRUCTURAL_IMPL_CAPPED",
                            message=f"Capped structural IMPLEMENTS at {_MAX_STRUCTURAL_IMPL} pairs",
                        )
                    )
                    return
                smset = method_set(st.id)
                if imset <= smset:
                    eid = make_edge_id(
                        st.id,
                        EdgeKind.IMPLEMENTS,
                        st.file_id,
                        st.start_line,
                        st.start_col,
                        iface.qualified_name,
                    )
                    output.new_edges.append(
                        EdgeRecord(
                            id=eid,
                            src=st.id,
                            dst=iface.id,
                            kind=EdgeKind.IMPLEMENTS,
                            status=EdgeStatus.RESOLVED,
                            provenance=f"{self.name}@{self.version}",
                            call_site=None,
                            target_name=iface.qualified_name,
                            candidates=(iface.id,),
                            method=ResolutionMethod.STRUCTURAL_METHOD_SET.value,
                            candidate_count=1,
                            provider=self.name,
                        )
                    )
                    output.resolutions.append(
                        EdgeResolutionRecord(
                            snapshot_id=graph.snapshot.id,
                            edge_id=eid,
                            provider=self.name,
                            dst=iface.id,
                            status=EdgeStatus.RESOLVED,
                            method=ResolutionMethod.STRUCTURAL_METHOD_SET.value,
                            reason=None,
                            candidate_count=1,
                            candidates=(iface.id,),
                            rank_info={"iface_methods": len(imset)},
                            confidence=Confidence.MEDIUM,
                        )
                    )
                    table.impl_parents.setdefault(st.id, []).append(iface.id)
                    table.impl_children.setdefault(iface.id, []).append(st.id)
                    emitted += 1

    def _emit_test_macro_nodes(
        self,
        graph: GraphIR,
        table: SymbolTable,
        bindings_by_file: dict[str, FileBindings],
        output: ProviderOutput,
    ) -> None:
        """Task E3: Synthesize FUNCTION nodes for C/C++ TEST/TEST_F/TEST_CASE macros."""
        for fid, fb in sorted(bindings_by_file.items()):
            frec = table.files_by_id.get(fid)
            mod = table.module_by_file_id.get(fid)
            if frec is None or mod is None or not fb.test_markers:
                continue
            for idx, tm in enumerate(fb.test_markers):
                qname = f"{mod.qualified_name}::{tm.name}"
                nid = make_node_id(frec.repo_rel_path, NodeKind.FUNCTION, qname, idx)
                if nid in table.nodes_by_id:
                    continue
                node = NodeRecord(
                    id=nid,
                    kind=NodeKind.FUNCTION,
                    raw_kind=tm.raw_kind,
                    name=tm.name,
                    qualified_name=qname,
                    language=frec.language,
                    file_id=fid,
                    start_line=tm.start_line,
                    start_col=tm.start_col,
                    end_line=tm.end_line,
                    end_col=tm.end_col,
                    start_byte=tm.start_byte,
                    end_byte=tm.end_byte,
                    signature=tm.name,
                    docstring=None,
                    visibility=Visibility.PUBLIC,
                    is_test=True,
                    content_hash=None,
                    tier=Tier.TIER_2,
                    extractor_name=self.name,
                    extractor_version=self.version,
                    ordinal=idx,
                )
                output.new_nodes.append(node)
                table.nodes_by_id[nid] = node
                table.funcs_by_id[nid] = node
                eid = make_edge_id(
                    mod.id,
                    EdgeKind.CONTAINS,
                    fid,
                    tm.start_line,
                    tm.start_col,
                    qname,
                    idx,
                )
                output.new_edges.append(
                    EdgeRecord(
                        id=eid,
                        src=mod.id,
                        dst=nid,
                        kind=EdgeKind.CONTAINS,
                        status=EdgeStatus.RESOLVED,
                        provenance=f"{self.name}@{self.version}",
                        call_site=SourceLocation(
                            fid,
                            tm.start_line,
                            tm.start_col,
                            tm.end_line,
                            tm.end_col,
                            tm.start_byte,
                            tm.end_byte,
                        ),
                        target_name=qname,
                        method=ResolutionMethod.QUALIFIED_NAME.value,
                        candidate_count=1,
                        provider=self.name,
                    )
                )

    def _emit_reference_edges(
        self,
        graph: GraphIR,
        table: SymbolTable,
        bindings_by_file: dict[str, FileBindings],
        resolved_imports_by_file: dict[str, dict[str, str]],
        options: ResolutionOptions,
        output: ProviderOutput,
    ) -> None:
        """Task E2: Emit REFERENCES edges for callbacks, decorators, and type annotations."""
        sid = graph.snapshot.id
        for fid, fb in sorted(bindings_by_file.items()):
            frec = table.files_by_id.get(fid)
            mod = table.module_by_file_id.get(fid)
            if frec is None or mod is None:
                continue
            emitted = 0
            for ref in fb.references:
                if emitted >= _MAX_REFS_PER_FILE:
                    break
                src_nodes = (
                    table.symbols_by_file_qname.get((fid, ref.scope_qname), [])
                    if ref.scope_qname
                    else []
                )
                src_node = src_nodes[0] if src_nodes else mod
                short = ref.target_name.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
                if is_builtin_symbol(frec.language, short):
                    continue
                # Resolve target locally, via imports, or unique global
                cands = table.top_level_by_module_id.get(mod.id, {}).get(short, [])
                method = ResolutionMethod.LOCAL_BINDING
                if not cands:
                    imp_map = resolved_imports_by_file.get(fid, {})
                    for imp in fb.import_bindings:
                        if imp.local_name == short:
                            tfid = imp_map.get(imp.module_specifier)
                            if tfid and tfid in table.module_by_file_id:
                                tmod = table.module_by_file_id[tfid]
                                cands = table.top_level_by_module_id.get(tmod.id, {}).get(short, [])
                                method = ResolutionMethod.IMPORT_BINDING
                                break
                if not cands and options.fallback_name_match != "off":
                    cands = table.global_by_lang_name.get((frec.language, short), [])
                    method = ResolutionMethod.GLOBAL_UNIQUE_NAME
                if not cands:
                    continue

                dst_id = cands[0].id if len(cands) == 1 else None
                status = EdgeStatus.RESOLVED if len(cands) == 1 else EdgeStatus.AMBIGUOUS
                loc = SourceLocation(
                    fid,
                    ref.start_line,
                    ref.start_col,
                    ref.end_line,
                    ref.end_col,
                    ref.start_byte,
                    ref.end_byte,
                )
                eid = make_edge_id(
                    src_node.id,
                    EdgeKind.REFERENCES,
                    fid,
                    ref.start_line,
                    ref.start_col,
                    ref.target_name,
                )
                cand_ids = tuple(c.id for c in cands[:_MAX_AMBIGUOUS])
                output.new_edges.append(
                    EdgeRecord(
                        id=eid,
                        src=src_node.id,
                        dst=dst_id,
                        kind=EdgeKind.REFERENCES,
                        status=status,
                        provenance=f"{self.name}@{self.version}",
                        call_site=loc,
                        target_name=ref.target_name,
                        candidates=cand_ids,
                        method=method.value,
                        candidate_count=len(cands),
                        provider=self.name,
                    )
                )
                output.resolutions.append(
                    EdgeResolutionRecord(
                        snapshot_id=sid,
                        edge_id=eid,
                        provider=self.name,
                        dst=dst_id,
                        status=status,
                        method=method.value,
                        reason=None,
                        candidate_count=len(cands),
                        candidates=cand_ids,
                        rank_info={"ref_kind": ref.ref_kind},
                        confidence=METHOD_CONFIDENCE_MAP[method],
                    )
                )
                emitted += 1

    def _emit_test_edges(
        self,
        graph: GraphIR,
        table: SymbolTable,
        bindings_by_file: dict[str, FileBindings],
        resolved_imports_by_file: dict[str, dict[str, str]],
        output: ProviderOutput,
    ) -> None:
        """Task E3: Static TESTS edges (test_fn -> non-test prod symbol; never test->test)."""
        sid = graph.snapshot.id
        res_by_edge = {r.edge_id: r for r in output.resolutions}

        def _is_test_fn(n: NodeRecord) -> bool:
            return bool(
                n.is_test
                or (
                    n.file_id
                    and n.file_id in bindings_by_file
                    and n.start_line
                    and n.start_line in bindings_by_file[n.file_id].annotated_test_lines
                )
            )

        test_macros_by_file: dict[str, list[NodeRecord]] = {}
        for fn in table.funcs_by_id.values():
            if fn.raw_kind == "test_macro" and fn.file_id:
                test_macros_by_file.setdefault(fn.file_id, []).append(fn)

        seen_pairs: set[tuple[str, str]] = set()

        def emit(
            src_fn: NodeRecord, dst_node: NodeRecord, method: ResolutionMethod, conf: Confidence
        ) -> None:
            if dst_node.is_test or (
                dst_node.file_id and table.files_by_id[dst_node.file_id].is_test
            ):
                return
            pair = (src_fn.id, dst_node.id)
            if pair in seen_pairs:
                return
            seen_pairs.add(pair)
            eid = make_edge_id(
                src_fn.id,
                EdgeKind.TESTS,
                src_fn.file_id,
                src_fn.start_line,
                src_fn.start_col,
                dst_node.qualified_name,
            )
            output.new_edges.append(
                EdgeRecord(
                    id=eid,
                    src=src_fn.id,
                    dst=dst_node.id,
                    kind=EdgeKind.TESTS,
                    status=EdgeStatus.RESOLVED,
                    provenance=f"{self.name}@{self.version}",
                    call_site=None,
                    target_name=dst_node.qualified_name,
                    candidates=(dst_node.id,),
                    method=method.value,
                    candidate_count=1,
                    provider=self.name,
                )
            )
            output.resolutions.append(
                EdgeResolutionRecord(
                    snapshot_id=sid,
                    edge_id=eid,
                    provider=self.name,
                    dst=dst_node.id,
                    status=EdgeStatus.RESOLVED,
                    method=method.value,
                    reason=None,
                    candidate_count=1,
                    candidates=(dst_node.id,),
                    rank_info={},
                    confidence=conf,
                )
            )

        # 1. tests_by_call: resolved call from a test function (or test_macro span) -> prod symbol
        for edge in graph.edges:
            if edge.kind != EdgeKind.CALLS:
                continue
            src_fn = table.funcs_by_id.get(edge.src)
            if src_fn is None or not _is_test_fn(src_fn):
                # Attribute module-level calls occurring inside C/C++ TEST(...) spans
                src_fn = None
                if edge.call_site is not None and edge.call_site.file_id in test_macros_by_file:
                    cbyte = edge.call_site.start_byte
                    for tm in test_macros_by_file[edge.call_site.file_id]:
                        if (
                            tm.start_byte is not None
                            and tm.end_byte is not None
                            and tm.start_byte <= cbyte <= tm.end_byte
                        ):
                            src_fn = tm
                            break
                if src_fn is None:
                    continue
            r = res_by_edge.get(edge.id)
            if r is not None and r.status == EdgeStatus.RESOLVED and r.dst is not None:
                dst_n = table.nodes_by_id.get(r.dst)
                if dst_n is not None and dst_n.kind in (NodeKind.FUNCTION, NodeKind.CLASS):
                    emit(src_fn, dst_n, ResolutionMethod.TESTS_BY_CALL, Confidence.HIGH)

        # 2. tests_by_import & tests_by_name for test files
        prod_by_stem: dict[str, list[NodeRecord]] = {}
        for f in graph.files:
            if not f.is_test:
                stem = posixpath.splitext(posixpath.basename(f.repo_rel_path))[0].lower()
                mod = table.module_by_file_id.get(f.id)
                if mod is not None:
                    prod_by_stem.setdefault(stem, []).append(mod)

        for f in graph.files:
            if not f.is_test:
                continue
            mod = table.module_by_file_id.get(f.id)
            if mod is None:
                continue
            test_fns = [
                n for n in table.funcs_by_id.values() if n.file_id == f.id and _is_test_fn(n)
            ]
            if not test_fns:
                continue

            # tests_by_import
            for _spec, tgt_fid in resolved_imports_by_file.get(f.id, {}).items():
                tgt_mod = table.module_by_file_id.get(tgt_fid)
                if tgt_mod is not None and not table.files_by_id[tgt_fid].is_test:
                    for tf in test_fns[:20]:
                        emit(tf, tgt_mod, ResolutionMethod.TESTS_BY_IMPORT, Confidence.MEDIUM)

            # tests_by_name (test_foo.py <-> foo.py, foo_test.go <-> foo.go, FooTest.java)
            base = posixpath.splitext(posixpath.basename(f.repo_rel_path))[0].lower()
            clean_stem = (
                base.removeprefix("test_")
                .removesuffix("_test")
                .removesuffix(".test")
                .removesuffix(".spec")
                .removesuffix("tests")
                .removesuffix("test")
            )
            for tgt_mod in prod_by_stem.get(clean_stem, []):
                for tf in test_fns[:20]:
                    emit(tf, tgt_mod, ResolutionMethod.TESTS_BY_NAME, Confidence.LOW)


def _propagate_return_types(
    bindings_by_file: dict[str, FileBindings],
    table: SymbolTable,
) -> None:
    """Propagate declared return types one hop into `x = makeFoo()` assignments."""
    # Build repo-wide return type map by (lang, short_func_name) -> tuple of return types
    repo_ret: dict[tuple[str, str], tuple[str, ...]] = {}
    for fb in bindings_by_file.values():
        for fq, rtypes in fb.func_return_types.items():
            short = fq.rsplit(".", 1)[-1].split("(")[0]
            if rtypes:
                repo_ret[(fb.language, short)] = rtypes

    for fb in bindings_by_file.values():
        for (scope, vname), callee in fb.var_call_assigns.items():
            if (scope, vname) in fb.var_types:
                continue
            short = callee.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
            found = False
            for fq, rtypes in fb.func_return_types.items():
                if fq.rsplit(".", 1)[-1].split("(")[0] == short and rtypes:
                    fb.var_types[(scope, vname)] = rtypes
                    found = True
                    break
            if not found and (fb.language, short) in repo_ret:
                fb.var_types[(scope, vname)] = repo_ret[(fb.language, short)]
                found = True
            if not found:
                if fb.language == "go" and short.startswith("New") and len(short) > 3:
                    cand_cls = short[3:]
                    if table.global_classes_by_lang_name.get(("go", cand_cls)):
                        fb.var_types[(scope, vname)] = (cand_cls,)
                        found = True
                if not found and table.global_classes_by_lang_name.get((fb.language, short)):
                    fb.var_types[(scope, vname)] = (short,)


def _resolve_ts_alias(spec: str, proj_cfg: ProjectConfigs, all_paths: set[str]) -> str | None:
    for pkg_name, entry in proj_cfg.workspace_packages.items():
        if spec == pkg_name:
            return entry
        if spec.startswith(pkg_name + "/"):
            sub = spec[len(pkg_name) + 1 :]
            base = posixpath.dirname(entry)
            for ext in ("", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.js"):
                cand = posixpath.normpath(posixpath.join(base, sub + ext))
                if cand in all_paths:
                    return cand

    for pat, targets in proj_cfg.tsconfig.paths.items():
        if "*" in pat:
            prefix, suffix = pat.split("*", 1)
            if spec.startswith(prefix) and spec.endswith(suffix):
                mid = spec[len(prefix) : len(spec) - len(suffix) if suffix else len(spec)]
                for tgt in targets:
                    mapped = tgt.replace("*", mid)
                    hit = _match_ts_base_path(mapped, proj_cfg.tsconfig.base_url, all_paths)
                    if hit:
                        return hit
        elif spec == pat:
            for tgt in targets:
                hit = _match_ts_base_path(tgt, proj_cfg.tsconfig.base_url, all_paths)
                if hit:
                    return hit

    if proj_cfg.tsconfig.base_url:
        hit = _match_ts_base_path(spec, proj_cfg.tsconfig.base_url, all_paths)
        if hit:
            return hit
    return None


def _match_ts_base_path(rel: str, base_url: str, all_paths: set[str]) -> str | None:
    joined = (
        posixpath.normpath(posixpath.join(base_url, rel)) if base_url else posixpath.normpath(rel)
    )
    for ext in ("", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.tsx", "/index.js"):
        cand = f"{joined}{ext}"
        if cand in all_paths:
            return cand
    return None


def _module_for_path(repo_rel_path: str, table: SymbolTable) -> NodeRecord | None:
    frec = table.files_by_path.get(repo_rel_path)
    if frec is None:
        return None
    return table.module_by_file_id.get(frec.id)


def _resolve_symbol_list(
    hits: list[NodeRecord],
    lang: str,
    call_arity: int | None,
    table: SymbolTable,
    method: ResolutionMethod,
) -> tuple[str | None, EdgeStatus, ResolutionMethod, str | None, tuple[str, ...]] | None:
    if not hits:
        return None
    filtered = _filter_by_arity(hits, call_arity)
    if not filtered:
        return None
    if len(filtered) == 1:
        node = filtered[0]
        if node.kind == NodeKind.CLASS:
            tgt = _maybe_python_init(node, table) if lang == "python" else node
            return (tgt.id, EdgeStatus.RESOLVED, ResolutionMethod.CONSTRUCTOR, None, (tgt.id,))
        return (node.id, EdgeStatus.RESOLVED, method, None, (node.id,))
    return (
        None,
        EdgeStatus.AMBIGUOUS,
        method,
        None,
        tuple(h.id for h in filtered[:_MAX_AMBIGUOUS]),
    )


def _maybe_python_init(node: NodeRecord, table: SymbolTable) -> NodeRecord:
    if node.kind == NodeKind.CLASS and node.language == "python":
        inits = table.members_by_class_id.get(node.id, {}).get("__init__", [])
        if len(inits) == 1:
            return inits[0]
    return node


def _follow_reexport(
    symbol_name: str,
    file_id: str,
    table: SymbolTable,
    resolved_imports_by_file: dict[str, dict[str, str]],
) -> list[NodeRecord]:
    """Resolve explicit Python package re-exports one hop without guessing names."""
    frec = table.files_by_id.get(file_id)
    if frec is None or frec.language != "python" or not frec.repo_rel_path.endswith("__init__.py"):
        return []
    bindings = table.file_bindings.get(file_id)
    if bindings is None:
        return []
    hits: dict[str, NodeRecord] = {}
    for binding in bindings.import_bindings:
        if binding.local_name != symbol_name:
            continue
        target_id = resolved_imports_by_file.get(file_id, {}).get(binding.module_specifier)
        module = table.module_by_file_id.get(target_id or "")
        if module is None:
            continue
        name = binding.imported_symbol or symbol_name
        for node in table.top_level_by_module_id.get(module.id, {}).get(name, []):
            hits[node.id] = node
    return list(hits.values())


def _filter_by_arity(nodes: list[NodeRecord], arity: int | None) -> list[NodeRecord]:
    if arity is None or len(nodes) <= 1:
        return nodes
    matched = [n for n in nodes if _count_sig_params(n.signature) == arity]
    return matched if matched else nodes


def _count_sig_params(sig: str | None) -> int:
    if not sig or "(" not in sig or ")" not in sig:
        return 0
    inner = sig.split("(", 1)[1].rsplit(")", 1)[0].strip()
    if not inner or inner == "void":
        return 0
    # Split top-level commas ignoring nested <> or ()
    depth = 0
    count = 1
    for ch in inner:
        if ch in "(<[{":
            depth += 1
        elif ch in ")>]}":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            count += 1
    return count


def _infer_call_arity(
    edge: EdgeRecord,
    file_id: str | None,
    raw_bytes_by_file: dict[str, bytes],
) -> int | None:
    if edge.call_site is None or file_id is None:
        return None
    raw = raw_bytes_by_file.get(file_id)
    if raw is None:
        return None
    snippet = raw[edge.call_site.start_byte : edge.call_site.end_byte].decode(
        "utf-8", errors="replace"
    )
    if "(" not in snippet or ")" not in snippet:
        return None
    inner = snippet.split("(", 1)[1].rsplit(")", 1)[0].strip()
    if not inner:
        return 0
    depth = 0
    count = 1
    for ch in inner:
        if ch in "(<[{":
            depth += 1
        elif ch in ")>]}":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            count += 1
    return count


def _is_external_import_name(
    name: str,
    lang: str,
    file_id: str | None,
    fb: FileBindings,
    resolved_imports_by_file: dict[str, dict[str, str]],
    go_pkg_imports_by_file: dict[str, dict[str, str]] | None = None,
) -> bool:
    if file_id is None:
        return False
    imp_map = resolved_imports_by_file.get(file_id, {})
    go_map = go_pkg_imports_by_file.get(file_id, {}) if go_pkg_imports_by_file else {}
    for imp in fb.import_bindings:
        if (
            imp.local_name == name
            and imp.module_specifier not in imp_map
            and imp.module_specifier not in go_map
        ):
            return True
    _ = lang
    return False


def _bound_spec(local_name: str, fb: FileBindings) -> str:
    for imp in fb.import_bindings:
        if imp.local_name == local_name:
            return imp.module_specifier
    return ""


def _is_go_receiver_var(recv: str, scope_qname: str, fb: FileBindings | None) -> bool:
    if fb is None or ".(" not in scope_qname:
        return False
    return (scope_qname, recv) in fb.var_types
