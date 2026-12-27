"""Language-agnostic symbol table, MRO (C3 / DFS), and CHA subtype index."""

from __future__ import annotations

import posixpath
from collections import deque

from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import EdgeRecord, FileRecord, GraphIR, NodeRecord
from repolens.resolve.bindings import FileBindings


class SymbolTable:
    """In-memory index over GraphIR nodes, containment, inheritance, and MRO/CHA."""

    def __init__(self, graph: GraphIR) -> None:
        self.graph = graph
        self.file_bindings: dict[str, FileBindings] = {}
        self.files_by_id: dict[str, FileRecord] = {f.id: f for f in graph.files}
        self.files_by_path: dict[str, FileRecord] = {f.repo_rel_path: f for f in graph.files}
        self.nodes_by_id: dict[str, NodeRecord] = {n.id: n for n in graph.nodes}

        self.module_by_file_id: dict[str, NodeRecord] = {}
        self.module_by_qname: dict[str, NodeRecord] = {}
        self.classes_by_id: dict[str, NodeRecord] = {}
        self.funcs_by_id: dict[str, NodeRecord] = {}
        self.external_by_key: dict[tuple[str, str], NodeRecord] = {}

        # Lookup indexes
        self.symbols_by_file_qname: dict[tuple[str, str], list[NodeRecord]] = {}
        self.symbols_by_qname: dict[str, list[NodeRecord]] = {}
        self.global_funcs_by_lang_name: dict[tuple[str, str], list[NodeRecord]] = {}
        self.global_classes_by_lang_name: dict[tuple[str, str], list[NodeRecord]] = {}
        self.global_by_lang_name: dict[tuple[str, str], list[NodeRecord]] = {}

        # Containment & hierarchy maps
        self.parent_of: dict[str, str] = {}
        self.children_by_parent_id: dict[str, list[NodeRecord]] = {}
        self.members_by_class_id: dict[str, dict[str, list[NodeRecord]]] = {}
        self.top_level_by_module_id: dict[str, dict[str, list[NodeRecord]]] = {}
        self.java_package_classes: dict[str, dict[str, list[NodeRecord]]] = {}
        self.go_pkg_funcs: dict[str, dict[str, list[NodeRecord]]] = {}
        self.go_pkg_classes: dict[str, dict[str, list[NodeRecord]]] = {}

        # Inheritance graph
        self.direct_parents: dict[str, list[str]] = {}
        self.direct_children: dict[str, list[str]] = {}
        self.impl_parents: dict[str, list[str]] = {}
        self.impl_children: dict[str, list[str]] = {}

        self._build()

    def _build(self) -> None:
        for n in sorted(self.graph.nodes, key=lambda x: x.id):
            if n.kind == NodeKind.MODULE and n.file_id is not None:
                self.module_by_file_id[n.file_id] = n
                self.module_by_qname[n.qualified_name] = n
            elif n.kind == NodeKind.CLASS:
                self.classes_by_id[n.id] = n
                self.global_classes_by_lang_name.setdefault((n.language, n.name), []).append(n)
                self.global_by_lang_name.setdefault((n.language, n.name), []).append(n)
                if n.language == "java" and "." in n.qualified_name:
                    pkg = n.qualified_name.rsplit(".", 1)[0]
                    self.java_package_classes.setdefault(pkg, {}).setdefault(n.name, []).append(n)
                if n.language == "go" and n.file_id in self.files_by_id:
                    pkg_dir = posixpath.dirname(self.files_by_id[n.file_id].repo_rel_path)
                    self.go_pkg_classes.setdefault(pkg_dir, {}).setdefault(n.name, []).append(n)
            elif n.kind == NodeKind.FUNCTION:
                self.funcs_by_id[n.id] = n
                self.global_funcs_by_lang_name.setdefault((n.language, n.name), []).append(n)
                self.global_by_lang_name.setdefault((n.language, n.name), []).append(n)
                if n.language == "go" and n.file_id in self.files_by_id:
                    pkg_dir = posixpath.dirname(self.files_by_id[n.file_id].repo_rel_path)
                    self.go_pkg_funcs.setdefault(pkg_dir, {}).setdefault(n.name, []).append(n)
            elif n.kind == NodeKind.EXTERNAL:
                self.external_by_key[(n.language, n.qualified_name)] = n

            if n.kind in (NodeKind.CLASS, NodeKind.FUNCTION, NodeKind.MODULE):
                if n.file_id is not None:
                    self.symbols_by_file_qname.setdefault((n.file_id, n.qualified_name), []).append(
                        n
                    )
                self.symbols_by_qname.setdefault(n.qualified_name, []).append(n)

        for e in sorted(self.graph.edges, key=lambda x: x.id):
            if e.kind == EdgeKind.CONTAINS and e.dst is not None and e.dst in self.nodes_by_id:
                child = self.nodes_by_id[e.dst]
                self.parent_of[e.dst] = e.src
                self.children_by_parent_id.setdefault(e.src, []).append(child)
                src_node = self.nodes_by_id.get(e.src)
                if src_node is not None and child.kind in (NodeKind.CLASS, NodeKind.FUNCTION):
                    if src_node.kind == NodeKind.CLASS:
                        self.members_by_class_id.setdefault(src_node.id, {}).setdefault(
                            child.name, []
                        ).append(child)
                    elif src_node.kind == NodeKind.MODULE:
                        self.top_level_by_module_id.setdefault(src_node.id, {}).setdefault(
                            child.name, []
                        ).append(child)
            elif (
                e.kind == EdgeKind.INHERITS
                and e.dst is not None
                and e.status == EdgeStatus.RESOLVED
            ):
                self.direct_parents.setdefault(e.src, []).append(e.dst)
                self.direct_children.setdefault(e.dst, []).append(e.src)
            elif (
                e.kind == EdgeKind.IMPLEMENTS
                and e.dst is not None
                and e.status == EdgeStatus.RESOLVED
            ):
                self.impl_parents.setdefault(e.src, []).append(e.dst)
                self.impl_children.setdefault(e.dst, []).append(e.src)

        # Keep deterministic source-position ordering in buckets
        for mapping in (
            self.members_by_class_id.values(),
            self.top_level_by_module_id.values(),
        ):
            for bucket in mapping:
                for lst in bucket.values():
                    lst.sort(key=lambda n: (n.start_line or 0, n.start_col or 0, n.id))

    def enclosing_class(self, node_id: str) -> NodeRecord | None:
        """Walk containment parents to find nearest enclosing CLASS node."""
        curr = node_id
        visited: set[str] = set()
        while curr in self.parent_of and curr not in visited:
            visited.add(curr)
            pid = self.parent_of[curr]
            pnode = self.nodes_by_id.get(pid)
            if pnode is None:
                return None
            if pnode.kind == NodeKind.CLASS:
                return pnode
            curr = pid
        return None

    def compute_mro(self, class_id: str) -> list[str]:
        """Compute deterministic MRO (C3 for Python, cycle-safe declaration-order DFS else)."""
        cls_node = self.classes_by_id.get(class_id)
        if cls_node is None:
            return [class_id]
        if cls_node.language == "python":
            c3 = self._c3_mro(class_id, set())
            if c3 is not None:
                return c3
        return self._dfs_mro(class_id)

    def _c3_mro(self, class_id: str, visiting: set[str]) -> list[str] | None:
        if class_id in visiting:
            return None
        parents = self.direct_parents.get(class_id, [])
        if not parents:
            return [class_id]
        next_vis = visiting | {class_id}
        parent_mros: list[list[str]] = []
        for p in parents:
            pm = self._c3_mro(p, next_vis)
            if pm is None:
                return None
            parent_mros.append(pm)
        seqs = [*parent_mros, list(parents)]
        merged: list[str] = [class_id]
        while True:
            non_empty = [s for s in seqs if s]
            if not non_empty:
                return merged
            cand: str | None = None
            for s in non_empty:
                head = s[0]
                if not any(head in other[1:] for other in non_empty):
                    cand = head
                    break
            if cand is None:
                return None
            merged.append(cand)
            for s in seqs:
                if s and s[0] == cand:
                    s.pop(0)

    def _dfs_mro(self, class_id: str) -> list[str]:
        order: list[str] = []
        seen: set[str] = set()

        def visit(cid: str) -> None:
            if cid in seen:
                return
            seen.add(cid)
            order.append(cid)
            for p in self.direct_parents.get(cid, []):
                visit(p)
            for p in self.impl_parents.get(cid, []):
                visit(p)

        visit(class_id)
        return order

    def get_subtypes(self, class_id: str) -> list[str]:
        """Return deterministic list of all transitive subclasses / implementers (CHA)."""
        subtypes: list[str] = []
        seen: set[str] = {class_id}
        q: deque[str] = deque([class_id])
        while q:
            curr = q.popleft()
            next_ids = sorted(
                set(self.direct_children.get(curr, [])) | set(self.impl_children.get(curr, []))
            )
            for ch in next_ids:
                if ch not in seen:
                    seen.add(ch)
                    subtypes.append(ch)
                    q.append(ch)
        return subtypes

    def lookup_member(
        self,
        class_id: str,
        member_name: str,
        *,
        include_inherited: bool = True,
    ) -> tuple[list[NodeRecord], bool]:
        """Lookup member(s) on class_id (and MRO if include_inherited).

        Returns (matching_nodes, is_inherited).
        """
        direct = self.members_by_class_id.get(class_id, {}).get(member_name, [])
        if direct:
            return (direct, False)
        if not include_inherited:
            return ([], False)
        for base_id in self.compute_mro(class_id)[1:]:
            hits = self.members_by_class_id.get(base_id, {}).get(member_name, [])
            if hits:
                return (hits, True)
        return ([], False)

    def lookup_cha_methods(self, class_id: str, member_name: str) -> list[NodeRecord]:
        """Lookup class method plus all overriding/implementing subtype methods (CHA)."""
        hits: list[NodeRecord] = []
        seen_ids: set[str] = set()
        direct = self.members_by_class_id.get(class_id, {}).get(member_name, [])
        for n in direct:
            if n.id not in seen_ids:
                seen_ids.add(n.id)
                hits.append(n)
        for sub_id in self.get_subtypes(class_id):
            for n in self.members_by_class_id.get(sub_id, {}).get(member_name, []):
                if n.id not in seen_ids:
                    seen_ids.add(n.id)
                    hits.append(n)
        return hits

    def lookup_python_module_from_import(self, spec: str) -> NodeRecord | None:
        """Resolve dotted Python module name to a MODULE node if present in repo."""
        if spec in self.module_by_qname:
            return self.module_by_qname[spec]
        # Try stripping 'src.' if indexed without src prefix
        if spec.startswith("src.") and spec[4:] in self.module_by_qname:
            return self.module_by_qname[spec[4:]]
        return None


def update_inheritance_edge(
    edge: EdgeRecord,
    table: SymbolTable,
) -> tuple[str | None, str, tuple[str, ...]]:
    """Helper to re-evaluate INHERITS/IMPLEMENTS target against SymbolTable."""
    if edge.dst is not None:
        return (edge.dst, "resolved", ())
    t = (edge.target_name or "").strip()
    if not t:
        return (None, "unresolved", ())
    src_node = table.nodes_by_id.get(edge.src)
    lang = src_node.language if src_node else ""
    short = t.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
    cands = table.global_classes_by_lang_name.get((lang, short), [])
    if len(cands) == 1:
        return (cands[0].id, "resolved", ())
    if len(cands) > 1:
        return (None, "ambiguous", tuple(c.id for c in cands[:10]))
    return (None, "unresolved", ())
