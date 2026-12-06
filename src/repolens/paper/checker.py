"""Automated paper consistency, numeric-literal, claims-hash, and BibTeX audit (`repolens paper check`)."""

from __future__ import annotations

import csv
import hashlib
import re
from pathlib import Path
from typing import Any

FORBIDDEN_WORDS: tuple[str, ...] = (
    "first",
    "unique",
    "state-of-the-art",
    "novel system",
    "revolutionary",
    "no existing tool",
)


def _strip_latex_comments(text: str) -> str:
    out_lines: list[str] = []
    for ln in text.splitlines():
        # Strip unescaped % comments cleanly
        out_lines.append(re.sub(r"(?<!\\)%.*$", "", ln))
    return "\n".join(out_lines)


def check_paper(paper_dir: Path = Path("paper")) -> dict[str, Any]:
    """Verify paper macros, inputs, claims hashes, citations, forbidden words, and prose numbers."""
    errors: list[str] = []
    warnings: list[str] = []

    main_tex = paper_dir / "main.tex"
    numbers_tex = paper_dir / "generated" / "numbers.tex"
    claims_csv = paper_dir / "claims_register.csv"
    refs_bib = paper_dir / "refs.bib"
    refs_todo = paper_dir / "REFS_TODO.md"
    wl_path = paper_dir / "constants_whitelist.txt"

    if not main_tex.is_file():
        return {"ok": False, "errors": [f"Missing {main_tex}"], "warnings": []}

    # 1. Collect defined \RL... macros
    defined_macros: set[str] = set()
    for tex_p in (main_tex, numbers_tex):
        if tex_p.is_file():
            for m in re.finditer(
                r"\\newcommand\{\\(RL[A-Za-z0-9]+)\}", tex_p.read_text(encoding="utf-8")
            ):
                defined_macros.add(m.group(1))
        else:
            errors.append(f"Missing required TeX file: {tex_p}")

    # 2. Verify all \input{...} in main.tex exist
    main_clean = _strip_latex_comments(main_tex.read_text(encoding="utf-8"))
    for m in re.finditer(r"\\input\{([^}]+)\}", main_clean):
        rel = m.group(1)
        cand = paper_dir / (rel if rel.endswith(".tex") else f"{rel}.tex")
        if not cand.is_file():
            errors.append(f"Broken \\input target in main.tex: {rel}")

    # 3. Parse bib keys + REFS_TODO coverage
    bib_keys: set[str] = set()
    todo_verify_keys: set[str] = set()
    if refs_bib.is_file():
        bib_raw = refs_bib.read_text(encoding="utf-8")
        cur_key: str | None = None
        for ln in bib_raw.splitlines():
            mh = re.match(r"^\s*@\w+\{([^,\s]+)\s*,", ln)
            if mh:
                cur_key = mh.group(1)
                bib_keys.add(cur_key)
            if cur_key and "TODO-VERIFY" in ln:
                todo_verify_keys.add(cur_key)
    else:
        errors.append(f"Missing {refs_bib}")

    if refs_todo.is_file():
        todo_txt = refs_todo.read_text(encoding="utf-8")
        for k in sorted(todo_verify_keys):
            if k not in todo_txt:
                errors.append(f"refs.bib key '{k}' marked TODO-VERIFY is missing from REFS_TODO.md")
    else:
        errors.append(f"Missing {refs_todo}")

    # 4. Load numeric whitelist constants cleanly
    whitelist: set[str] = set()
    if wl_path.is_file():
        for ln in wl_path.read_text(encoding="utf-8").splitlines():
            s = ln.split("#", 1)[0].strip()
            if s:
                whitelist.add(s)

    # 5. Audit sections + discussion variants
    tex_files = sorted((paper_dir / "sections").glob("*.tex")) + sorted(
        (paper_dir / "discussion_variants").glob("*.tex")
    )
    for tf in tex_files:
        raw = tf.read_text(encoding="utf-8")
        clean = _strip_latex_comments(raw)

        # Undefined \RL... macros
        for m in re.finditer(r"\\(RL[A-Za-z0-9]+)\b", clean):
            if m.group(1) not in defined_macros:
                errors.append(f"{tf}: undefined macro \\{m.group(1)}")

        # Missing \cite{...} keys
        for m in re.finditer(r"\\cite[pt]?\{([^}]+)\}", clean):
            for ck in m.group(1).split(","):
                k = ck.strip()
                if k and k not in bib_keys:
                    errors.append(f"{tf}: missing BibTeX key '{k}'")

        # Forbidden claims/hype phrases
        # Strip LaTeX commands/citations before checking prose words cleanly
        prose = re.sub(r"\\cite[pt]?\{[^}]+\}", " ", clean)
        prose = re.sub(
            r"\\label\{[^}]+\}|\\ref\{[^}]+\}|\\includegraphics\[?[^\]]*\]?\{[^}]+\}", " ", prose
        )
        for fw in FORBIDDEN_WORDS:
            if re.search(rf"\b{re.escape(fw)}\b", prose, flags=re.IGNORECASE):
                errors.append(f"{tf}: forbidden word/phrase '{fw}' in paper text")

        # Stray un-macroed numbers in prose lines (outside table tabular formatting / LaTeX commands)
        for lnum, line in enumerate(clean.splitlines(), start=1):
            stripped = line.strip()
            if (
                not stripped
                or stripped.startswith("\\begin")
                or stripped.startswith("\\end")
                or stripped.startswith("\\caption")
                or stripped.startswith("\\label")
                or stripped.startswith("\\includegraphics")
                or stripped.startswith("\\section")
                or stripped.startswith("\\subsection")
            ):
                continue
            # Remove LaTeX commands & lengths (e.g. 0.95\textwidth, 1.5em, [htbp], \RL...)
            p_line = re.sub(r"\\[A-Za-z]+(\[[^\]]*\])?(\{[^}]*\})?", " ", stripped)
            p_line = re.sub(
                r"\b\d+(\.\d+)?\\(textwidth|linewidth|columnwidth|pt|cm|mm|em)\b", " ", p_line
            )
            for nm in re.finditer(r"(?<![A-Za-z0-9_.-])(\d+(?:\.\d+)?)(?![A-Za-z0-9_.-])", p_line):
                tok = nm.group(1)
                if tok not in whitelist:
                    errors.append(
                        f"{tf}:{lnum}: un-macroed numeric literal '{tok}' (use \\RL... macro or whitelist)"
                    )

    # 6. Verify claims_register.csv hashes against disk
    if claims_csv.is_file():
        with claims_csv.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row["status"] == "VERIFIED":
                    sp = Path(row["source_file"])
                    if not sp.is_file():
                        errors.append(f"claims_register {row['claim_id']}: missing source {sp}")
                    else:
                        actual = hashlib.sha256(sp.read_bytes()).hexdigest()
                        if actual != row["source_sha256"]:
                            errors.append(
                                f"claims_register {row['claim_id']}: SHA-256 mismatch on {sp}"
                            )
    else:
        errors.append(f"Missing {claims_csv}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "files_checked": len(tex_files),
        "defined_macros": len(defined_macros),
        "bib_keys": len(bib_keys),
    }
