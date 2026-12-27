"""Deterministic Fragile Files, Blast-Radius, Git Diff Impact & Workspace Staleness Engine.

Combines concepts from:
- local-ai-generate-docs (`analyse-dependencies.ts`, `analyse-git-difference.ts`): fragile
  files with highest reverse dependants and git diff architectural impact.
- CodeWiki (`graph_diff.py`, `change_report.py`): k-hop reverse dependency propagation.
- LocalRAG-Pro (`spawn_folder_watcher`): on-disk workspace change/staleness detection.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path
from typing import Any

from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import FileRecord, GraphIR, NodeRecord

_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def _file_dependency_maps(
    graph: GraphIR,
) -> tuple[
    dict[str, FileRecord],
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
]:
    """Build deterministic file-level reverse/forward import, call, and test maps."""
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    rev_all: dict[str, set[str]] = defaultdict(set)
    fwd_all: dict[str, set[str]] = defaultdict(set)
    rev_importers: dict[str, set[str]] = defaultdict(set)
    rev_callers: dict[str, set[str]] = defaultdict(set)
    tests_by_file: dict[str, set[str]] = defaultdict(set)

    for e in sorted(graph.edges, key=lambda x: x.id):
        if not e.dst or e.status != EdgeStatus.RESOLVED:
            continue
        sn = nodes_by_id.get(e.src)
        dn = nodes_by_id.get(e.dst)
        if not sn or not dn or not sn.file_id or not dn.file_id or sn.file_id == dn.file_id:
            continue
        sf = files_by_id.get(sn.file_id)
        df = files_by_id.get(dn.file_id)
        if not sf or not df:
            continue
        sp, dp = sf.repo_rel_path, df.repo_rel_path
        if e.kind == EdgeKind.TESTS:
            tests_by_file[dp].add(sp)
            continue
        if e.kind in (EdgeKind.IMPORTS, EdgeKind.CALLS, EdgeKind.INHERITS, EdgeKind.IMPLEMENTS, EdgeKind.REFERENCES):
            rev_all[dp].add(sp)
            fwd_all[sp].add(dp)
            if e.kind == EdgeKind.IMPORTS:
                rev_importers[dp].add(sp)
            elif e.kind == EdgeKind.CALLS:
                rev_callers[dp].add(sp)

    return files_by_id, rev_all, fwd_all, rev_importers, rev_callers, tests_by_file


def _bfs_hops(start: str, adj: dict[str, set[str]], max_hops: int = 4) -> dict[str, int]:
    """Return `{node: min_hop_distance}` reachable from `start` within `max_hops`."""
    dist: dict[str, int] = {}
    q: deque[tuple[str, int]] = deque([(start, 0)])
    visited = {start}
    while q:
        cur, d = q.popleft()
        if d >= max_hops:
            continue
        for nxt in sorted(adj.get(cur, set())):
            if nxt not in visited:
                visited.add(nxt)
                dist[nxt] = d + 1
                q.append((nxt, d + 1))
    return dist


def compute_fragile_files(
    graph: GraphIR,
    *,
    top_k: int = 25,
    max_hops: int = 4,
    exclude_noise: bool = False,
) -> dict[str, Any]:
    """Rank repository files by architectural fragility / modification blast radius."""
    files_by_id, rev_all, fwd_all, rev_importers, rev_callers, tests_by_file = _file_dependency_maps(graph)
    metrics_by_nid = {m.node_id: m for m in graph.function_metrics}
    funcs_by_file: dict[str, list[NodeRecord]] = defaultdict(list)
    for n in graph.nodes:
        if n.kind == NodeKind.FUNCTION and n.file_id:
            funcs_by_file[n.file_id].append(n)

    def _is_noise(rp: str) -> bool:
        norm = rp.replace("\\", "/").lstrip("./")
        return any(norm.startswith(pr) or f"/{pr}" in norm for pr in ("corpus/", "tests/fixtures/", ".repolens_demo/", ".repolens/"))

    entries: list[dict[str, Any]] = []
    for f in sorted(graph.files, key=lambda x: x.repo_rel_path):
        if f.is_test:
            continue
        if exclude_noise and _is_noise(f.repo_rel_path):
            continue
        p = f.repo_rel_path
        trans = _bfs_hops(p, rev_all, max_hops=max(1, min(6, max_hops)))
        dir_imp = sorted(rev_importers.get(p, set()))
        dir_call = sorted(rev_callers.get(p, set()))
        dir_all = sorted(rev_all.get(p, set()))
        fns = funcs_by_file.get(f.id, [])
        ccns = [
            int(metrics_by_nid[fn.id].cyclomatic)
            for fn in fns
            if fn.id in metrics_by_nid and metrics_by_nid[fn.id].cyclomatic is not None
        ]
        max_ccn = max(ccns) if ccns else 1
        avg_ccn = round(sum(ccns) / len(ccns), 2) if ccns else 1.0
        tests_covering = sorted(tests_by_file.get(p, set()))
        # Weighted fragility score: transitive dependants + direct fan-in + complexity - test cushion
        score = round(
            len(dir_all) * 3.0
            + len(trans) * 1.25
            + min(15.0, max_ccn * 0.5)
            + (2.5 if not tests_covering and len(dir_all) > 0 else 0.0),
            2,
        )
        tier = "high" if (len(trans) >= 5 or len(dir_all) >= 4 or score >= 18.0) else (
            "medium" if (len(dir_all) >= 2 or score >= 7.0) else "low"
        )
        entries.append(
            {
                "file": p,
                "language": f.language,
                "loc_code": f.loc_code,
                "functions_count": len(fns),
                "direct_dependants_count": len(dir_all),
                "transitive_dependants_count": len(trans),
                "outgoing_deps_count": len(fwd_all.get(p, set())),
                "direct_importers": dir_imp[:12],
                "direct_caller_files": dir_call[:12],
                "transitive_dependants": sorted(trans.keys())[:20],
                "covering_tests": tests_covering[:10],
                "max_cyclomatic": max_ccn,
                "avg_cyclomatic": avg_ccn,
                "fragility_score": score,
                "risk_tier": tier,
            }
        )

    entries.sort(key=lambda x: (-float(x["fragility_score"]), -int(x["transitive_dependants_count"]), str(x["file"])))
    return {
        "total_non_test_files": len(entries),
        "fragile_files": entries[: max(1, top_k)],
        "label": "STATIC_INFERENCE",
        "note": "Fragility ranks files by direct/transitive reverse importers & callers, cyclomatic complexity, and static test link coverage.",
    }


def analyze_target_blast_radius(
    graph: GraphIR,
    *,
    target: str,
    max_hops: int = 3,
) -> dict[str, Any]:
    """Compute k-hop reverse caller/importer blast radius for a file or function symbol."""
    files_by_id, rev_all, _fwd_all, _rev_imp, _rev_call, tests_by_file = _file_dependency_maps(graph)
    nodes_by_id = {n.id: n for n in graph.nodes}

    norm = target.replace("\\", "/").lstrip("./")
    matched_file = next((f for f in graph.files if f.repo_rel_path == norm or f.id == target), None)
    if matched_file is not None:
        trans = _bfs_hops(matched_file.repo_rel_path, rev_all, max_hops=max_hops)
        by_hop: dict[int, list[str]] = defaultdict(list)
        for fp, hop in sorted(trans.items()):
            by_hop[hop].append(fp)
        return {
            "target_kind": "file",
            "target": matched_file.repo_rel_path,
            "direct_dependants": by_hop.get(1, []),
            "transitive_dependants_by_hop": {str(k): v for k, v in sorted(by_hop.items())},
            "total_impacted_files": len(trans),
            "covering_tests": sorted(tests_by_file.get(matched_file.repo_rel_path, set())),
            "label": "STATIC_INFERENCE",
        }

    # Try symbol match
    sym = next(
        (
            n
            for n in sorted(graph.nodes, key=lambda x: x.qualified_name)
            if n.kind in (NodeKind.FUNCTION, NodeKind.CLASS)
            and (n.id == target or n.qualified_name == target or n.name == target)
        ),
        None,
    )
    if sym is None:
        raise ValueError(f"Target not found as file or symbol: '{target}'")

    rev_sym: dict[str, set[str]] = defaultdict(set)
    tests_for_sym: set[str] = set()
    for e in graph.edges:
        if e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        if e.kind == EdgeKind.TESTS and e.dst == sym.id and e.src in nodes_by_id:
            tests_for_sym.add(nodes_by_id[e.src].qualified_name)
        elif e.kind in (EdgeKind.CALLS, EdgeKind.INHERITS, EdgeKind.IMPLEMENTS, EdgeKind.REFERENCES):
            rev_sym[e.dst].add(e.src)

    sym_hops = _bfs_hops(sym.id, rev_sym, max_hops=max_hops)
    by_hop_sym: dict[int, list[dict[str, Any]]] = defaultdict(list)
    impacted_files: set[str] = set()
    for nid, hop in sorted(sym_hops.items()):
        nd = nodes_by_id.get(nid)
        if not nd:
            continue
        frec = files_by_id.get(nd.file_id or "")
        fp = frec.repo_rel_path if frec else ""
        if fp:
            impacted_files.add(fp)
        by_hop_sym[hop].append(
            {
                "node_id": nd.id,
                "qualified_name": nd.qualified_name,
                "kind": nd.kind.value,
                "file": fp,
                "start_line": nd.start_line,
            }
        )
    frec_sym = files_by_id.get(sym.file_id or "")
    return {
        "target_kind": sym.kind.value,
        "target": sym.qualified_name,
        "file": frec_sym.repo_rel_path if frec_sym else "",
        "start_line": sym.start_line,
        "direct_dependants": by_hop_sym.get(1, []),
        "transitive_dependants_by_hop": {str(k): v for k, v in sorted(by_hop_sym.items())},
        "total_impacted_symbols": len(sym_hops),
        "total_impacted_files": len(impacted_files),
        "covering_tests": sorted(tests_for_sym),
        "label": "STATIC_INFERENCE",
    }


def _parse_git_diff_ranges(diff_text: str) -> dict[str, list[tuple[int, int]]]:
    """Parse unified git diff output into `{repo_rel_path: [(start_line, end_line), ...]}`."""
    ranges: dict[str, list[tuple[int, int]]] = defaultdict(list)
    cur_file: str | None = None
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
        elif line.startswith("+++ /dev/null"):
            cur_file = None
        elif cur_file is not None and line.startswith("@@ "):
            m = _HUNK_RE.match(line)
            if m:
                start = int(m.group(1))
                cnt = int(m.group(2)) if m.group(2) is not None else 1
                end = max(start, start + max(1, cnt) - 1)
                ranges[cur_file].append((start, end))
    return dict(ranges)


def analyze_git_impact(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
    base_ref: str | None = None,
    staged: bool = False,
) -> dict[str, Any]:
    """Map uncommitted/staged or commit-range `git diff` changes onto the knowledge graph."""
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is None or not base.is_dir():
        return {
            "available": False,
            "reason": "Source root directory is not available on disk.",
            "changed_files": [],
            "changed_symbols": [],
            "affected_dependents": [],
            "affected_tests": [],
        }

    if base_ref and not re.fullmatch(r"[A-Za-z0-9_./~^-]{1,80}", base_ref):
        return {
            "available": False,
            "reason": "Invalid git base_ref format.",
            "changed_files": [],
            "changed_symbols": [],
            "affected_dependents": [],
            "affected_tests": [],
        }

    try:
        chk = subprocess.run(
            ["git", "-C", str(base), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        if chk.returncode != 0 or chk.stdout.strip() != "true":
            return {
                "available": False,
                "reason": "Workspace is not a Git repository.",
                "changed_files": [],
                "changed_symbols": [],
                "affected_dependents": [],
                "affected_tests": [],
            }

        cmd = ["git", "-C", str(base), "diff", "--unified=0"]
        if base_ref:
            cmd.append(f"{base_ref}..HEAD")
        elif staged:
            cmd.append("--cached")
        else:
            cmd.append("HEAD")

        diff_res = subprocess.run(cmd, capture_output=True, text=True, timeout=12, check=False)
        if diff_res.returncode != 0 and not base_ref and not staged:
            # Repository with no commits yet or detached diff: fallback to plain working-tree diff
            diff_res = subprocess.run(
                ["git", "-C", str(base), "diff", "--unified=0"],
                capture_output=True,
                text=True,
                timeout=12,
                check=False,
            )
    except Exception as exc:
        return {
            "available": False,
            "reason": f"Git execution unavailable: {exc}",
            "changed_files": [],
            "changed_symbols": [],
            "affected_dependents": [],
            "affected_tests": [],
        }

    hunk_ranges = _parse_git_diff_ranges(diff_res.stdout)
    files_by_path = {f.repo_rel_path: f for f in graph.files}
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}

    changed_symbols: list[dict[str, Any]] = []
    changed_sym_ids: set[str] = set()
    for rel_p, spans in sorted(hunk_ranges.items()):
        frec = files_by_path.get(rel_p)
        if frec is None:
            continue
        for n in graph.nodes:
            if n.file_id != frec.id or n.kind not in (NodeKind.FUNCTION, NodeKind.CLASS):
                continue
            ns = int(n.start_line or 0)
            ne = int(n.end_line or ns)
            if any(not (he < ns or hs > ne) for hs, he in spans):
                changed_sym_ids.add(n.id)
                changed_symbols.append(
                    {
                        "node_id": n.id,
                        "qualified_name": n.qualified_name,
                        "kind": n.kind.value,
                        "file": rel_p,
                        "start_line": ns,
                        "end_line": ne,
                    }
                )

    rev_sym: dict[str, set[str]] = defaultdict(set)
    test_syms: set[str] = set()
    for e in graph.edges:
        if e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        if e.kind == EdgeKind.TESTS and e.dst in changed_sym_ids and e.src in nodes_by_id:
            test_syms.add(nodes_by_id[e.src].qualified_name)
        elif e.kind in (EdgeKind.CALLS, EdgeKind.INHERITS, EdgeKind.IMPLEMENTS):
            rev_sym[e.dst].add(e.src)

    affected_deps: dict[str, int] = {}
    for cid in sorted(changed_sym_ids):
        for dep_id, hop in _bfs_hops(cid, rev_sym, max_hops=2).items():
            if dep_id not in changed_sym_ids:
                affected_deps[dep_id] = min(affected_deps.get(dep_id, 99), hop)

    deps_out: list[dict[str, Any]] = []
    for nid, hop in sorted(affected_deps.items(), key=lambda kv: (kv[1], kv[0])):
        nd = nodes_by_id.get(nid)
        if not nd:
            continue
        frec = files_by_id.get(nd.file_id or "")
        deps_out.append(
            {
                "node_id": nd.id,
                "qualified_name": nd.qualified_name,
                "file": frec.repo_rel_path if frec else "",
                "start_line": nd.start_line,
                "hop": hop,
            }
        )

    # Also file-level reverse dependants for changed files with no symbol-level matches
    _, rev_all, _, _, _, tests_by_file = _file_dependency_maps(graph)
    file_deps: set[str] = set()
    file_tests: set[str] = set()
    for rel_p in hunk_ranges:
        file_deps |= rev_all.get(rel_p, set())
        file_tests |= tests_by_file.get(rel_p, set())

    return {
        "available": True,
        "mode": f"ref:{base_ref}" if base_ref else ("staged" if staged else "working_tree"),
        "changed_files": [
            {"file": k, "hunks": [{"start": s, "end": e} for s, e in v]}
            for k, v in sorted(hunk_ranges.items())
        ],
        "changed_symbols": sorted(changed_symbols, key=lambda x: (str(x["file"]), int(x["start_line"]))),
        "affected_dependents": deps_out[:40],
        "affected_dependent_files": sorted(file_deps)[:30],
        "affected_tests": sorted(test_syms | file_tests)[:30],
        "label": "STATIC_INFERENCE",
    }


def check_workspace_staleness(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
    max_check: int = 500,
) -> dict[str, Any]:
    """Detect whether indexed source files on disk have changed since snapshot creation."""
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is None or not base.exists():
        return {"available": False, "stale": False, "modified_files": [], "missing_files": []}

    snap_ts = 0.0
    try:
        snap_ts = datetime.fromisoformat(graph.snapshot.created_at.replace("Z", "+00:00")).timestamp()
    except Exception:
        snap_ts = 0.0

    modified: list[str] = []
    missing: list[str] = []
    for f in sorted(graph.files, key=lambda x: x.repo_rel_path)[:max_check]:
        fp = base if graph.snapshot.input_kind == "single_file" else base / f.repo_rel_path
        if not fp.is_file():
            missing.append(f.repo_rel_path)
            continue
        try:
            st = fp.stat()
            if st.st_size != f.size_bytes:
                modified.append(f.repo_rel_path)
            elif snap_ts <= 0 or st.st_mtime >= snap_ts - 2.0:
                digest = hashlib.sha256(fp.read_bytes()).hexdigest()
                if digest != f.content_hash:
                    modified.append(f.repo_rel_path)
        except OSError:
            continue

    added: list[str] = []
    if graph.snapshot.input_kind != "single_file" and base.is_dir():
        from repolens.ingest.ignore import IgnoreMatcher
        from repolens.ingest.language import detect_language

        indexed = {f.repo_rel_path for f in graph.files}
        matcher = IgnoreMatcher(base)
        for directory, dirs, names in os.walk(base, followlinks=False):
            current = Path(directory)
            rel_dir = current.relative_to(base).as_posix()
            rel_dir = "" if rel_dir == "." else rel_dir
            if rel_dir:
                matcher.load_gitignore(current, rel_dir)
            dirs[:] = sorted(
                d for d in dirs
                if not matcher.is_dir_ignored(f"{rel_dir}/{d}".lstrip("/"), d)
                and not (current / d).is_symlink()
            )
            for name in sorted(names):
                rel = f"{rel_dir}/{name}".lstrip("/")
                if rel not in indexed and not matcher.is_file_ignored(rel, name) and detect_language(rel) != "text":
                    added.append(rel)
                    if len(added) >= 30:
                        break
            if len(added) >= 30:
                break

    return {
        "available": True,
        "stale": bool(modified or missing or added),
        "added_files": added,
        "checked_files": min(len(graph.files), max_check),
        "modified_files": modified[:30],
        "missing_files": missing[:30],
    }
