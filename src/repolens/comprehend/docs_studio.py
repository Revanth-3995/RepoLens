"""Unified Interactive Documentation Studio Engine.

Synthesizes workflows from:
- local-ai-generate-docs (`generate-readme.ts`, `analyse-tree.ts`,
  `analyse-dependencies.ts`, `analyse-git-difference.ts` — ISC License):
  System Overview + Fragile Files Developer Guide, non-destructive 3-part
  file documentation blocks (Summary / Logic / Architectural Impact), and
  Git Diff Conventional Commit / PR summaries.
- CodeWiki (`overview_support.py`, `doc_layout.py` — MIT License):
  Structured Module & Architecture Reference with TOC, Mermaid diagrams, and
  verified source references.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from repolens.comprehend.cards import build_function_card, build_module_card, build_project_card
from repolens.comprehend.wiki import (
    _build_module_markdown,
    _build_overview_markdown,
    _discover_modules,
    _extract_markdown_toc,
    _module_slug_map,
    is_noise_path,
)
from repolens.graph.enums import NodeKind
from repolens.graph.ir import FileRecord, GraphIR
from repolens.learn.architecture import detect_technology_profile, trace_request_flows
from repolens.learn.artifacts import analyze_artifacts
from repolens.learn.explain_file import classify_file_roles
from repolens.learn.impact import _file_dependency_maps, analyze_git_impact, compute_fragile_files


def _comment_wrap_header(rel_path: str, language: str, title: str, md_body: str) -> str:
    """Format a non-destructive 3-part documentation block as a copyable language comment header."""
    body_lines = [ln.rstrip() for ln in md_body.splitlines() if ln.strip()][:28]
    inner = "\n".join(["=== Documentation Start ===", title, *body_lines, "=== Documentation End ==="])
    lang = (language or "").lower()
    if lang == "python":
        return f'"""\n{inner}\n"""\n'
    if lang in ("go", "rust"):
        return "\n".join(f"// {ln}" if ln else "//" for ln in inner.splitlines()) + "\n"
    return "/*\n" + "\n".join(f" * {ln}" for ln in inner.splitlines()) + "\n */\n"


def _build_readme_doc(
    graph: GraphIR,
    *,
    root_dir: Path | None,
    exclude_noise: bool,
    include_diagrams: bool,
) -> tuple[str, list[dict[str, Any]]]:
    pcard = build_project_card(graph)
    tech = detect_technology_profile(graph, root_dir=root_dir)
    flows = trace_request_flows(graph, root_dir=root_dir, exclude_noise=exclude_noise)
    fragile = compute_fragile_files(graph, top_k=12, exclude_noise=exclude_noise)
    arts = analyze_artifacts(graph, root_dir=root_dir, max_files=30)

    source_refs: list[dict[str, Any]] = []
    lines: list[str] = [
        f"# {graph.snapshot.root_name} — System Overview & Developer Guide",
        "",
        "> Generated offline from deterministic static analysis by **RepoLens**. "
        "Zero external API calls; all claims link back to verified files and AST symbols.",
        "",
        "## System Overview",
        "",
    ]
    for fct in pcard.get("facts", []):
        lines.append(f"- **[{fct['label']}]** {fct['text']}")
    lines.append("")

    eps = pcard.get("entry_point_candidates", [])
    if eps:
        lines.extend(["## Entry Points & Execution Flow", ""])
        lines.append("Execution flows from these entry points into core modules and storage:")
        lines.append("")
        for ep in eps[:10]:
            if exclude_noise and is_noise_path(str(ep.get("file", ""))):
                continue
            lines.append(f"- `{ep['qualified_name']}` (`{ep['file']}:{ep['line']}`)")
            source_refs.append(
                {
                    "file": ep["file"],
                    "start_line": int(ep["line"]),
                    "end_line": int(ep["line"]) + 20,
                    "label": ep["qualified_name"],
                }
            )
        lines.append("")

    if flows.get("flows"):
        lines.extend(["### Primary Request / CLI Flows", ""])
        for fl in flows["flows"][:6]:
            chain = " -> ".join(f"`{s['qualified_name']}`" for s in fl.get("steps", [])[:5])
            lines.append(f"- **{fl['route']}** (`{fl['file']}:{fl['line']}`): {chain}")
        lines.append("")

    libs = tech.get("detected_libraries", [])
    if libs:
        lines.extend(["## Tech Stack & Core Dependencies", ""])
        lines.extend(["| Dependency | Category | Role |", "|---|---|---|"])
        for lib in libs[:20]:
            lines.append(f"| `{lib['name']}` | {lib['category']} | {lib['purpose']} |")
        lines.append("")

    if include_diagrams:
        from repolens.learn.architecture import build_diagram

        diag = build_diagram(graph, kind="layers", root_dir=root_dir, exclude_noise=exclude_noise)
        lines.extend(["## Architecture Layers", "", "```mermaid", diag["mermaid"].strip(), "```", ""])

    if fragile.get("fragile_files"):
        lines.extend(
            [
                "## Developer Guide: High-Risk Files (Change Impact)",
                "",
                "Modify these high-fan-in files carefully; changes propagate broadly across modules:",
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
            source_refs.append(
                {"file": ff["file"], "start_line": 1, "end_line": 50, "label": ff["file"]}
            )
        lines.append("")

    if arts.get("artifacts"):
        lines.extend(["## Build, Test & Deployment Entrypoints", ""])
        for art in arts["artifacts"][:12]:
            if exclude_noise and is_noise_path(art["path"]):
                continue
            units = ", ".join(f"`{u['name']}`" for u in art.get("units", [])[:5]) or "config/manifest"
            lines.append(f"- `{art['path']}` (`{art['category']}`): {units}")
        lines.append("")

    return "\n".join(lines), source_refs


def _build_file_three_part_doc(
    graph: GraphIR,
    *,
    target: str,
) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    """Generate local-ai-generate-docs 3-part block: SUMMARY, LOGIC, ARCHITECTURAL IMPACT."""
    norm = target.replace("\\", "/").lstrip("./")
    frec: FileRecord | None = next(
        (f for f in graph.files if f.repo_rel_path == norm or f.id == target or f.repo_rel_path.endswith("/" + norm)),
        None,
    )
    if frec is None:
        raise ValueError(f"File not found in indexed snapshot: '{target}'")

    _, rev_all, fwd_all, rev_imp, rev_call, tests_by_file = _file_dependency_maps(graph)
    metrics_by_nid = {m.node_id: m for m in graph.function_metrics}
    funcs = sorted(
        (n for n in graph.nodes if n.file_id == frec.id and n.kind == NodeKind.FUNCTION),
        key=lambda x: (x.start_line or 0, x.name),
    )
    classes = sorted(
        (n for n in graph.nodes if n.file_id == frec.id and n.kind == NodeKind.CLASS),
        key=lambda x: (x.start_line or 0, x.name),
    )
    roles = classify_file_roles(graph, frec)
    role_str = ", ".join(r["role"] for r in roles) if roles else "module"
    deps = sorted(fwd_all.get(frec.repo_rel_path, set()))
    dependants = sorted(rev_all.get(frec.repo_rel_path, set()))
    covering_tests = sorted(tests_by_file.get(frec.repo_rel_path, set()))

    lines: list[str] = [
        f"# File Documentation: `{frec.repo_rel_path}`",
        "",
        f"- **Language:** `{frec.language}` · **Code LOC:** {frec.loc_code} · **Role:** `{role_str}`",
        "",
        "## 1. SUMMARY",
        "",
        f"`{frec.repo_rel_path}` serves as a `{role_str}` component containing "
        f"{len(classes)} class(es)/type(s) and {len(funcs)} function(s)/method(s) across {frec.loc_code} lines of code.",
        "",
    ]

    mod_node = next(
        (n for n in graph.nodes if n.file_id == frec.id and n.kind == NodeKind.MODULE and n.docstring),
        None,
    )
    if mod_node and mod_node.docstring:
        lines.extend([f"> **Module docstring:** {mod_node.docstring.strip().splitlines()[0]}", ""])

    lines.extend(["## 2. LOGIC (Internal Symbols & Complexity)", ""])
    if classes:
        lines.append("### Types / Classes")
        for c in classes[:20]:
            doc = f" — {c.docstring.strip().splitlines()[0]}" if c.docstring else ""
            lines.append(f"- `{c.name}` (L{c.start_line}–{c.end_line}){doc}")
        lines.append("")
    if funcs:
        lines.extend(["| Symbol | Lines | Signature | CCN | Summary |", "|---|---|---|---:|---|"])
        for fn in funcs[:35]:
            m = metrics_by_nid.get(fn.id)
            ccn = str(m.cyclomatic) if m and m.cyclomatic is not None else "1"
            sig = (fn.signature or fn.name or "").replace("|", "\\|")[:64]
            doc = (fn.docstring.strip().splitlines()[0] if fn.docstring else "—").replace("|", "\\|")[:80]
            lines.append(f"| `{fn.name}` | L{fn.start_line}–{fn.end_line} | `{sig}` | {ccn} | {doc} |")
        lines.append("")
    else:
        lines.extend(["No top-level functions or methods indexed in this file.", ""])

    lines.extend(["## 3. ARCHITECTURAL IMPACT", ""])
    lines.append(f"- **Imports / Dependencies ({len(deps)}):** " + (", ".join(f"`{d}`" for d in deps[:16]) if deps else "None"))
    lines.append(
        f"- **Depended On By ({len(dependants)} files; {len(rev_imp.get(frec.repo_rel_path, set()))} importers, "
        f"{len(rev_call.get(frec.repo_rel_path, set()))} callers):** "
        + (", ".join(f"`{d}`" for d in dependants[:16]) if dependants else "None")
    )
    lines.append(
        f"- **Covering Tests ({len(covering_tests)}):** "
        + (", ".join(f"`{t}`" for t in covering_tests[:12]) if covering_tests else "None linked statically")
    )
    lines.append("")
    if len(dependants) >= 3:
        lines.append(
            f"> **Change Impact Warning:** Modifying public signatures in `{frec.repo_rel_path}` directly impacts {len(dependants)} file(s)."
        )
        lines.append("")

    md = "\n".join(lines)
    header_snippet = _comment_wrap_header(frec.repo_rel_path, frec.language, f"File: {frec.repo_rel_path}", md)
    refs = [{"file": frec.repo_rel_path, "start_line": 1, "end_line": min(120, max(1, frec.loc_total or 60)), "label": frec.repo_rel_path}]
    for fn in funcs[:12]:
        refs.append({"file": frec.repo_rel_path, "start_line": fn.start_line, "end_line": fn.end_line or fn.start_line, "label": fn.qualified_name})
    return md, {"copyable_comment_header": header_snippet, "file": frec.repo_rel_path, "language": frec.language}, refs


def _build_diff_commit_doc(
    graph: GraphIR,
    *,
    root_dir: Path | None,
    staged: bool,
) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    """Generate PR/Change summary & Conventional Commit proposal from git diff + AST impact."""
    gi = analyze_git_impact(graph, root_dir=root_dir, staged=staged)
    changed_files = gi.get("changed_files", [])
    changed_syms = gi.get("changed_symbols", [])
    impacted = gi.get("impacted_files", [])
    tests = gi.get("recommended_tests", [])

    scope_parts = sorted({cf["file"].split("/")[1] if "/" in cf["file"] and cf["file"].startswith("src/") else cf["file"].split("/")[0] for cf in changed_files if cf.get("file")})
    scope = re.sub(r"[^a-zA-Z0-9_-]+", "", scope_parts[0]) if scope_parts else "core"
    is_docs_only = changed_files and all(cf["file"].endswith(".md") for cf in changed_files)
    is_tests_only = changed_files and all("test" in cf["file"].lower() for cf in changed_files)
    ctype = "docs" if is_docs_only else ("test" if is_tests_only else "feat" if any("new" in str(cf) for cf in changed_files) else "refactor")

    if changed_syms:
        sym_names = ", ".join(s["qualified_name"].split(".")[-1] for s in changed_syms[:3])
        commit_subject = f"{ctype}({scope}): update {sym_names}"
    elif changed_files:
        commit_subject = f"{ctype}({scope}): update {len(changed_files)} file(s)"
    else:
        commit_subject = f"{ctype}({scope}): no uncommitted changes detected"

    lines = [
        "# Git Change Report & Conventional Commit Draft",
        "",
        f"Mode: **{'Staged Index' if staged else 'Working Tree'}** · Risk Score: **{gi.get('risk_score', 'low')}**",
        "",
        "## Suggested Conventional Commit Message",
        "",
        "```text",
        commit_subject,
        "```",
        "",
    ]
    if changed_files:
        lines.extend(["## Modified Files", "", "| File | Hunks | Language |", "|---|---:|---|"])
        for cf in changed_files:
            lines.append(f"| `{cf['file']}` | {len(cf.get('hunk_ranges', []))} | `{cf.get('language', '')}` |")
        lines.append("")
    if changed_syms:
        lines.extend(["## Affected Symbols (AST Matched)", ""])
        for cs in changed_syms[:25]:
            lines.append(f"- `{cs['qualified_name']}` ({cs['file']}:{cs['start_line']})")
        lines.append("")
    if impacted:
        lines.extend(["## Downstream Change Impact", ""])
        for ip in impacted[:20]:
            lines.append(f"- `{ip}`")
        lines.append("")
    if tests:
        lines.extend(["## Recommended Verification Tests", ""])
        for tp in tests[:15]:
            lines.append(f"- `{tp}`")
        lines.append("")

    refs = [{"file": cf["file"], "start_line": 1, "end_line": 80, "label": cf["file"]} for cf in changed_files[:15]]
    return "\n".join(lines), {"commit_message": commit_subject, "git_available": gi.get("available", False)}, refs


def _build_function_doc(graph: GraphIR, target: str) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    """Document the selected symbol and its statically linked relationships."""
    card = build_function_card(graph, target=target)
    ref = {"file": card["file"], "start_line": card["start_line"], "end_line": card["end_line"], "label": card["qualified_name"]}
    lines = [f"# `{card['qualified_name']}`", "", f"Source: `{card['file']}:{card['start_line']}`", "",
             "## Purpose", "", card["docstring"] if card["docstring"] != "No docstring present" else "No author documentation is present in the indexed source.",
             "", "## Signature", "", f"```{card['language']}", card["signature"], "```", "", "## Relationships", ""]
    for label, key in (("Called by", "callers_by_status"), ("Calls", "callees_by_status")):
        edges = card[key]["resolved"]
        lines.extend([f"### {label}", ""])
        if not edges:
            lines.append("No resolved internal links were found by static analysis.")
        for edge in edges[:20]:
            lines.append(f"- `{edge.get('src_label' if key == 'callers_by_status' else 'dst_label', '')}`")
        lines.append("")
    lines.extend(["## Verification", "", f"Static test links: {len(card['test_links'])}. Runtime coverage may differ.", ""])
    return "\n".join(lines), {"node_id": card["node_id"], "file": card["file"], "qualified_name": card["qualified_name"]}, [ref]


def generate_studio_document(
    graph: GraphIR,
    *,
    doc_type: str = "readme",
    target: str = ".",
    root_dir: Path | None = None,
    exclude_noise: bool = True,
    include_diagrams: bool = True,
    staged: bool = False,
) -> dict[str, Any]:
    """Generate structured interactive documentation in-app across 5 Documentation Studio templates."""
    kind = (doc_type or "readme").strip().lower()
    extra: dict[str, Any] = {}
    svgs: dict[str, str] = {}

    if kind == "readme":
        md, refs = _build_readme_doc(graph, root_dir=root_dir, exclude_noise=exclude_noise, include_diagrams=include_diagrams)
        title = f"{graph.snapshot.root_name} — System README"
    elif kind == "overview":
        modules = _discover_modules(graph, exclude_noise=exclude_noise)
        module_pages = _module_slug_map(modules)
        md, svgs = _build_overview_markdown(graph, root_dir=root_dir, modules=modules, module_pages=module_pages)
        title = f"{graph.snapshot.root_name} — Wiki Overview"
        refs = [{"file": f.repo_rel_path, "start_line": 1, "end_line": 60, "label": f.repo_rel_path} for f in sorted(graph.files, key=lambda x: -x.loc_code)[:15] if not (exclude_noise and is_noise_path(f.repo_rel_path))]
    elif kind == "module":
        modules = _discover_modules(graph, exclude_noise=exclude_noise)
        mod_key = target if target in modules else next(iter(modules), ".")
        flist = modules.get(mod_key, [])
        if flist:
            md, title = _build_module_markdown(graph, mod=mod_key, files=flist)
            refs = [{"file": f.repo_rel_path, "start_line": 1, "end_line": 80, "label": f.repo_rel_path} for f in flist[:25]]
        else:
            mcard = build_module_card(graph, target=target)
            md = f"# Module `{target}`\n\n- Files: {mcard.get('files_count', 0)}"
            title = f"Module: {target}"
            refs = []
    elif kind == "file_block":
        md, extra, refs = _build_file_three_part_doc(graph, target=target)
        title = f"File Doc Block: {extra.get('file', target)}"
    elif kind == "function_block":
        md, extra, refs = _build_function_doc(graph, target)
        title = str(extra["qualified_name"])
    elif kind == "diff_commit":
        md, extra, refs = _build_diff_commit_doc(graph, root_dir=root_dir, staged=staged)
        title = "Git Diff & Conventional Commit Draft"
    else:
        raise ValueError(f"Unsupported doc_type: {doc_type}")

    return {
        "doc_type": kind,
        "target": target,
        "title": title,
        "markdown": md,
        "toc": _extract_markdown_toc(md),
        "source_refs": refs,
        "svgs": svgs,
        "extra": extra,
    }
