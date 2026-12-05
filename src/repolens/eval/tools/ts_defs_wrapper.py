"""Raw tree-sitter tags definition-only baseline (Phase 2 Task G3)."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from repolens.adapters.ts_utils import make_parser, node_text
from repolens.eval.tools.common import (
    NormalizedSymbol,
    SubprocessStats,
    ToolAvailability,
    collect_repolens_file_list,
    measure_subprocess,
)
from repolens.ingest.language import detect_language

# Generic raw tree-sitter definition node kinds (naive tags-style baseline: no MRO/AST enrich)
_DEF_NODE_KINDS: dict[str, dict[str, str]] = {
    "python": {"class_definition": "class", "function_definition": "function"},
    "javascript": {
        "class_declaration": "class",
        "function_declaration": "function",
        "method_definition": "method",
    },
    "typescript": {
        "class_declaration": "class",
        "interface_declaration": "class",
        "function_declaration": "function",
        "method_definition": "method",
    },
    "java": {
        "class_declaration": "class",
        "interface_declaration": "class",
        "enum_declaration": "class",
        "method_declaration": "method",
        "constructor_declaration": "method",
    },
    "go": {
        "type_declaration": "class",
        "function_declaration": "function",
        "method_declaration": "method",
    },
    "c": {"struct_specifier": "class", "function_definition": "function"},
    "cpp": {
        "class_specifier": "class",
        "struct_specifier": "class",
        "function_definition": "function",
    },
}


def detect_ts_defs() -> ToolAvailability:
    """Raw tree-sitter tags baseline uses the bundled offline tree-sitter grammars."""
    return ToolAvailability("tree_sitter_tags", True, "bundled-tree-sitter", sys.executable)


def extract_ts_defs_for_files(repo_path: Path, rel_files: list[str]) -> list[NormalizedSymbol]:
    """Parse each file using raw tree-sitter AST nodes only (no query enrichments/imports)."""
    symbols: list[NormalizedSymbol] = []
    for rel in rel_files:
        fpath = repo_path / rel
        try:
            raw = fpath.read_bytes()
        except OSError:
            continue
        lang = detect_language(rel, raw)
        if lang not in _DEF_NODE_KINDS:
            continue
        gkey = "tsx" if (lang == "typescript" and rel.endswith(".tsx")) else lang
        tree = make_parser(gkey).parse(raw)
        kind_map = _DEF_NODE_KINDS[lang]
        stack = [tree.root_node]
        while stack:
            n = stack.pop()
            if n.type in kind_map:
                nm = n.child_by_field_name("name")
                if nm is None and n.type == "function_definition" and lang in ("c", "cpp"):
                    decl = n.child_by_field_name("declarator")
                    while decl is not None and decl.type not in ("identifier", "field_identifier"):
                        sub = decl.child_by_field_name("declarator")
                        if sub is None:
                            break
                        decl = sub
                    nm = decl
                if nm is not None:
                    name_txt = node_text(nm, raw).strip()
                    if name_txt:
                        symbols.append(
                            NormalizedSymbol(
                                tool="tree_sitter_tags",
                                file_path=rel,
                                name=name_txt,
                                kind=kind_map[n.type],
                                start_line=int(n.start_point[0]) + 1,
                                end_line=int(n.end_point[0]) + 1,
                            )
                        )
            stack.extend(n.children)
    return sorted(symbols, key=lambda s: (s.file_path, s.start_line, s.name))


def run_ts_defs_subprocess(
    repo_path: Path,
    files: list[str] | None = None,
) -> tuple[list[NormalizedSymbol], SubprocessStats, ToolAvailability]:
    """Measure raw tree-sitter definition baseline in a clean isolated subprocess."""
    avail = detect_ts_defs()
    target_files = files if files is not None else collect_repolens_file_list(repo_path)
    tmp_dir = Path(tempfile.mkdtemp(prefix="rl_tsdefs_"))
    flist_path = tmp_dir / "files.txt"
    out_json = tmp_dir / "out.json"
    flist_path.write_text("\n".join(target_files), encoding="utf-8")
    code = (
        "import json; from pathlib import Path; "
        "from dataclasses import asdict; "
        "from repolens.eval.tools.ts_defs_wrapper import extract_ts_defs_for_files; "
        f"files = Path({str(flist_path)!r}).read_text(encoding='utf-8').splitlines(); "
        f"syms = extract_ts_defs_for_files(Path({str(repo_path)!r}), [f for f in files if f]); "
        f"Path({str(out_json)!r}).write_text("
        "json.dumps([asdict(s) for s in syms]), encoding='utf-8')"
    )
    stats = measure_subprocess([sys.executable, "-c", code], cwd=repo_path, timeout_sec=180.0)
    import json
    import shutil

    parsed: list[NormalizedSymbol] = []
    if out_json.is_file():
        raw_items = json.loads(out_json.read_text(encoding="utf-8"))
        parsed = [NormalizedSymbol(**item) for item in raw_items]
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return (parsed, stats, avail)
