"""Deterministic Markdown and plain-text renderers for O17 evidence bundles."""

from __future__ import annotations

from typing import Any


def render_bundle_markdown(bundle: dict[str, Any]) -> str:
    """Render an evidence bundle strictly deterministically to Markdown."""
    res = bundle["result"]
    lines: list[str] = [
        f"## #{bundle['rank']} `{res['qualified_name']}` (score={bundle['score']}, system=`{bundle['system']}`)",
        f"- **File**: `{res['file']}:{res['start_line']}-{res['end_line']}` (bytes `{res['start_byte']}..{res['end_byte']}`, verified=`{res['content_verified']}`)",
        f"- **Language / Depth**: `{res['language']}` (`resolution_depth={res['resolution_depth']}`, `parse_status={res['parse_status']}`)",
        f"- **Path Tier**: `{bundle['path_tier']}` (`no_resolved_path={bundle['no_resolved_path']}`)",
        f"- **Provenance**: `graph={bundle['graph_hash'][:12]}`, `tok={bundle['tokenizer_hash']}`, `tpl={bundle['template_hash']}`, `edge_view={bundle['edge_view']}`",
        "",
        "### Template Statements",
    ]
    for st in bundle.get("statements", []):
        lines.append(f"- **[{st['label']} | conf={st['confidence']}]** {st['text']}")

    if bundle.get("selected_path"):
        lines.extend(["", "### Evidence Path"])
        for i, ed in enumerate(bundle["selected_path"], start=1):
            amb = f" [AMBIGUOUS candidates={ed['candidates']}]" if ed["is_ambiguous"] else ""
            lines.append(
                f"{i}. `{ed['src_label']}` -[{ed['kind']} ({ed['direction']}, {ed['status']}, "
                f"method={ed['method']}, conf={ed['confidence']}, provider={ed['provider']})]-> "
                f"`{ed['dst_label']}` ({ed['call_site_file']}:{ed['call_site_line']}){amb}"
            )

    lines.extend(
        [
            "",
            f"### Source Excerpt (first {res['body_line_count']} line(s){'; truncated at 40' if res['body_truncated'] else ''})",
            f"```{res['language']}",
            res["body_excerpt"],
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


def render_bundle_text(bundle: dict[str, Any]) -> str:
    """Render an evidence bundle strictly deterministically to plain text."""
    res = bundle["result"]
    lines = [
        f"[#{bundle['rank']}] {res['qualified_name']} score={bundle['score']} tier={bundle['path_tier']}",
        f"Location: {res['file']}:{res['start_line']}-{res['end_line']} ({res['language']}, depth={res['resolution_depth']})",
    ]
    for st in bundle.get("statements", []):
        lines.append(f"  [{st['label']} | {st['confidence']}] {st['text']}")
    return "\n".join(lines) + "\n"
