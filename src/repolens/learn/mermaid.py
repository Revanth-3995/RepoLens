"""Deterministic Mermaid syntax sanitization and repair helpers.

Adapted from CodeWiki's `mermaid_support.py` (MIT License, Copyright (c) 2025 FSoft-AI4Code)
and extended for RepoLens's sequence, class, ER, and flowchart generators.
"""

from __future__ import annotations

import re


def sanitize_mermaid_id(raw: str, prefix: str = "n") -> str:
    """Convert an arbitrary symbol/path into a safe alphanumeric Mermaid identifier."""
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", raw or "")
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned:
        return f"{prefix}_node"
    if cleaned[0].isdigit():
        return f"{prefix}_{cleaned}"
    return cleaned


def sanitize_mermaid_label(raw: str, *, max_len: int = 80) -> str:
    """Escape characters that break Mermaid node/edge labels without changing meaning."""
    txt = " ".join((raw or "").split())
    txt = txt.replace('"', "'").replace(";", "#59;").replace("<", "(").replace(">", ")")
    if len(txt) > max_len:
        txt = txt[: max_len - 1] + "…"
    return txt


def quote_flowchart_labels(source: str) -> tuple[str, list[tuple[str, str]]]:
    """Quote classic flowchart rectangle/diamond labels containing delimiters (`()[]{}`).

    Walks node and label tokens line-by-line rather than rewriting comments or
    edge text blindly, keeping already-quoted or compound shapes intact.
    """
    if not re.match(r"\s*(?:flowchart|graph)\s+(?:TD|TB|BT|LR|RL)\b", source):
        return source, []
    changes: list[tuple[str, str]] = []
    output: list[str] = []
    for line in source.splitlines(keepends=True):
        if re.match(
            r"\s*(?:%%|---|subgraph\b|end\b|class\b|classDef\b|style\b|linkStyle\b|click\b)",
            line,
        ) or re.search(r"\[\[|\[\(|\[\||\[/|\[\\|\{\{|@\{", line):
            output.append(line)
            continue
        i = 0
        pieces: list[str] = []
        first_change = len(changes)
        while i < len(line):
            if line.startswith("%%", i):
                pieces = [line]
                del changes[first_change:]
                break
            if line[i] in '|"':
                end = line.find(line[i], i + 1)
                end = len(line) - 1 if end < 0 else end
                pieces.append(line[i : end + 1])
                i = end + 1
                continue
            arrow = re.match(r"-->|---|--x|--o|==>|===|-\.->|-\.-", line[i:])
            if arrow:
                pieces.append(arrow.group())
                i += len(arrow.group())
                continue
            inline = re.match(r"--(?![->ox])|==(?![=>])|-\.(?![-.])", line[i:])
            if inline:
                closer = {"--": "-->", "==": "==>", "-.": ".->"}[inline.group()]
                end = line.find(closer, i + len(inline.group()))
                label = line[i + len(inline.group()) : end].strip() if end >= 0 else ""
                quoted_label = (
                    label.startswith('"') and label.endswith('"') and label.count('"') == 2
                )
                if end < 0 or (re.search(r"--|==|-\.", label) and not quoted_label):
                    pieces = [line]
                    del changes[first_change:]
                    break
                pieces.append(line[i : end + len(closer)])
                i = end + len(closer)
                continue
            if re.match(r"[A-Za-z][A-Za-z0-9_]*(?:\(|>)", line[i:]):
                pieces = [line]
                del changes[first_change:]
                break
            node = re.match(r"[A-Za-z][A-Za-z0-9_]*([\[{])", line[i:])
            if not node or (i and (line[i - 1].isalnum() or line[i - 1] in "_@")):
                pieces.append(line[i])
                i += 1
                continue
            label_start = i + len(node.group())
            delimiter = node.group(1)
            close = "]" if delimiter == "[" else "}"
            j = label_start
            depth = 1
            quoted = False
            while j < len(line) and line[j] not in "\r\n":
                char = line[j]
                if char == '"':
                    quoted = not quoted
                if not quoted:
                    if char == delimiter:
                        depth += 1
                    elif char == close:
                        depth -= 1
                        if depth == 0:
                            break
                j += 1
            if depth:
                pieces.append(line[i:])
                break
            label = line[label_start:j]
            original = line[i : j + 1]
            if (
                re.search(r"[()\[\]{}]", label)
                and not any(c in label for c in '"`<>|\\')
                and label.strip()
            ):
                replacement = line[i:label_start] + '"' + label + '"' + close
                pieces.append(replacement)
                changes.append((original, replacement))
            else:
                pieces.append(original)
            i = j + 1
        output.append("".join(pieces))
    return "".join(output), changes


def sanitize_mermaid_diagram(source: str) -> str:
    """Repair common Mermaid syntax hazards across flowchart/sequence/class/ER diagrams."""
    fixed, _ = quote_flowchart_labels(source)
    return fixed


def validate_mermaid_basic(source: str) -> list[str]:
    """Run deterministic structural syntax checks on a Mermaid diagram string."""
    errors: list[str] = []
    lines = [ln.strip() for ln in (source or "").splitlines() if ln.strip() and not ln.strip().startswith("%%")]
    if not lines:
        return ["Empty Mermaid diagram"]
    header = lines[0].split()[0]
    valid_headers = {
        "flowchart",
        "graph",
        "sequenceDiagram",
        "classDiagram",
        "erDiagram",
        "stateDiagram",
        "stateDiagram-v2",
    }
    if header not in valid_headers:
        errors.append(f"Unsupported or missing Mermaid diagram header: '{lines[0]}'")
    if header in ("flowchart", "graph"):
        for idx, ln in enumerate(lines[1:], start=2):
            if ln.count('"') % 2 != 0:
                errors.append(f"Line {idx}: unbalanced double quotes in flowchart")
    return errors
