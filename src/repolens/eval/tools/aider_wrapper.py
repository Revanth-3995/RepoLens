"""Offline Aider-style personalised PageRank repo-map baseline (Task G6)."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path

from repolens.adapters.ts_utils import make_parser
from repolens.eval.tools.common import ToolAvailability, find_binary
from repolens.eval.tools.ts_defs_wrapper import extract_ts_defs_for_files
from repolens.ingest.language import detect_language

_IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{1,}\b")


@dataclass(frozen=True, slots=True)
class AiderRepoMapResult:
    """Ranked files/definitions produced by Aider-style personalised PageRank."""

    ranked_files: list[tuple[str, float]]
    ranked_symbols: list[tuple[str, str, int, float]]  # (file_path, name, start_line, score)
    cross_file_edges: list[tuple[str, str, int]]  # (src_file, dst_file, weight)
    wall_ms: float
    method: str = "reimplemented_ppr"


def detect_aider_ppr() -> ToolAvailability:
    """Check networkx availability for our Aider-style PageRank baseline."""
    try:
        import networkx as nx  # type: ignore[import-untyped]

        return ToolAvailability(
            "aider_style", True, f"networkx-{nx.__version__} (reimplemented)", None
        )
    except ImportError:
        return ToolAvailability("aider_style", False, "unavailable", None, "networkx missing")


def detect_aider_installed() -> ToolAvailability:
    """Optional check whether standalone `aider` package is installed for cross-check."""
    exe = find_binary("aider")
    if exe:
        return ToolAvailability("aider_chat", True, "installed", exe)
    return ToolAvailability("aider_chat", False, "unavailable", None, "aider-chat not installed")


def run_aider_style_repomap(
    repo_path: Path,
    files: list[str],
    *,
    focus_files: tuple[str, ...] = (),
    alpha: float = 0.85,
) -> AiderRepoMapResult:
    """Reimplement Aider's personalised PageRank repo map (tree-sitter defs + identifier refs).

    Algorithm (G6):
      1. Extract definitions per file using raw tree-sitter tags (`extract_ts_defs_for_files`).
      2. Extract identifier tokens per file and build directed MultiDiGraph edges
         src_file -> dst_file weighted by reference count and name specificity
         (1 / sqrt(num_files_defining_ident)).
      3. Run `networkx.pagerank(..., alpha=alpha, personalization=...)` prioritizing `focus_files`
         (or uniform if no focus files given).
    """
    import math

    import networkx as nx

    t0 = time.perf_counter_ns()
    defs = extract_ts_defs_for_files(repo_path, files)
    def_files_by_name: dict[str, set[str]] = {}
    defs_by_file: dict[str, list[tuple[str, int]]] = {}
    for d in defs:
        def_files_by_name.setdefault(d.name, set()).add(d.file_path)
        defs_by_file.setdefault(d.file_path, []).append((d.name, d.start_line))

    graph: nx.DiGraph[str] = nx.DiGraph()
    for rel in files:
        graph.add_node(rel)

    edge_weights: dict[tuple[str, str], float] = {}
    for rel in files:
        fpath = repo_path / rel
        try:
            raw = fpath.read_bytes()
        except OSError:
            continue
        lang = detect_language(rel, raw)
        # Extract identifier references via tree-sitter tokens when supported, else regex
        ref_counts: dict[str, int] = {}
        if lang in ("python", "javascript", "typescript", "java", "go", "c", "cpp"):
            gkey = "tsx" if (lang == "typescript" and rel.endswith(".tsx")) else lang
            tree = make_parser(gkey).parse(raw)
            stack = [tree.root_node]
            while stack:
                n = stack.pop()
                if n.type in (
                    "identifier",
                    "type_identifier",
                    "field_identifier",
                    "property_identifier",
                ):
                    ident = raw[n.start_byte : n.end_byte].decode("utf-8", errors="replace")
                    if ident in def_files_by_name:
                        ref_counts[ident] = ref_counts.get(ident, 0) + 1
                stack.extend(n.children)
        else:
            txt = raw.decode("utf-8", errors="replace")
            for ident in _IDENT_RE.findall(txt):
                if ident in def_files_by_name:
                    ref_counts[ident] = ref_counts.get(ident, 0) + 1

        for ident, cnt in ref_counts.items():
            definers = def_files_by_name[ident]
            # Weight down overly common identifiers defined in >20 files (Aider heuristic)
            if len(definers) > 20:
                continue
            w = (1.0 + math.log1p(cnt)) / math.sqrt(max(1, len(definers)))
            for dst_file in definers:
                if dst_file != rel:
                    key = (rel, dst_file)
                    edge_weights[key] = edge_weights.get(key, 0.0) + w

    cross_edges: list[tuple[str, str, int]] = []
    for (src_f, dst_f), weight in sorted(edge_weights.items()):
        graph.add_edge(src_f, dst_f, weight=weight)
        cross_edges.append((src_f, dst_f, max(1, round(weight))))

    personalization: dict[str, float] | None = None
    if focus_files:
        focus_set = set(focus_files)
        personalization = {f: (10.0 if f in focus_set else 0.1) for f in files}

    ranks = (
        nx.pagerank(graph, alpha=alpha, personalization=personalization, weight="weight")
        if graph.number_of_nodes() > 0
        else {}
    )
    ranked_files = sorted(ranks.items(), key=lambda kv: (-kv[1], kv[0]))

    ranked_symbols: list[tuple[str, str, int, float]] = []
    for rel, fscore in ranked_files:
        for sname, sline in defs_by_file.get(rel, []):
            ranked_symbols.append((rel, sname, sline, round(float(fscore), 6)))

    wall_ms = round((time.perf_counter_ns() - t0) / 1_000_000.0, 3)
    return AiderRepoMapResult(
        ranked_files=[(f, round(float(sc), 6)) for f, sc in ranked_files],
        ranked_symbols=ranked_symbols,
        cross_file_edges=cross_edges,
        wall_ms=wall_ms,
    )
