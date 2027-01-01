"""Deterministic Multi-Page Wiki, Offline Static HTML Viewer, and Backstage TechDocs Exporter.

Inspired by:
- CodeWiki (`html_generator.py`, `viewer_template.html`, `techdocs_generator.py`,
  `cluster_modules.py` — MIT License, Copyright (c) 2025 FSoft-AI4Code), adapted for
  strictly offline zero-CDN execution and zero-LLM deterministic generation.
- local-ai-generate-docs (`generate-readme.ts` — ISC License): System Overview,
  Entry Points, and Most Fragile Files developer guide.
"""

from __future__ import annotations

import html
import json
import re
import shutil
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from repolens import __version__
from repolens.comprehend.cards import build_module_card, build_project_card
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import FileRecord, GraphIR, NodeRecord
from repolens.learn.architecture import (
    build_diagram,
    detect_technology_profile,
    infer_layers,
    trace_request_flows,
)
from repolens.learn.artifacts import analyze_artifacts
from repolens.learn.impact import compute_fragile_files
from repolens.learn.mermaid import sanitize_mermaid_id, sanitize_mermaid_label

TECHDOCS_MARKER = ".repolens-techdocs"


@dataclass(frozen=True, slots=True)
class WikiBuildResult:
    """Summary of generated deterministic repository documentation."""

    out_dir: Path
    pages: list[str]
    modules_count: int
    html_path: Path | None = None
    techdocs_dir: Path | None = None


_NOISE_PREFIXES = (
    "corpus/",
    "tests/fixtures/",
    ".repolens_demo/",
    ".repolens/",
    ".repolens_ui_state/",
)


def is_noise_path(rel_path: str) -> bool:
    """Return True for benchmark corpus, test fixture snapshots, or internal cache files."""
    norm = rel_path.replace("\\", "/").lstrip("./")
    return any(norm.startswith(pref) or f"/{pref}" in norm for pref in _NOISE_PREFIXES)


def _module_slug(raw: str) -> str:
    if raw in (".", "", "(root)"):
        return "root"
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", raw.strip("/"))
    return slug.strip("_") or "module"


def _discover_modules(
    graph: GraphIR,
    *,
    max_leaf_files: int = 18,
    min_loc_per_module: int = 80,
    exclude_noise: bool = True,
) -> dict[str, list[FileRecord]]:
    """Group indexed files into hierarchical coalesced modules (CodeWiki `module_scope.py` pattern).

    Small top-level directories stay whole; oversized directories split recursively along
    subdirectories up to depth 3, and tiny trailing modules coalesce into their nearest
    path sibling inside the same parent scope.
    """
    candidates = [
        f
        for f in sorted(graph.files, key=lambda x: x.repo_rel_path)
        if not (exclude_noise and is_noise_path(f.repo_rel_path))
    ]
    if not candidates:
        candidates = sorted(graph.files, key=lambda x: x.repo_rel_path)

    def _split_bucket(prefix: str, flist: list[FileRecord], depth: int) -> dict[str, list[FileRecord]]:
        if len(flist) <= max_leaf_files or depth >= 3:
            return {prefix: flist}
        sub: dict[str, list[FileRecord]] = defaultdict(list)
        for f in flist:
            parts = f.repo_rel_path.split("/")
            # If path is shorter than depth + 1, keep it at the current container level
            key = "/".join(parts[: depth + 1]) if len(parts) > depth + 1 else prefix
            sub[key].append(f)
        if len(sub) <= 1:
            return {prefix: flist}

        expanded: dict[str, list[FileRecord]] = {}
        for k, kfiles in sorted(sub.items()):
            if k == prefix or len(kfiles) <= max_leaf_files:
                expanded[k] = kfiles
            else:
                expanded.update(_split_bucket(k, kfiles, depth + 1))

        # Coalesce tiny submodules under minimum threshold into nearest directory sibling
        if len(expanded) > 1:
            keys = sorted(expanded.keys())
            small = [
                k
                for k in keys
                if k != prefix
                and len(expanded[k]) < 2
                and sum(max(1, f.loc_code) for f in expanded[k]) < min_loc_per_module
            ]
            large = [k for k in keys if k not in small]
            if large:
                for sk in small:
                    target = prefix if prefix in large else large[0]
                    expanded[target].extend(expanded.pop(sk))
        return expanded

    top: dict[str, list[FileRecord]] = defaultdict(list)
    for f in candidates:
        mod = f.repo_rel_path.split("/", 1)[0] if "/" in f.repo_rel_path else "."
        top[mod].append(f)

    result: dict[str, list[FileRecord]] = {}
    for top_mod, flist in sorted(top.items(), key=lambda kv: (kv[0] == ".", kv[0])):
        if top_mod == ".":
            result["."] = flist
        else:
            for mkey, mfiles in _split_bucket(top_mod, flist, depth=1).items():
                result[mkey] = sorted(mfiles, key=lambda x: x.repo_rel_path)
    return dict(sorted(result.items(), key=lambda kv: (kv[0] == ".", kv[0])))


def compute_module_topo_order(
    graph: GraphIR,
    modules: dict[str, list[FileRecord]],
) -> tuple[list[str], dict[str, set[str]], dict[str, set[str]]]:
    """Compute bottom-up topological reading order (dependencies first) with Tarjan cycle handling."""
    file_to_mod: dict[str, str] = {}
    for mod, flist in modules.items():
        for f in flist:
            file_to_mod[f.id] = mod

    nodes_by_id = {n.id: n for n in graph.nodes}
    deps_out: dict[str, set[str]] = {m: set() for m in modules}
    rev_in: dict[str, set[str]] = {m: set() for m in modules}

    for e in graph.edges:
        if e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        if e.kind not in (EdgeKind.IMPORTS, EdgeKind.CALLS, EdgeKind.INHERITS, EdgeKind.IMPLEMENTS):
            continue
        sn = nodes_by_id.get(e.src)
        dn = nodes_by_id.get(e.dst)
        if not sn or not dn or not sn.file_id or not dn.file_id:
            continue
        sm = file_to_mod.get(sn.file_id)
        dm = file_to_mod.get(dn.file_id)
        if sm and dm and sm != dm:
            deps_out[sm].add(dm)
            rev_in[dm].add(sm)

    # Kahn's topological sort with deterministic cycle breaking (CodeWiki `topo_sort.py` pattern)
    remaining = {m: set(d) for m, d in deps_out.items()}
    order: list[str] = []
    while remaining:
        ready = sorted(m for m, d in remaining.items() if not d)
        if not ready:
            # Break cycle at module with fewest unresolved dependencies
            pick = min(sorted(remaining.keys()), key=lambda m: (len(remaining[m]), m))
            ready = [pick]
        for m in ready:
            order.append(m)
            remaining.pop(m, None)
            for other_deps in remaining.values():
                other_deps.discard(m)
    return order, deps_out, rev_in


def _build_overview_markdown(
    graph: GraphIR,
    *,
    root_dir: Path | None,
    modules: dict[str, list[FileRecord]],
    module_pages: dict[str, str],
) -> tuple[str, dict[str, str]]:
    """Generate `overview.md` and return `(markdown, embedded_svgs_by_id)`."""
    pcard = build_project_card(graph)
    tech = detect_technology_profile(graph, root_dir=root_dir)
    layers = infer_layers(graph)
    flows = trace_request_flows(graph, root_dir=root_dir)
    fragile = compute_fragile_files(graph, top_k=10)
    artifacts = analyze_artifacts(graph, root_dir=root_dir, max_files=60)
    diag_layers = build_diagram(graph, kind="layers", root_dir=root_dir)
    diag_cycles = build_diagram(graph, kind="cycles", root_dir=root_dir)

    lines: list[str] = [
        f"# {graph.snapshot.root_name} — Repository Documentation",
        "",
        "> **Deterministic Static Documentation:** Generated offline by RepoLens without an LLM. "
        "All symbols, dependency counts, and links come directly from the AST knowledge graph.",
        "",
        "## System Overview",
        "",
    ]
    for fct in pcard.get("facts", []):
        lines.append(f"- **[{fct['label']}]** {fct['text']}")
    lines.append("")

    libs = tech.get("detected_libraries", [])
    if libs:
        lines.extend(["### Detected Stack & Frameworks", "", "| Library | Category | Purpose | Evidence |", "|---|---|---|---|"])
        for lib in libs[:25]:
            lines.append(f"| `{lib['name']}` | {lib['category']} | {lib['purpose']} | `{lib['evidence']}` |")
        lines.append("")

    if pcard.get("entry_point_candidates"):
        lines.extend(["### Entry Points", ""])
        for ep in pcard["entry_point_candidates"][:12]:
            lines.append(f"- `{ep['qualified_name']}` — `{ep['file']}:{ep['line']}`")
        lines.append("")

    if flows.get("flows"):
        lines.extend(["### Traced Request & CLI Flows", ""])
        for fl in flows["flows"][:8]:
            step_names = " -> ".join(f"`{s['qualified_name']}`" for s in fl.get("steps", [])[:6])
            lines.append(f"- **{fl['route']}** (`{fl['file']}:{fl['line']}`): {step_names}")
        lines.append("")

    lines.extend(
        [
            "## Architecture Layers",
            "",
            "```mermaid",
            diag_layers["mermaid"].strip(),
            "```",
            "",
            "| Layer | Files |",
            "|---|---|",
        ]
    )
    for lyr, flist in sorted(layers.get("layers", {}).items()):
        lines.append(f"| `{lyr}` | {len(flist)} |")
    lines.append("")

    if layers.get("observations"):
        lines.extend(["### Cross-Layer Observations", ""])
        for obs in layers["observations"][:10]:
            lines.append(f"- {obs['observation']}")
        lines.append("")

    lines.extend(["## Module Index", "", "| Module | Files | Page |", "|---|---:|---|"])
    for mod, flist in modules.items():
        page = module_pages[mod]
        disp = "(root)" if mod == "." else mod
        lines.append(f"| `{disp}` | {len(flist)} | [{page}]({page}) |")
    lines.append("")

    if fragile.get("fragile_files"):
        lines.extend(
            [
                "## Developer Guide: High-Risk Files (Change Impact)",
                "",
                "Files below have the highest direct and transitive dependants; edits carry elevated change impact.",
                "",
                "| File | Risk | Direct Dependants | Transitive Dependants | Max CCN | Tests |",
                "|---|---|---:|---:|---:|---:|",
            ]
        )
        for ff in fragile["fragile_files"][:10]:
            lines.append(
                f"| `{ff['file']}` | `{ff['risk_tier']}` | {ff['direct_dependants_count']} | "
                f"{ff['transitive_dependants_count']} | {ff['max_cyclomatic']} | {len(ff['covering_tests'])} |"
            )
        lines.append("")

    if artifacts.get("artifacts"):
        lines.extend(
            [
                "## Build, CI, Container & Manifest Artifacts",
                "",
                "| Artifact | Category | Units | Linked Source Files |",
                "|---|---|---|---|",
            ]
        )
        for art in artifacts["artifacts"][:20]:
            u_txt = ", ".join(f"`{u['name']}`" for u in art.get("units", [])[:4]) or "—"
            l_txt = ", ".join(f"`{p}`" for p in art.get("linked_files", [])[:4]) or "—"
            lines.append(f"| `{art['path']}` | `{art['category']}` | {u_txt} | {l_txt} |")
        lines.append("")

    if diag_cycles.get("nodes"):
        lines.extend(["## Import Cycles (Tarjan SCC)", "", "```mermaid", diag_cycles["mermaid"].strip(), "```", ""])

    svgs = {"layers": diag_layers["svg"], "cycles": diag_cycles["svg"]}
    return "\n".join(lines), svgs


def _build_module_markdown(
    graph: GraphIR,
    *,
    mod: str,
    files: list[FileRecord],
) -> tuple[str, str]:
    """Generate Markdown page and Mermaid dependency snippet for one module."""
    mcard = build_module_card(graph, target=mod)
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    metrics_by_nid = {m.node_id: m for m in graph.function_metrics}

    funcs_by_file: dict[str, list[NodeRecord]] = defaultdict(list)
    classes_by_file: dict[str, list[NodeRecord]] = defaultdict(list)
    for n in sorted(graph.nodes, key=lambda x: (x.start_line or 0, x.qualified_name)):
        if n.kind == NodeKind.FUNCTION and n.file_id:
            funcs_by_file[n.file_id].append(n)
        elif n.kind == NodeKind.CLASS and n.file_id:
            classes_by_file[n.file_id].append(n)

    disp = "(root)" if mod == "." else mod
    lines: list[str] = [
        f"# Module: `{disp}`",
        "",
        "[← Back to Overview](overview.md)",
        "",
        f"- **Files:** {len(files)}",
        f"- **Total Code LOC:** {sum(f.loc_code for f in files):,}",
        "",
    ]

    for fct in mcard.get("facts", []):
        lines.append(f"- **[{fct['label']}]** {fct['text']}")
    lines.append("")

    # Build module-internal + cross-module dependency mermaid diagram
    mod_file_ids = {f.id for f in files}
    mod_edges: set[tuple[str, str, str]] = set()
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind not in (EdgeKind.IMPORTS, EdgeKind.CALLS) or e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        sn, dn = nodes_by_id.get(e.src), nodes_by_id.get(e.dst)
        if not sn or not dn or not sn.file_id or not dn.file_id:
            continue
        if sn.file_id in mod_file_ids or dn.file_id in mod_file_ids:
            sf, df = files_by_id.get(sn.file_id), files_by_id.get(dn.file_id)
            if sf and df and sf.repo_rel_path != df.repo_rel_path:
                mod_edges.add((sf.repo_rel_path, df.repo_rel_path, e.kind.value))

    if mod_edges:
        mmd_lines = ["flowchart LR"]
        seen_n: set[str] = set()
        for src, dst, kind in sorted(mod_edges)[:24]:
            for p in (src, dst):
                if p not in seen_n:
                    seen_n.add(p)
                    mmd_lines.append(f'  {sanitize_mermaid_id(p, prefix="f")}["{sanitize_mermaid_label(p)}"]')
            mmd_lines.append(
                f"  {sanitize_mermaid_id(src, prefix='f')} -->|{kind}| {sanitize_mermaid_id(dst, prefix='f')}"
            )
        lines.extend(["## Module Dependencies", "", "```mermaid", *mmd_lines, "```", ""])

    if mcard.get("incoming_module_edges") or mcard.get("outgoing_module_edges"):
        lines.extend(["## Inter-Module Coupling", ""])
        for target_m, cnt in sorted((mcard.get("outgoing_module_edges") or {}).items()):
            lines.append(f"- Depends on `{target_m}` ({cnt} edge(s))")
        for src_m, cnt in sorted((mcard.get("incoming_module_edges") or {}).items()):
            lines.append(f"- Depended on by `{src_m}` ({cnt} edge(s))")
        lines.append("")

    lines.extend(["## Files & Symbols", ""])
    for f in files:
        lines.extend(
            [
                f"### `{f.repo_rel_path}`",
                "",
                f"Language: `{f.language}` · Code LOC: {f.loc_code} · Parse status: `{f.parse_status.value}`",
                "",
            ]
        )
        cls_list = classes_by_file.get(f.id, [])
        fn_list = funcs_by_file.get(f.id, [])
        if cls_list:
            lines.append("**Classes / Types:** " + ", ".join(f"`{c.name}` (L{c.start_line})" for c in cls_list[:20]))
            lines.append("")
        if fn_list:
            lines.extend(["| Symbol | Lines | Signature | CCN |", "|---|---|---|---|"])
            for fn in fn_list[:40]:
                mrec = metrics_by_nid.get(fn.id)
                ccn = str(mrec.cyclomatic) if mrec and mrec.cyclomatic is not None else "—"
                sig = (fn.signature or fn.name or "").replace("|", "\\|")[:80]
                lines.append(f"| `{fn.qualified_name}` | L{fn.start_line}–{fn.end_line} | `{sig}` | {ccn} |")
            lines.append("")

    return "\n".join(lines), f"Module: {disp}"


def _render_markdown_to_safe_html(md_text: str) -> str:
    """Convert RepoLens-generated deterministic Markdown subset cleanly into HTML without CDNs."""
    out: list[str] = []
    lines = md_text.splitlines()
    i = 0
    in_ul = False
    in_table = False

    def _close_lists() -> None:
        nonlocal in_ul, in_table
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_table:
            out.append("</tbody></table>")
            in_table = False

    def _inline(txt: str) -> str:
        esc = html.escape(txt)
        esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
        esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
        esc = re.sub(r"\[([^\]]+)\]\(([^)]+\.md)\)", r'<a href="#/\2" data-md="\2">\1</a>', esc)
        return esc

    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        if stripped.startswith("```"):
            _close_lists()
            lang = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            body = html.escape("\n".join(code_lines))
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            out.append(f'<div class="code-block"><button type="button" class="copy-btn">Copy</button><pre><code{cls}>{body}</code></pre></div>')
            i += 1
            continue

        if not stripped:
            _close_lists()
            i += 1
            continue

        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            _close_lists()
            lvl = len(hm.group(1))
            raw_h = hm.group(2)
            hid = re.sub(r"[^a-z0-9-]+", "-", raw_h.lower()).strip("-") or f"sec-{i}"
            out.append(f'<h{lvl} id="{html.escape(hid)}">{_inline(raw_h)}</h{lvl}>')
            i += 1
            continue

        if stripped.startswith("> "):
            _close_lists()
            out.append(f"<blockquote><p>{_inline(stripped[2:])}</p></blockquote>")
            i += 1
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(re.fullmatch(r"[:\- ]+", c) for c in cells):
                i += 1
                continue
            if not in_table:
                if in_ul:
                    out.append("</ul>")
                    in_ul = False
                out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
            else:
                out.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>")
            i += 1
            continue

        if stripped.startswith("- "):
            if in_table:
                out.append("</tbody></table>")
                in_table = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{_inline(stripped[2:])}</li>")
            i += 1
            continue

        _close_lists()
        out.append(f"<p>{_inline(stripped)}</p>")
        i += 1

    _close_lists()
    return "\n".join(out)


def _write_offline_html_viewer(
    *,
    out_path: Path,
    title: str,
    module_tree: dict[str, Any],
    pages_html: dict[str, str],
    overview_svgs: dict[str, str],
) -> None:
    """Write a self-contained zero-CDN offline HTML documentation viewer (CodeWiki-inspired)."""
    pages_json = json.dumps(pages_html, ensure_ascii=False).replace("</", "<\\/")
    tree_json = json.dumps(module_tree, ensure_ascii=False).replace("</", "<\\/")
    svgs_json = json.dumps(overview_svgs, ensure_ascii=False).replace("</", "<\\/")
    safe_title = html.escape(title)

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{safe_title} — RepoLens Documentation</title>
<style>
:root {{
  --bg: #ffffff; --sidebar: #f8fafc; --surface: #ffffff; --text: #1e293b;
  --muted: #64748b; --border: #e2e8f0; --accent: #2563eb; --code-bg: #f1f5f9;
}}
html[data-theme="dark"] {{
  --bg: #0f172a; --sidebar: #111827; --surface: #1e293b; --text: #e2e8f0;
  --muted: #94a3b8; --border: #334155; --accent: #60a5fa; --code-bg: #0d1117;
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }}
.layout {{ display: flex; min-height: 100vh; }}
.sidebar {{ width: 300px; background: var(--sidebar); border-right: 1px solid var(--border); padding: 18px; position: fixed; height: 100vh; overflow-y: auto; }}
.side-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; gap: 8px; }}
.brand {{ font-weight: 700; color: var(--accent); font-size: 1.05rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.theme-btn {{ border: 1px solid var(--border); background: var(--surface); color: var(--text); border-radius: 6px; padding: 4px 10px; cursor: pointer; }}
.nav-filter {{ width: 100%; padding: 7px 10px; margin-bottom: 12px; border: 1px solid var(--border); border-radius: 6px; background: var(--surface); color: var(--text); }}
.nav-item {{ display: block; width: 100%; text-align: left; background: none; border: none; color: var(--text); padding: 8px 10px; border-radius: 6px; cursor: pointer; font-size: 0.9rem; margin-bottom: 2px; }}
.nav-item:hover {{ background: var(--surface); color: var(--accent); }}
.nav-item.active {{ background: var(--accent); color: #ffffff; font-weight: 600; }}
.main {{ flex: 1; margin-left: 300px; padding: 36px 48px; max-width: calc(100% - 300px); display: grid; grid-template-columns: minmax(0, 1fr) 210px; gap: 36px; }}
.doc {{ min-width: 0; max-width: 900px; }}
.doc h1 {{ border-bottom: 2px solid var(--border); padding-bottom: 8px; }}
.doc h2 {{ margin-top: 2rem; border-top: 1px solid var(--border); padding-top: 1rem; }}
.doc table {{ width: 100%; border-collapse: collapse; margin: 1rem 0; font-size: 0.9rem; }}
.doc th, .doc td {{ border: 1px solid var(--border); padding: 8px 10px; text-align: left; }}
.doc th {{ background: var(--sidebar); }}
.doc code {{ background: var(--code-bg); padding: 2px 5px; border-radius: 4px; font-family: ui-monospace, Consolas, monospace; font-size: 0.88em; }}
.code-block {{ position: relative; margin: 1rem 0; }}
.doc pre {{ background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px; padding: 14px; overflow-x: auto; }}
.copy-btn {{ position: absolute; top: 8px; right: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--muted); border-radius: 6px; padding: 3px 9px; font-size: 12px; cursor: pointer; }}
.toc {{ position: sticky; top: 24px; max-height: calc(100vh - 48px); overflow-y: auto; font-size: 0.82rem; }}
.toc a {{ display: block; padding: 3px 0 3px 10px; border-left: 2px solid var(--border); color: var(--muted); text-decoration: none; }}
.toc a:hover {{ color: var(--accent); }}
.pager {{ display: flex; justify-content: space-between; margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid var(--border); gap: 12px; }}
.pager button {{ border: 1px solid var(--border); background: var(--surface); color: var(--accent); padding: 8px 14px; border-radius: 6px; cursor: pointer; }}
.svg-card {{ margin: 1rem 0; border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }}
@media (max-width: 1080px) {{ .main {{ grid-template-columns: 1fr; }} .toc {{ display: none; }} }}
@media (max-width: 820px) {{ .sidebar {{ position: static; width: 100%; height: auto; }} .main {{ margin-left: 0; max-width: 100%; padding: 20px; }} .layout {{ flex-direction: column; }} }}
</style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <div class="side-top">
      <span class="brand">{safe_title}</span>
      <button id="theme-btn" class="theme-btn" type="button">Theme</button>
    </div>
    <input id="nav-filter" class="nav-filter" type="search" placeholder="Filter pages…" />
    <div id="nav-list"></div>
  </aside>
  <main class="main">
    <article class="doc">
      <div id="doc-body"></div>
      <div id="svg-diagrams"></div>
      <nav id="pager" class="pager"></nav>
    </article>
    <aside id="toc" class="toc"></aside>
  </main>
</div>
<script>
const PAGES = {pages_json};
const TREE = {tree_json};
const SVGS = {svgs_json};
const ORDER = ["overview.md", ...Object.values(TREE).map(v => v.page)];
let curPage = "overview.md";
function applyTheme(t) {{
  document.documentElement.setAttribute("data-theme", t);
  try {{ localStorage.setItem("repolens-wiki-theme", t); }} catch (_e) {{}}
}}
(function() {{
  let t = "light";
  try {{ t = localStorage.getItem("repolens-wiki-theme") || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); }} catch (_e) {{}}
  applyTheme(t);
}})();
document.getElementById("theme-btn").addEventListener("click", () => {{
  applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
}});
function renderNav() {{
  const box = document.getElementById("nav-list");
  const q = (document.getElementById("nav-filter").value || "").toLowerCase();
  box.textContent = "";
  for (const p of ORDER) {{
    const label = p === "overview.md" ? "Overview" : p.replace(/\\.md$/, "");
    if (q && !label.toLowerCase().includes(q)) continue;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "nav-item" + (p === curPage ? " active" : "");
    b.textContent = label;
    b.addEventListener("click", () => openPage(p));
    box.appendChild(b);
  }}
}}
function openPage(p) {{
  if (!PAGES[p]) p = "overview.md";
  curPage = p;
  const docBody = document.getElementById("doc-body");
  const parsed = new DOMParser().parseFromString(PAGES[p], "text/html");
  docBody.textContent = "";
  while (parsed.body.firstChild) docBody.appendChild(parsed.body.firstChild);
  docBody.querySelectorAll("a[data-md]").forEach(a => {{
    a.addEventListener("click", ev => {{ ev.preventDefault(); openPage(a.getAttribute("data-md")); }});
  }});
  docBody.querySelectorAll(".copy-btn").forEach(btn => {{
    btn.addEventListener("click", () => {{
      const code = btn.parentElement.querySelector("code");
      if (navigator.clipboard && code) navigator.clipboard.writeText(code.textContent || "");
      btn.textContent = "Copied";
      setTimeout(() => {{ btn.textContent = "Copy"; }}, 1200);
    }});
  }});
  const svgBox = document.getElementById("svg-diagrams");
  svgBox.textContent = "";
  if (p === "overview.md" && SVGS.layers) {{
    const sdoc = new DOMParser().parseFromString(SVGS.layers, "image/svg+xml");
    if (sdoc.documentElement && sdoc.documentElement.tagName.toLowerCase() === "svg") {{
      const wrap = document.createElement("div");
      wrap.className = "svg-card";
      wrap.appendChild(document.importNode(sdoc.documentElement, true));
      svgBox.appendChild(wrap);
    }}
  }}
  const toc = document.getElementById("toc");
  toc.textContent = "";
  docBody.querySelectorAll("h2, h3").forEach(h => {{
    const a = document.createElement("a");
    a.href = "#" + h.id;
    a.textContent = h.textContent;
    toc.appendChild(a);
  }});
  const idx = ORDER.indexOf(p);
  const pager = document.getElementById("pager");
  pager.textContent = "";
  if (idx > 0) {{
    const prev = document.createElement("button");
    prev.type = "button";
    prev.textContent = "← " + ORDER[idx - 1];
    prev.addEventListener("click", () => openPage(ORDER[idx - 1]));
    pager.appendChild(prev);
  }}
  if (idx >= 0 && idx < ORDER.length - 1) {{
    const next = document.createElement("button");
    next.type = "button";
    next.textContent = ORDER[idx + 1] + " →";
    next.addEventListener("click", () => openPage(ORDER[idx + 1]));
    pager.appendChild(next);
  }}
  renderNav();
  window.scrollTo(0, 0);
}}
document.getElementById("nav-filter").addEventListener("input", renderNav);
openPage("overview.md");
</script>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")


def _export_techdocs(
    *,
    docs_dir: Path,
    techdocs_dir: Path,
    site_name: str,
    module_tree: dict[str, Any],
    titles: dict[str, str],
) -> Path:
    """Export a Backstage TechDocs-ready `mkdocs.yml` + `docs/` tree safely."""
    out_docs = techdocs_dir / "docs"
    if out_docs.exists():
        if not (out_docs / TECHDOCS_MARKER).exists():
            raise ValueError(f"{out_docs} exists and was not generated by RepoLens; refusing to overwrite.")
        shutil.rmtree(out_docs)
    out_docs.mkdir(parents=True, exist_ok=True)
    (out_docs / TECHDOCS_MARKER).write_text("Generated by RepoLens.\n", encoding="utf-8")

    nav: list[Any] = [{"Overview": "index.md"}]
    ov_src = docs_dir / "overview.md"
    if ov_src.is_file():
        (out_docs / "index.md").write_text(ov_src.read_text(encoding="utf-8"), encoding="utf-8")

    for mod, info in module_tree.items():
        page = str(info["page"])
        src_p = docs_dir / page
        if src_p.is_file():
            txt = src_p.read_text(encoding="utf-8").replace("(overview.md)", "(index.md)")
            (out_docs / page).write_text(txt, encoding="utf-8")
            nav.append({titles.get(page, mod): page})

    mkdocs_cfg = {
        "site_name": site_name,
        "docs_dir": "docs",
        "plugins": ["techdocs-core"],
        "nav": nav,
    }
    (techdocs_dir / "mkdocs.yml").write_text(
        yaml.safe_dump(mkdocs_cfg, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return techdocs_dir


def generate_repo_wiki(
    graph: GraphIR,
    *,
    out_dir: Path,
    root_dir: Path | None = None,
    include_html: bool = True,
    techdocs_dir: Path | None = None,
) -> WikiBuildResult:
    """Generate deterministic multi-page Markdown wiki, optional offline HTML viewer & TechDocs."""
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    modules = _discover_modules(graph)
    module_pages: dict[str, str] = {}
    used_slugs: set[str] = {"overview"}
    for mod in modules:
        base = _module_slug(mod)
        cand = base
        n = 2
        while cand in used_slugs:
            cand = f"{base}_{n}"
            n += 1
        used_slugs.add(cand)
        module_pages[mod] = f"{cand}.md"

    overview_md, overview_svgs = _build_overview_markdown(
        graph, root_dir=root_dir, modules=modules, module_pages=module_pages
    )
    (out_dir / "overview.md").write_text(overview_md, encoding="utf-8")

    written_pages: list[str] = ["overview.md"]
    pages_html: dict[str, str] = {"overview.md": _render_markdown_to_safe_html(overview_md)}
    module_tree: dict[str, Any] = {}
    titles: dict[str, str] = {"overview.md": f"{graph.snapshot.root_name} Overview"}

    for mod, files in modules.items():
        page = module_pages[mod]
        mod_md, title = _build_module_markdown(graph, mod=mod, files=files)
        (out_dir / page).write_text(mod_md, encoding="utf-8")
        written_pages.append(page)
        pages_html[page] = _render_markdown_to_safe_html(mod_md)
        titles[page] = title
        module_tree[mod] = {
            "page": page,
            "files": [f.repo_rel_path for f in files],
            "files_count": len(files),
        }

    (out_dir / "module_tree.json").write_text(
        json.dumps(module_tree, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out_dir / "metadata.json").write_text(
        json.dumps(
            {
                "generator": "repolens",
                "repolens_version": __version__,
                "llm": False,
                "root_name": graph.snapshot.root_name,
                "graph_hash": graph.snapshot.graph_hash,
                "git_commit": graph.snapshot.git_commit,
                "modules_count": len(modules),
                "pages_count": len(written_pages),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    html_path: Path | None = None
    if include_html:
        html_path = out_dir / "index.html"
        _write_offline_html_viewer(
            out_path=html_path,
            title=graph.snapshot.root_name,
            module_tree=module_tree,
            pages_html=pages_html,
            overview_svgs=overview_svgs,
        )

    td_out: Path | None = None
    if techdocs_dir is not None:
        td_out = _export_techdocs(
            docs_dir=out_dir,
            techdocs_dir=techdocs_dir.resolve(),
            site_name=graph.snapshot.root_name,
            module_tree=module_tree,
            titles=titles,
        )

    return WikiBuildResult(
        out_dir=out_dir,
        pages=written_pages,
        modules_count=len(modules),
        html_path=html_path,
        techdocs_dir=td_out,
    )


def _extract_markdown_toc(md_text: str) -> list[dict[str, Any]]:
    """Extract hierarchical H1/H2/H3 outline entries with URL-safe anchors."""
    toc: list[dict[str, Any]] = []
    in_fence = False
    for idx, line in enumerate(md_text.splitlines()):
        st = line.strip()
        if st.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        hm = re.match(r"^(#{1,3})\s+(.+)$", st)
        if not hm:
            continue
        lvl = len(hm.group(1))
        title = re.sub(r"`([^`]+)`", r"\1", hm.group(2)).strip()
        anchor = re.sub(r"[^a-z0-9-]+", "-", title.lower()).strip("-") or f"sec-{idx}"
        toc.append({"level": lvl, "title": title, "anchor": anchor})
    return toc


def _module_slug_map(modules: dict[str, list[FileRecord]]) -> dict[str, str]:
    module_pages: dict[str, str] = {}
    used_slugs: set[str] = {"overview"}
    for mod in modules:
        base = _module_slug(mod)
        cand = base
        n = 2
        while cand in used_slugs:
            cand = f"{base}_{n}"
            n += 1
        used_slugs.add(cand)
        module_pages[mod] = f"{cand}.md"
    return module_pages


_WIKI_CATALOG_CACHE: dict[tuple[str, bool], dict[str, Any]] = {}
_WIKI_PAGE_CACHE: dict[tuple[str, str, str, bool], dict[str, Any]] = {}


def build_in_app_wiki_catalog(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
    exclude_noise: bool = True,
) -> dict[str, Any]:
    """Return hierarchical coalesced module tree + topological dependency reading order for in-app CodeWiki browser."""
    _ = root_dir
    ckey = (graph.snapshot.graph_hash, bool(exclude_noise))
    cached = _WIKI_CATALOG_CACHE.get(ckey)
    if cached is not None:
        return cached
    modules = _discover_modules(graph, exclude_noise=exclude_noise)
    module_pages = _module_slug_map(modules)
    topo_order, deps_out, rev_in = compute_module_topo_order(graph, modules)

    # Build hierarchical tree structure matching CodeWiki module_tree layout
    tree_nodes: list[dict[str, Any]] = [
        {
            "key": "__overview__",
            "page": "overview.md",
            "title": f"{graph.snapshot.root_name} — System Overview",
            "parent": None,
            "depth": 0,
            "files_count": len(graph.files),
            "loc_code": sum(f.loc_code for f in graph.files),
            "depends_on": [],
            "depended_by": [],
            "topo_rank": 0,
            "is_overview": True,
        }
    ]
    topo_rank_map = {m: idx + 1 for idx, m in enumerate(topo_order)}
    for mod, files in modules.items():
        parts = mod.split("/") if "/" in mod else ([mod] if mod != "." else ["(root)"])
        parent = "/".join(parts[:-1]) if len(parts) > 1 and "/".join(parts[:-1]) in modules else None
        tree_nodes.append(
            {
                "key": mod,
                "page": module_pages[mod],
                "title": "(root)" if mod == "." else mod,
                "parent": parent,
                "depth": len(parts) - 1,
                "files": [f.repo_rel_path for f in files[:30]],
                "files_count": len(files),
                "loc_code": sum(f.loc_code for f in files),
                "depends_on": sorted(deps_out.get(mod, set())),
                "depended_by": sorted(rev_in.get(mod, set())),
                "topo_rank": topo_rank_map.get(mod, 999),
                "is_overview": False,
            }
        )

    payload = {
        "root_name": graph.snapshot.root_name,
        "graph_hash": graph.snapshot.graph_hash,
        "exclude_noise": exclude_noise,
        "modules_count": len(modules),
        "pages": ["overview.md", *[module_pages[m] for m in modules]],
        "topo_order": [
            {"module": m, "page": module_pages[m], "files_count": len(modules[m])}
            for m in topo_order
        ],
        "nodes": tree_nodes,
    }
    if len(_WIKI_CATALOG_CACHE) > 24:
        _WIKI_CATALOG_CACHE.clear()
    _WIKI_CATALOG_CACHE[ckey] = payload
    return payload


def get_in_app_wiki_page(
    graph: GraphIR,
    *,
    page: str = "overview.md",
    root_dir: Path | None = None,
    exclude_noise: bool = True,
) -> dict[str, Any]:
    """Generate and return a single browsable Wiki page with TOC, pager, source refs & SVG diagrams."""
    pkey = (graph.snapshot.graph_hash, str(root_dir or ""), page, bool(exclude_noise))
    cached_page = _WIKI_PAGE_CACHE.get(pkey)
    if cached_page is not None:
        return cached_page
    modules = _discover_modules(graph, exclude_noise=exclude_noise)
    module_pages = _module_slug_map(modules)
    topo_order, deps_out, rev_in = compute_module_topo_order(graph, modules)

    ordered_pages = ["overview.md", *[module_pages[m] for m in modules]]
    page_to_mod = {p: m for m, p in module_pages.items()}
    norm_page = page if page in ordered_pages else "overview.md"
    idx = ordered_pages.index(norm_page)
    prev_page = ordered_pages[idx - 1] if idx > 0 else None
    next_page = ordered_pages[idx + 1] if idx < len(ordered_pages) - 1 else None

    source_refs: list[dict[str, Any]] = []
    if norm_page == "overview.md":
        md, svgs = _build_overview_markdown(
            graph, root_dir=root_dir, modules=modules, module_pages=module_pages
        )
        title = f"{graph.snapshot.root_name} — Overview"
        mod_key = "__overview__"
        for f in sorted(graph.files, key=lambda x: (-x.loc_code, x.repo_rel_path))[:25]:
            if exclude_noise and is_noise_path(f.repo_rel_path):
                continue
            source_refs.append({"file": f.repo_rel_path, "start_line": 1, "end_line": min(80, max(1, f.loc_total or 40)), "label": f.repo_rel_path})
    else:
        mod_key = page_to_mod[norm_page]
        files = modules[mod_key]
        md, title = _build_module_markdown(graph, mod=mod_key, files=files)
        svgs = {}
        diag_mod = None
        for f in files[:30]:
            source_refs.append({"file": f.repo_rel_path, "start_line": 1, "end_line": min(100, max(1, f.loc_total or 50)), "label": f.repo_rel_path})
        _ = diag_mod

    out_page = {
        "page": norm_page,
        "module": mod_key,
        "title": title,
        "markdown": md,
        "toc": _extract_markdown_toc(md),
        "prev_page": prev_page,
        "next_page": next_page,
        "depends_on": sorted(deps_out.get(mod_key, set())) if mod_key in deps_out else [],
        "depended_by": sorted(rev_in.get(mod_key, set())) if mod_key in rev_in else [],
        "source_refs": source_refs,
        "svgs": svgs,
        "topo_order_index": topo_order.index(mod_key) + 1 if mod_key in topo_order else 0,
    }
    if len(_WIKI_PAGE_CACHE) > 80:
        _WIKI_PAGE_CACHE.clear()
    _WIKI_PAGE_CACHE[pkey] = out_page
    return out_page
