"""Component-level GraphDiff and Stale Documentation Scanner.

Adapted from CodeWiki (`graph_diff.py`, `change_report.py`, `stale_scan.py`,
`reference_index.py` — MIT License, Copyright (c) 2025 FSoft-AI4Code).
Compares the immutable indexed GraphIR snapshot against live workspace files on
disk to identify changed symbols (signature vs body), k-hop reverse impact, and
exact generated documentation pages that reference modified components.
"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from repolens.comprehend.wiki import (
    _discover_modules,
    _module_slug_map,
    compute_module_topo_order,
    is_noise_path,
)
from repolens.graph.enums import NodeKind
from repolens.graph.ir import GraphIR, NodeRecord
from repolens.learn.impact import _file_dependency_maps, check_workspace_staleness

_IDENT_DEF_RE = re.compile(
    r"^\s*(?:async\s+def|def|class|function|export\s+(?:async\s+)?function|func|fn)\s+([A-Za-z_][A-Za-z0-9_]*)\s*([(\{<][^:\n{]*)",
    re.MULTILINE,
)


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def _extract_live_signatures(source_text: str) -> dict[str, tuple[str, int]]:
    """Lightweight deterministic header scanner for comparing signatures/lines on disk."""
    sigs: dict[str, tuple[str, int]] = {}
    lines = source_text.splitlines()
    for idx, ln in enumerate(lines, start=1):
        m = _IDENT_DEF_RE.match(ln)
        if m:
            sigs[m.group(1)] = (_normalize_text(ln), idx)
    return sigs


def extract_doc_references(
    md_text: str,
    known_files: set[str],
    known_symbol_names: set[str],
) -> dict[str, list[str]]:
    """Extract backticked symbols and file paths referenced by a documentation page."""
    backticks = {m.group(1).strip() for m in re.finditer(r"`([^`\n]{2,140})`", md_text)}
    ref_files = sorted(t for t in backticks if t in known_files)
    ref_syms = sorted(t for t in backticks if t in known_symbol_names)
    return {"files": ref_files, "symbols": ref_syms}


def analyze_workspace_diff_and_stale_docs(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
    max_hops: int = 3,
    exclude_noise: bool = True,
) -> dict[str, Any]:
    """Compute component/file diff since indexing and map stale Wiki documentation pages."""
    staleness = check_workspace_staleness(graph, root_dir=root_dir)
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)

    nodes_by_file: dict[str, list[NodeRecord]] = defaultdict(list)
    for n in graph.nodes:
        if n.kind in (NodeKind.FUNCTION, NodeKind.CLASS) and n.file_id:
            nodes_by_file[n.file_id].append(n)

    _, rev_all, _, _, _, tests_by_file = _file_dependency_maps(graph)

    component_changes: list[dict[str, Any]] = []
    changed_files_set = set(staleness.get("modified_files", [])) | set(staleness.get("missing_files", []))

    for f in sorted(graph.files, key=lambda x: x.repo_rel_path):
        if f.repo_rel_path not in changed_files_set:
            continue
        if exclude_noise and is_noise_path(f.repo_rel_path):
            continue
        live_sigs: dict[str, tuple[str, int]] = {}
        disk_missing = f.repo_rel_path in set(staleness.get("missing_files", []))
        if not disk_missing and base is not None:
            fp = base if graph.snapshot.input_kind == "single_file" else base / f.repo_rel_path
            if fp.is_file():
                raw = fp.read_text(encoding="utf-8", errors="replace")
                live_sigs = _extract_live_signatures(raw)

        old_nodes = nodes_by_file.get(f.id, [])
        old_names = {n.name: n for n in old_nodes if n.name}

        if disk_missing:
            for n in old_nodes:
                component_changes.append(
                    {
                        "file": f.repo_rel_path,
                        "symbol": n.qualified_name,
                        "change_class": "deleted",
                        "detail": "File removed or missing from disk.",
                    }
                )
            continue

        for name, n in sorted(old_names.items()):
            if name not in live_sigs:
                component_changes.append(
                    {
                        "file": f.repo_rel_path,
                        "symbol": n.qualified_name,
                        "change_class": "deleted_or_renamed",
                        "detail": f"Indexed symbol `{name}` no longer found at line {n.start_line}.",
                    }
                )
            else:
                live_line, live_ln = live_sigs[name]
                old_sig = _normalize_text(n.signature or "")
                sig_changed = bool(old_sig and old_sig not in live_line and name in live_line)
                component_changes.append(
                    {
                        "file": f.repo_rel_path,
                        "symbol": n.qualified_name,
                        "change_class": "interface" if sig_changed else "body",
                        "detail": (
                            f"Signature or header modified near L{live_ln}."
                            if sig_changed
                            else f"File modified; verify implementation around L{live_ln}."
                        ),
                    }
                )

        for name, (live_line, live_ln) in sorted(live_sigs.items()):
            if name not in old_names:
                component_changes.append(
                    {
                        "file": f.repo_rel_path,
                        "symbol": f"{f.repo_rel_path}::{name}",
                        "change_class": "added",
                        "detail": f"New definition `{name}` detected at L{live_ln}: {live_line[:80]}",
                    }
                )

    # Propagate k-hop reverse file impact & tests
    impacted_files: set[str] = set()
    covering_tests: set[str] = set()
    q: deque[tuple[str, int]] = deque((fp, 0) for fp in sorted(changed_files_set))
    visited = set(changed_files_set)
    while q:
        cur, d = q.popleft()
        covering_tests.update(tests_by_file.get(cur, set()))
        if d >= max_hops:
            continue
        for nb in sorted(rev_all.get(cur, set())):
            impacted_files.add(nb)
            if nb not in visited:
                visited.add(nb)
                q.append((nb, d + 1))

    # Fast O(V+E) reference scan across modules to flag stale documentation pages (CodeWiki stale_scan pattern)
    modules = _discover_modules(graph, exclude_noise=exclude_noise)
    module_pages = _module_slug_map(modules)
    _, deps_out, _ = compute_module_topo_order(graph, modules)

    syms_by_file_id: dict[str, set[str]] = defaultdict(set)
    for n in graph.nodes:
        if n.kind in (NodeKind.FUNCTION, NodeKind.CLASS) and n.file_id and n.name:
            syms_by_file_id[n.file_id].add(n.name)

    stale_pages: list[dict[str, Any]] = []
    changed_sym_short = {c["symbol"].split(".")[-1].split("::")[-1] for c in component_changes}
    affected_files_all = changed_files_set | impacted_files

    added_files = [
        fp
        for fp in staleness.get("added_files", [])
        if not (exclude_noise and is_noise_path(fp))
    ]
    non_noise_changed = [fp for fp in sorted(changed_files_set) if not (exclude_noise and is_noise_path(fp))]

    if non_noise_changed or added_files:
        stale_pages.append(
            {
                "page": "overview.md",
                "module": "__overview__",
                "reason": (
                    f"{len(non_noise_changed)} modified/missing and {len(added_files)} added file(s) on disk"
                ),
                "matched_files": (non_noise_changed or added_files)[:10],
                "matched_symbols": sorted(changed_sym_short)[:10],
            }
        )

    changed_mods = {
        mod
        for mod, flist in modules.items()
        if any(f.repo_rel_path in changed_files_set for f in flist)
    }

    for mod, flist in modules.items():
        page = module_pages[mod]
        mod_files = {f.repo_rel_path for f in flist}
        direct_mod_hits = sorted(mod_files & changed_files_set)
        upstream_hits = sorted(mod_files & impacted_files)
        dep_mod_hits = sorted(deps_out.get(mod, set()) & changed_mods)
        mod_syms: set[str] = set()
        for f in flist:
            mod_syms.update(syms_by_file_id.get(f.id, set()))
        sym_hits = sorted(mod_syms & changed_sym_short)
        if direct_mod_hits or upstream_hits or dep_mod_hits or sym_hits:
            stale_pages.append(
                {
                    "page": page,
                    "module": mod,
                    "reason": (
                        f"{len(direct_mod_hits)} modified file(s) inside module"
                        if direct_mod_hits
                        else (
                            f"Upstream dependency change ({len(upstream_hits)} file(s))"
                            if upstream_hits
                            else f"Depends on modified module(s): {', '.join(dep_mod_hits[:3])}"
                        )
                    ),
                    "matched_files": (direct_mod_hits or upstream_hits)[:10],
                    "matched_symbols": sym_hits[:10],
                }
            )
    counts: dict[str, int] = defaultdict(int)
    for ch in component_changes:
        counts[ch["change_class"]] += 1

    return {
        "stale": staleness.get("stale", False),
        "modified_files": sorted(p for p in staleness.get("modified_files", []) if not (exclude_noise and is_noise_path(p))),
        "missing_files": sorted(p for p in staleness.get("missing_files", []) if not (exclude_noise and is_noise_path(p))),
        "added_files": sorted(added_files),
        "component_counts": dict(counts),
        "component_changes": component_changes[:120],
        "impacted_files": sorted(p for p in impacted_files if p not in changed_files_set)[:80],
        "covering_tests": sorted(covering_tests)[:40],
        "stale_pages": stale_pages,
        "hash_digest": hashlib.sha256("|".join(sorted(affected_files_all)).encode("utf-8")).hexdigest()[:12],
    }
