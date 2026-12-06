"""Markdown renderer for deterministic multi-level comprehension cards (Task C)."""

from __future__ import annotations

from typing import Any


def render_card_markdown(card: dict[str, Any]) -> str:
    """Render any of the 5 comprehension card levels (`line|function|file|module|project`) to Markdown."""
    lvl = str(card.get("level", "unknown"))
    lines: list[str] = []

    if lvl == "line":
        lines.append(
            f"## Line Card: `{card['target']}` ({card['language']}, parse={card['parse_status']})"
        )
        lines.append("")
        lines.append(f"```text\n{card.get('line_text', '')}\n```")
        if card.get("enclosing_symbols"):
            lines.append(
                "- **Enclosing symbols:** "
                + ", ".join(
                    f"`{s['qualified_name']}` ({s['kind']} {s['start_line']}-{s['end_line']})"
                    for s in card["enclosing_symbols"]
                )
            )
        if card.get("decision_points"):
            lines.append("- **Decision/control nodes:** " + ", ".join(card["decision_points"]))
        if card.get("edges_on_line"):
            lines.append("- **Edges on line:**")
            for ed in card["edges_on_line"]:
                lines.append(
                    f"  - `{ed['kind']}` ({ed['status']}, method={ed['method']}, conf={ed['confidence']}) -> `{ed['dst_label']}`"
                )
    elif lvl == "function":
        lines.append(f"## Function Card: `{card['qualified_name']}`")
        lines.append(
            f"- **Location:** `{card['file']}:{card['start_line']}-{card['end_line']}` (`{card['language']}`, visibility=`{card['visibility']}`, test=`{card['is_test']}`)"
        )
        lines.append(f"- **Signature:** `{card.get('signature', '')}`")
        lines.append(f"- **Docstring:** {card.get('docstring', 'No docstring present')}")
        m = card.get("metrics", {})
        lines.append(
            f"- **Metrics:** cyclomatic={m.get('cyclomatic')}, max_nesting={m.get('max_nesting')}, loc_code={m.get('loc_code')}, params={m.get('param_count')}, returns={m.get('return_count')}"
        )
        c_in = card.get("callers_by_status", {})
        c_out = card.get("callees_by_status", {})
        lines.append(
            f"- **Callers:** resolved={len(c_in.get('resolved', []))}, ambiguous={len(c_in.get('ambiguous', []))}"
        )
        lines.append(
            f"- **Callees:** resolved={len(c_out.get('resolved', []))}, ambiguous={len(c_out.get('ambiguous', []))}, unresolved={len(c_out.get('unresolved', []))}, dynamic={len(c_out.get('dynamic', []))}"
        )
        lines.append(f"- **Static test links:** {len(card.get('test_links', []))}")
        if card.get("risk_flags"):
            lines.append("- **Risk flags:** " + ", ".join(card["risk_flags"]))
    elif lvl == "file":
        lines.append(f"## File Card: `{card['repo_rel_path']}`")
        lines.append(
            f"- **Info:** `{card['language']}` | tier={card['tier']} | parse={card['parse_status']} | code_loc={card['loc']['code']}"
        )
        lines.append(
            f"- **Module Docstring:** {card.get('module_docstring', 'No docstring present')}"
        )
        lines.append(f"- **Symbols ({len(card.get('symbols', []))}):**")
        for s in card.get("symbols", [])[:25]:
            lines.append(
                f"  - `{s['kind']}` `{s['qualified_name']}` ({s['start_line']}-{s['end_line']})"
            )
        lines.append(
            f"- **Imports:** {len(card.get('internal_imports', []))} internal, {len(card.get('external_or_unresolved_imports', []))} external/unresolved; reverse importers={len(card.get('reverse_importers', []))}"
        )
    elif lvl == "module":
        lines.append(f"## Module Card: `{card['module_path']}`")
        lines.append(
            f"- **Scope:** {card['file_count']} files ({card['test_file_count']} test), {card['loc_code']} code LOC"
        )
        lines.append(f"- **Internal file SCC cycles:** {len(card.get('file_sccs', []))}")
        if card.get("top_hubs"):
            lines.append(
                "- **Top module hubs:** "
                + ", ".join(
                    f"`{h['qualified_name']}` (in_deg={h['in_degree']})"
                    for h in card["top_hubs"][:5]
                )
            )
    elif lvl == "project":
        lines.append(f"## Project Card: `{card['root_name']}`")
        lines.append(
            f"- **Totals:** {card['files_total']} files, {card['edges_total']} edges, clean_parse={card['clean_parse_rate']:.1%}, test_linkage={card['static_test_linkage_coverage']:.1%}"
        )
        lines.append(
            "- **Languages:** "
            + ", ".join(
                f"{lg} ({d['files']} files, {d['functions']} funcs)"
                for lg, d in card.get("languages", {}).items()
            )
        )
        if card.get("top_hubs"):
            lines.append("- **Top-10 hubs (PageRank):**")
            for h in card["top_hubs"]:
                lines.append(f"  - `{h['qualified_name']}` ({h['file']}, pr={h['pagerank']})")

    if card.get("warnings"):
        lines.append("")
        lines.append("### Warnings")
        for w in card["warnings"]:
            lines.append(f"- {w}")

    if card.get("facts"):
        lines.append("")
        lines.append("### Provenance Statements")
        for f in card["facts"]:
            sr = f.get("source_ref", {})
            lines.append(
                f"- **[{f['label']}]** {f['text']} (`{sr.get('file', '')}:{sr.get('start_line', '')}-{sr.get('end_line', '')}`)"
            )

    return "\n".join(lines) + "\n"
