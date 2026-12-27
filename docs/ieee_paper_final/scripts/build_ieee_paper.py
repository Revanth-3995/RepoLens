"""Build the transformed, publication-quality IEEE conference paper (DOCX + PDF <= 7 pages).

Reads only verified data from:
  - docs/ieee_paper_final/data/phase2_42repo_bundle.json
  - docs/ieee_paper_final/data/dev_experiments_results.json
  - docs/ieee_paper_final/figures/fig{1..5}_*.png
Preserves the exact 4 RVCE authors/affiliations and official IEEE template styles from
docs/ieee_paper_final/_draft_inspect/ieee_template_base.docx (converted cleanly from
Downloads/RepoLens_IEEE_Paper_7pages.docx without modifying the original draft).
"""
from __future__ import annotations

import json
import pathlib
import shutil
import win32com.client
import fitz
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

ROOT = pathlib.Path(__file__).resolve().parents[3]
ARTIFACTS = ROOT / "docs" / "ieee_paper_final"
BASE_DOCX = ARTIFACTS / "_draft_inspect" / "ieee_template_base.docx"
DOWNLOADS = pathlib.Path.home() / "Downloads"
OUT_DOCX = DOWNLOADS / "RepoLens_IEEE_Research_Paper_Final.docx"
OUT_PDF = DOWNLOADS / "RepoLens_IEEE_Research_Paper_Final.pdf"
PAGE_IMG_DIR = ARTIFACTS / "build" / "rendered_pages"

P2_DATA = json.loads((ARTIFACTS / "data" / "phase2_42repo_bundle.json").read_text(encoding="utf-8"))
DEV_DATA = json.loads((ARTIFACTS / "data" / "dev_experiments_results.json").read_text(encoding="utf-8"))


# ---------- Low-level IEEE XML layout helpers ----------

def set_cols(section, num_cols: int, space_twips: int = 360) -> None:
    sectPr = section._sectPr
    cols_list = sectPr.xpath("./w:cols")
    if cols_list:
        cols = cols_list[0]
    else:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    for k in list(cols.attrib.keys()):
        del cols.attrib[k]
    if num_cols == 1:
        cols.set(qn("w:num"), "1")
        cols.set(qn("w:space"), str(space_twips))
    else:
        cols.set(qn("w:num"), str(num_cols))
        cols.set(qn("w:space"), str(space_twips))


def set_cell_borders(cell, top=None, bottom=None, left=None, right=None) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.first_child_found_in("w:tcBorders")
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        existing = tcBorders.find(qn(f"w:{edge}"))
        if existing is not None:
            tcBorders.remove(existing)
        el = OxmlElement(f"w:{edge}")
        if spec is None:
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), spec.get("val", "single"))
            el.set(qn("w:sz"), str(spec.get("sz", 4)))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), spec.get("color", "000000"))
        tcBorders.append(el)


def set_cell_margins(cell, top=40, bottom=40, left=70, right=70) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        existing = tcMar.find(qn(f"w:{m}"))
        if existing is not None:
            tcMar.remove(existing)
        el = OxmlElement(f"w:{m}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def prevent_table_split_across_cols(table) -> None:
    for r in table.rows:
        set_row_cant_split(r)
        for c in r.cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = True
    # Release keep_with_next on last row so next body paragraph can flow naturally
    if table.rows:
        for c in table.rows[-1].cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = False


def add_styled_p(doc: docx.Document, style_name: str, text: str = "", *, space_before=None, space_after=None, align=None, keep_with_next=None):
    p = doc.add_paragraph(style=style_name)
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    if keep_with_next is not None:
        p.paragraph_format.keep_with_next = keep_with_next
    if text:
        r = p.add_run(text)
    return p


def add_rich_body(doc: docx.Document, segments: list[tuple[str, dict]], *, style_name="Body Text", space_after=2.4):
    p = doc.add_paragraph(style=style_name)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.01
    for txt, fmt in segments:
        r = p.add_run(txt)
        if fmt.get("bold"):
            r.bold = True
        if fmt.get("italic"):
            r.italic = True
        if fmt.get("code"):
            r.font.name = "Consolas"
            r.font.size = Pt(8.6)
        if fmt.get("sub"):
            r.font.subscript = True
        if fmt.get("sup"):
            r.font.superscript = True
    return p


def add_equation_row(doc: docx.Document, eq_runs: list[tuple[str, dict]], eq_num: int, col_width_in: float = 3.50) -> None:
    """Render a crisp, unbreakable centered math equation with right-aligned (n) in single column."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    c0, c1 = tbl.rows[0].cells
    c0.width = Inches(col_width_in - 0.36)
    c1.width = Inches(0.36)
    set_row_cant_split(tbl.rows[0])
    for c in (c0, c1):
        set_cell_borders(c)
        set_cell_margins(c, top=28, bottom=28, left=10, right=10)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    p0 = c0.paragraphs[0]
    p0.style = doc.styles["Body Text"]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.first_line_indent = Pt(0)
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    for txt, fmt in eq_runs:
        r = p0.add_run(txt)
        r.font.name = "Cambria Math"
        r.font.size = Pt(8.8)
        if fmt.get("italic"):
            r.italic = True
        if fmt.get("bold"):
            r.bold = True
        if fmt.get("sub"):
            r.font.subscript = True
        if fmt.get("sup"):
            r.font.superscript = True

    p1 = c1.paragraphs[0]
    p1.style = doc.styles["Body Text"]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.first_line_indent = Pt(0)
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(0)
    r_num = p1.add_run(f"({eq_num})")
    r_num.font.name = "Times New Roman"
    r_num.font.size = Pt(9.0)


def add_wide_figure(doc: docx.Document, img_path: pathlib.Path, width_in: float, caption: str, fig_num: int) -> None:
    """Place a full-width two-column figure cleanly inside continuous 1-col band, then restore 2-col."""
    sec_wide = doc.add_section(WD_SECTION.CONTINUOUS)
    sec_wide.page_width = Inches(8.5)
    sec_wide.page_height = Inches(11.0)
    sec_wide.top_margin = Inches(0.70)
    sec_wide.bottom_margin = Inches(0.95)
    sec_wide.left_margin = Inches(0.62)
    sec_wide.right_margin = Inches(0.62)
    set_cols(sec_wide, 1, 360)

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(2)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph(style="figure caption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(1)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.add_run(caption)

    sec_back = doc.add_section(WD_SECTION.CONTINUOUS)
    sec_back.page_width = Inches(8.5)
    sec_back.page_height = Inches(11.0)
    sec_back.top_margin = Inches(0.70)
    sec_back.bottom_margin = Inches(0.95)
    sec_back.left_margin = Inches(0.62)
    sec_back.right_margin = Inches(0.62)
    set_cols(sec_back, 2, 360)


def add_ieee_table(
    doc: docx.Document,
    table_num_roman: str,
    title_upper: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float],
    *,
    align_cols: list[str] | None = None,
    font_pt: float = 7.4,
    bold_rows: set[int] | None = None,
) -> None:
    p_head = doc.add_paragraph(style="table head")
    p_head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_head.paragraph_format.space_before = Pt(3)
    p_head.paragraph_format.space_after = Pt(1.5)
    p_head.paragraph_format.keep_with_next = True
    p_head.add_run(f"\n{title_upper}")

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    bold_rows = bold_rows or set()

    rule_heavy = {"val": "single", "sz": 8, "color": "000000"}
    rule_light = {"val": "single", "sz": 4, "color": "64748B"}

    # Header row
    hdr_row = tbl.rows[0]
    set_row_cant_split(hdr_row)
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for j, htxt in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = Inches(col_widths_in[j])
        set_cell_borders(cell, top=rule_heavy, bottom=rule_light)
        set_cell_margins(cell, top=28, bottom=28, left=38, right=38)
        set_cell_shading(cell, "F1F5F9")
        p = cell.paragraphs[0]
        p.style = doc.styles["table col head"]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (not align_cols or align_cols[j] == "L") else WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(htxt)
        r.bold = True
        r.font.size = Pt(font_pt)

    for i, rdata in enumerate(rows):
        row = tbl.rows[i + 1]
        set_row_cant_split(row)
        is_last = (i == len(rows) - 1)
        is_bold = i in bold_rows
        for j, val in enumerate(rdata):
            cell = row.cells[j]
            cell.width = Inches(col_widths_in[j])
            set_cell_borders(cell, bottom=rule_heavy if is_last else None)
            set_cell_margins(cell, top=22, bottom=22, left=38, right=38)
            if is_bold:
                set_cell_shading(cell, "F8FAFC")
            p = cell.paragraphs[0]
            p.style = doc.styles["table copy"]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (not align_cols or align_cols[j] == "L") else WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if not is_last:
                p.paragraph_format.keep_with_next = True
            r = p.add_run(val)
            r.font.size = Pt(font_pt)
            if is_bold:
                r.bold = True

    p_sp = doc.add_paragraph(style="Body Text")
    p_sp.paragraph_format.first_line_indent = Pt(0)
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(2)


def add_algorithm_box(doc: docx.Document, alg_num: int, title: str, lines: list[str], width_in: float = 3.48) -> None:
    tbl = doc.add_table(rows=len(lines) + 1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    rule_h = {"val": "single", "sz": 8, "color": "000000"}
    rule_t = {"val": "single", "sz": 4, "color": "475569"}

    c_hdr = tbl.rows[0].cells[0]
    c_hdr.width = Inches(width_in)
    set_row_cant_split(tbl.rows[0])
    set_cell_borders(c_hdr, top=rule_h, bottom=rule_t)
    set_cell_margins(c_hdr, top=26, bottom=26, left=45, right=45)
    set_cell_shading(c_hdr, "F1F5F9")
    ph = c_hdr.paragraphs[0]
    ph.style = doc.styles["table copy"]
    ph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    ph.paragraph_format.keep_with_next = True
    rh = ph.add_run(f"Algorithm {alg_num}: {title}")
    rh.bold = True
    rh.font.size = Pt(7.8)

    for idx, ln in enumerate(lines):
        row = tbl.rows[idx + 1]
        set_row_cant_split(row)
        c = row.cells[0]
        c.width = Inches(width_in)
        is_last = (idx == len(lines) - 1)
        set_cell_borders(c, bottom=rule_h if is_last else None)
        set_cell_margins(c, top=14, bottom=14, left=45, right=45)
        p = c.paragraphs[0]
        p.style = doc.styles["table copy"]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if not is_last:
            p.paragraph_format.keep_with_next = True
        r_ln = p.add_run(f"{idx+1}:  ")
        r_ln.font.name = "Consolas"
        r_ln.font.size = Pt(7.1)
        r_ln.font.color.rgb = RGBColor(100, 116, 139)
        r_code = p.add_run(ln)
        r_code.font.name = "Consolas"
        r_code.font.size = Pt(7.2)

    p_sp = doc.add_paragraph(style="Body Text")
    p_sp.paragraph_format.first_line_indent = Pt(0)
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(2)


def build_document() -> None:
    doc = docx.Document(str(BASE_DOCX))

    # Update title (P[0]) cleanly and keep P[1] + TBL[0] (all 4 original RVCE authors preserved!)
    p_title = doc.paragraphs[0]
    for r in list(p_title.runs):
        r._element.getparent().remove(r._element)
    rt = p_title.add_run(
        "RepoLens: Epistemic Polyglot Code Graphs for Deterministic Repository Comprehension, Retrieval Fusion, and Change-Impact Analysis"
    )
    rt.font.size = Pt(21)

    # Tighten Section 0 & Section 1 margins slightly (standard IEEE margins: Top 0.70", Bottom 0.95", L/R 0.62")
    for s in doc.sections:
        s.top_margin = Inches(0.70)
        s.bottom_margin = Inches(0.95)
        s.left_margin = Inches(0.62)
        s.right_margin = Inches(0.62)

    # Strip old draft elements after P[1] while keeping final sectPr
    body = doc._body._body
    p1_el = doc.paragraphs[1]._element
    seen_p1 = False
    for child in list(body):
        if not seen_p1:
            if child is p1_el:
                seen_p1 = True
            continue
        if child.tag.endswith("sectPr"):
            continue
        body.remove(child)

    # ---------- ABSTRACT & INDEX TERMS ----------
    p_abs = doc.add_paragraph(style="Abstract")
    p_abs.paragraph_format.space_after = Pt(4)
    r_al = p_abs.add_run("Abstract—")
    r_al.bold = True
    r_al.italic = True
    r_ab = p_abs.add_run(
        "Understanding unfamiliar repositories requires connecting symbol definitions, cross-file dependencies, change propagation, and architectural layers—yet build-free scanners lack structural edges, while cloud or LLM assistants raise privacy and verification barriers. "
        "We present RepoLens, an offline, non-executing, deterministic code-intelligence platform compiling seven languages (Python, JavaScript, TypeScript, Java, Go, C, C++) into a content-addressed SQLite property multigraph where every dependency edge carries an explicit epistemic status (resolved, ambiguous, unresolved, dynamic) and reason code. "
        "Over this unified representation, RepoLens couples graph-grounded blast-radius and fragility scoring, layered flow recovery, GraphDiff documentation-staleness detection, and multi-signal search. "
        "Across 42 pinned repositories (2.60M code lines), RepoLens indexes codebases in 2.29 s median time (83.4 MB RSS), achieves 100% recall against the Python ast oracle (18,181 definitions), 90.9% exact cyclomatic complexity agreement with lizard across 75,917 functions, explicit classification of 666,187 call sites (23.3% resolved), and breaks even against repeated ripgrep scans at 14.1 queries despite being 3.1x–54.4x slower to index. "
        "On 16 held-out development repositories, 1-hop graph boost improves Hit@5 by 64.3% over fielded BM25F on caller-context queries—whereas uncalibrated exact-match weighting in Reciprocal Rank Fusion degrades precision—while reverse blast-radius spans 23.5% of non-test files at 4 hops and GraphDiff detects stale documentation with F1 = 0.994 under controlled edits. Confirmatory human-labeled ranking evaluation remains future work."
    )
    r_ab.bold = True

    p_kw = doc.add_paragraph(style="Keywords")
    p_kw.paragraph_format.space_after = Pt(6)
    r_kl = p_kw.add_run("Index Terms—")
    r_kl.bold = True
    r_kl.italic = True
    r_kb = p_kw.add_run(
        "static program analysis, code comprehension, property graphs, change-impact analysis, code search, reciprocal rank fusion, reproducibility."
    )
    r_kb.bold = True
    r_kb.italic = True

    # ---------- I. INTRODUCTION ----------
    add_styled_p(doc, "Heading 1", "Introduction")
    add_styled_p(doc, "Heading 2", "Motivation and Problem Context")
    add_rich_body(doc, [
        ("Onboarding onto unfamiliar or machine-generated codebases routinely breaks simple lexical search. A developer tracing authentication or option-parsing logic often searches for domain concepts whose handlers live several call hops away from utility parsers, configuration validators, or covering tests. Fast build-free utilities such as ", {}),
        ("ripgrep", {"code": True}), (", ", {}), ("Universal Ctags", {"code": True}), (", and Tree-sitter tags [15] locate declarations in milliseconds without cross-file dependency graphs, whereas complexity tools such as ", {}),
        ("lizard", {"code": True}), (" and ", {}), ("radon", {"code": True}), (" score isolated functions without tracking architectural fan-in. Conversely, repository graph agents and neural retrievers—including LocAgent [1], CoRet [2], and RepoGraph [3]—rely on cloud or GPU language models and blend static uncertainty inside dense weights or agent trajectories, while build-coupled code-property platforms [4] fail on unbuildable repositories.", {})
    ])
    add_rich_body(doc, [
        ("Moreover, build-free static resolvers face an unavoidable ceiling: reflection, macros, third-party packages, and partial parses prevent complete call recovery (even dedicated single-language Python analyzer PyCG recovers 69.9% recall [7]). Collapsing heuristic guesses and verified resolutions into an undifferentiated graph corrupts downstream search, blast-radius estimation, and automated documentation. RepoLens enforces four strict invariants: (1) ", {}),
        ("offline core", {"bold": True}), (" with zero outbound network sockets, (2) ", {}),
        ("zero execution", {"bold": True}), (" or compilation of target code, (3) ", {}),
        ("byte-addressed determinism", {"bold": True}), (" across hosts and trials, and (4) ", {}),
        ("epistemic transparency", {"bold": True}), (", labeling every edge and abstaining rather than guessing when evidence paths fail.", {})
    ])

    add_styled_p(doc, "Heading 2", "Research Questions and Contributions")
    add_rich_body(doc, [
        ("Rather than claiming unverified human retrieval gains, this paper evaluates RepoLens along three concrete empirical questions backed by implemented code and reproducible experiments:", {})
    ], space_after=1.5)
    for rq in [
        "RQ1 (Epistemic Consistency): How accurately and consistently does RepoLens recover definitions, complexity, and status-labeled call/import edges across seven languages relative to Python ast, offline tools, and language fixtures?",
        "RQ2 (Scalability & Amortization): What runtime stages dominate indexing cost, how do wall time and memory scale relative to fast scanners, and at what query count Q* does indexing break even?",
        "RQ3 (Graph-Grounded Fusion, Impact & Freshness): How do 1-hop graph boost, PageRank, and Reciprocal Rank Fusion perform across direct vs. indirect caller queries, how rapidly does reverse blast radius grow across real codebases, and how accurately does GraphDiff detect stale documentation?",
    ]:
        p_b = doc.add_paragraph(style="bullet list")
        p_b.paragraph_format.space_after = Pt(1.8)
        p_b.add_run(rq)

    add_rich_body(doc, [
        ("Our contributions distinguish ", {}), ("implemented tooling", {"italic": True}), (", ", {}),
        ("measured evidence", {"italic": True}), (", and ", {}), ("pending human evaluation", {"italic": True}), (": (C1) an offline deterministic polyglot pipeline producing a status-tagged SQLite ", {}),
        ("GraphIR", {"code": True}), ("; (C2) a matched 42-repository (2.60M code LOC) comparative benchmark against seven tools disclosing both parity strengths and 3.1x–54.4x indexing overheads; (C3) formalization and live evaluation of graph-based fragility scoring, layered architecture/flow recovery, ", {}),
        ("GraphDiff", {"code": True}), (" stale-documentation detection (F1 = 0.994), and retrieval fusion across 16 development repositories—exposing both +64.3% 1-hop gains and a harmful uncalibrated exact-match RRF weight; and (C4) a pre-registered 41-feature learning-to-rank protocol whose human-labeled confirmatory run remains future work.", {})
    ])

    # ---------- II. RELATED WORK ----------
    add_styled_p(doc, "Heading 1", "Related Work")
    add_rich_body(doc, [
        ("Repository comprehension bridges static analysis, architecture reconstruction, and structured information retrieval (Table I). In ", {}),
        ("program analysis and architecture recovery", {"bold": True}), (", McCabe established control-flow cyclomatic complexity [8], while Yamaguchi et al. unified syntax, control, and data flow in Code Property Graphs [4], and Ducasse and Pollet taxonomized architecture reconstruction around view extraction and conformance [5]. Single-language static call-graph analyzer PyCG improves Python resolution precision via inter-procedural assignment graphs [7], and RepoLens adopts Barrett et al.'s C3 superclass linearization [9] for method resolution order. Unlike compiler-coupled or single-language tools, RepoLens targets build-free polyglot repositories with explicit per-edge uncertainty.", {})
    ])
    add_rich_body(doc, [
        ("In ", {}), ("structured search and graph-guided localization", {"bold": True}), (", Robertson and Zaragoza formalized BM25F over heterogeneous fields [10], Saha et al. (BLUiR) demonstrated structured code-field retrieval for bug localization [6], and PageRank [12] underpins Aider's token-budgeted repository map. Recent LLM systems—LocAgent [1], CoRet [2], and RepoGraph [3]—traverse heterogeneous or call-aware code graphs via neural encoders or autonomous agents, evaluated with Järvelin and Kekäläinen's nDCG [14]. LightGBM [13] provides gradient-boosted ranking, and Cormack et al. introduced Reciprocal Rank Fusion (RRF) [11] to aggregate ranked lists without score calibration. RepoLens differs by isolating structural, lexical, fragility, and freshness signals deterministically over one shared graph without an LLM.", {})
    ])

    add_ieee_table(
        doc, "I", "SCOPE COMPARISON OF REPRESENTATIVE SYSTEMS",
        ["System / Family", "Build-Free", "No LLM", "Epistemic Edge Status", "Impact & Stale Docs", "Multi-Lang"],
        [
            ["ripgrep / Ctags / TS [15]", "Yes", "Yes", "None (flat/no edges)", "No / No", "Yes"],
            ["PyCG [7]", "Mostly", "Yes", "No (omits dynamic)", "No / No", "Py only"],
            ["Joern / CPG [4]", "Partial", "Yes", "Explicit AST/PDG", "No / No", "Multi"],
            ["BLUiR [6] / Aider Map", "Yes", "Yes/Opt", "Unlabeled refs", "No / No", "Multi"],
            ["LocAgent / CoRet [1,2]", "Yes", "No", "Mixed in LLM/dense", "No / No", "Py-heavy"],
            ["RepoLens (This Work)", "Yes", "Yes*", "4-state + reasons", "Yes / Yes", "7 langs"],
        ],
        [1.26, 0.44, 0.40, 0.66, 0.44, 0.30],
        align_cols=["L", "L", "L", "L", "L", "L"],
        font_pt=6.8,
        bold_rows={5},
    )
    add_rich_body(doc, [("*Opt-in localhost Ollama synthesis exists for UI Q&A only, disabled by default and blocked under --offline.", {"italic": True})], space_after=3.5)

    # ---------- III. SYSTEM ARCHITECTURE & FORMAL MODEL ----------
    add_styled_p(doc, "Heading 1", "System Architecture and Formal Model")
    add_styled_p(doc, "Heading 2", "Deterministic Five-Stage Pipeline")
    add_rich_body(doc, [
        ("As shown in Fig. 1, RepoLens separates indexing from query-time reasoning via an immutable SQLite write-ahead-log (WAL) store: (1) ", {}),
        ("Intake", {"bold": True}), (" performs lexicographically sorted discovery respecting ", {}), (".gitignore", {"code": True}), (", binary checks (8 KiB NUL/control heuristic), encoding fallback, and SHA-256 hashing; (2) ", {}),
        ("Polyglot Parsing", {"bold": True}), (" extracts CST facts via local Tree-sitter 0.25.2 wheels [15], enriched by Python ", {}), ("ast", {"code": True}), (" and a whitespace-preserving C/C++ macro-blanking retry adopted when it reduces parse errors; (3) ", {}),
        ("Resolution & Metrics", {"bold": True}), (" runs pluggable edge providers (", {}), ("native", {"code": True}), (", ", {}), ("naive_name", {"code": True}), (", optional PyCG) alongside McCabe metrics and test linking; and (4–5) ", {}),
        ("Graph Build & Store", {"bold": True}), (" commit schema-versioned ", {}), ("GraphIR", {"code": True}), (" facts atomically. Multiprocessing activates only above 300 parseable files on Windows due to spawn overhead.", {})
    ])

    add_wide_figure(
        doc, ARTIFACTS / "figures" / "fig1_architecture.png", 6.72,
        "RepoLens architecture. (a) Deterministic, zero-execution indexing persists an epistemic GraphIR in SQLite WAL. (b) Search, blast-radius fragility, layered architecture/GraphDiff, and O17 evidence operate strictly over persisted graph state, exposed through (c) the local Studio UI and strictly opt-in offline-disabled Ollama synthesis.",
        1,
    )

    add_styled_p(doc, "Heading 2", "Epistemic Property Multigraph and Hashing")
    add_rich_body(doc, [
        ("RepoLens models a repository ", {}), ("R", {"italic": True}), (" as an epistemic typed property multigraph:", {})
    ], space_after=1.0)
    add_equation_row(doc, [
        ("G", {"italic": True}), (" = (", {}), ("V", {"italic": True}), (", ", {}), ("E", {"italic": True}),
        (", κ", {"italic": True}), ("V", {"sub": True, "italic": True}), (", κ", {"italic": True}), ("E", {"sub": True, "italic": True}),
        (", σ, π)", {"italic": True}),
    ], 1)
    add_rich_body(doc, [
        ("Here κ", {}), ("V", {"sub": True, "italic": True}), (": ", {}), ("V", {"italic": True}),
        ("→{repo, dir, file, module, class, func, ext}, κ", {}), ("E", {"sub": True, "italic": True}), (": ", {}),
        ("E", {"italic": True}), ("→{contains, imports, calls, inherits, implements, refs, tests}, and σ: ", {}),
        ("E", {"italic": True}), ("→{resolved, ambiguous, unresolved, dynamic} maps every dependency edge to an explicit epistemic state plus structured reason code (e.g., ", {}),
        ("EXTERNAL_PACKAGE", {"code": True}), (", ", {}), ("MACRO", {"code": True}), (", ", {}), ("PARSE_PARTIAL", {"code": True}), ("). To guarantee machine-independent determinism without delimiter collisions, every node ", {}),
        ("u", {"italic": True}), (" and edge ", {}), ("e", {"italic": True}), (" receives a 32-hex SHA-256 prefix over length-prefixed UTF-8 tuples (", {}),
        ("ids.py", {"code": True}), ("):", {})
    ], space_after=1.0)
    add_equation_row(doc, [
        ("id(", {}), ("u", {"italic": True}), (") = H", {}), ("32", {"sub": True}),
        ("(|p|", {}), ("p", {"italic": True}), (" ∥ |κ|κ", {}), ("V", {"sub": True, "italic": True}),
        ("(u) ∥ |q|q(u) ∥ |o|o(u))", {}),
    ], 2)
    add_rich_body(doc, [
        ("Crucially, edge IDs hash only (", {}), ("kind, src, raw_target, byte_span", {"italic": True}), ("), omitting destination node and status so resolution providers update ", {}),
        ("edge_resolutions", {"code": True}), (" without mutating base IDs. Snapshot ", {}), ("graph_hash", {"code": True}), (" hashes all sorted entities while excluding host paths and timestamps. Per-function complexity uses declarative AST decision-node sets D", {}),
        ("ℓ", {"sub": True, "italic": True}), (" [8], halting traversal at nested closures:", {})
    ], space_after=1.0)
    add_equation_row(doc, [
        ("M(f) = 1 + Σ", {}), ("n∈AST(f)", {"sub": True, "italic": True}), (" I[", {}), ("n", {"italic": True}), (" ∈ D", {}), ("ℓ", {"sub": True, "italic": True}), ("]", {}),
    ], 3)

    add_styled_p(doc, "Heading 2", "Resolution, Retrieval Fusion, Blast Radius, and Freshness")
    add_rich_body(doc, [
        ("The ", {}), ("native", {"code": True}), (" provider resolves call sites in strict precedence: dynamic constructs first, then local bindings, ", {}),
        ("self/this", {"code": True}), (", module scope, language-aware imports (", {}), ("tsconfig.json", {"code": True}), (" paths, ", {}),
        ("go.mod", {"code": True}), (", ", {}), ("compile_commands.json", {"code": True}), ("), receiver inference with C3 MRO [9] and Class Hierarchy Analysis, and unique global arity fallback. Named call-graph queries rank functions via fielded BM25F (", {}),
        ("B2", {"code": True}), (") [10] weighted across identifier (3.0), docstring (2.0), file path (1.5), and body (1.0) with ", {}),
        ("k", {"italic": True}), ("1", {"sub": True}), ("=1.2, ", {}), ("b", {"italic": True}), ("=0.75, 1-hop neighbor boost (", {}),
        ("B3", {"code": True}), (", λ=0.25), and function-level Personalized PageRank (", {}), ("B4", {"code": True}), (") seeded at the top-20 ", {}),
        ("B2", {"code": True}), (" hits [12]:", {})
    ], space_after=1.0)
    add_equation_row(doc, [
        ("r", {"bold": True}), ("(t+1)", {"sup": True}), (" = (1 − α)p", {}), (" + α P", {}), ("T", {"sup": True}), ("r", {"bold": True}), ("(t)", {"sup": True}),
        (",   α=0.85, T≤40", {}),
    ], 4)
    add_rich_body(doc, [
        ("where edge kinds carry weights calls 1.0, inherits/implements 0.8, imports 0.5, references 0.4, and tests 0.2. For interactive search (", {}),
        ("hybrid_rag.py", {"code": True}), ("), RepoLens aggregates system ranks ", {}), ("r", {"italic": True}), ("s", {"sub": True, "italic": True}),
        ("(", {}), ("d", {"italic": True}), (") via weighted Reciprocal Rank Fusion [11] with ", {}), ("k", {"italic": True}), ("=40:", {})
    ], space_after=1.0)
    add_equation_row(doc, [
        ("S", {}), ("RRF", {"sub": True}), ("(d) = Σ", {}), ("s∈S", {"sub": True}), (" w", {}), ("s", {"sub": True, "italic": True}), (" / (40 + r", {}), ("s", {"sub": True, "italic": True}), ("(d))", {}),
    ], 5)
    add_rich_body(doc, [
        ("with weights ", {}), ("w", {"italic": True}), ("B0", {"sub": True}), ("=1.35, ", {}), ("w", {"italic": True}), ("B2", {"sub": True}), ("=1.00, ", {}),
        ("w", {"italic": True}), ("B3", {"sub": True}), ("=1.15 (plus ", {}), ("w", {"italic": True}), ("B5", {"sub": True}), ("=1.10 when optional E5 dense indexing is loaded). Notice ", {}),
        ("S", {}), ("RRF", {"sub": True}), (" weights ", {}), ("B0", {"code": True}), (" highest—a property we test directly in Section V-C.", {})
    ])

    add_rich_body(doc, [
        ("For change-impact and architectural risk (", {}), ("impact.py", {"code": True}), ("), RepoLens constructs the resolved cross-file reverse dependency graph ", {}),
        ("G", {"italic": True}), ("rev", {"sub": True}), (" over non-", {}), ("TESTS", {"code": True}), (" edges and computes bounded ", {}), ("k", {"italic": True}), ("-hop BFS reachability ", {}),
        ("R", {"italic": True}), ("k", {"sub": True, "italic": True}), ("(", {}), ("f", {"italic": True}), ("). Each non-test file ", {}), ("f", {"italic": True}), (" with max cyclomatic complexity ", {}),
        ("M", {"italic": True}), ("max", {"sub": True}), (" and linked test files ", {}), ("T(f)", {"italic": True}), (" receives a deterministic fragility score:", {})
    ], space_after=1.0)
    add_equation_row(doc, [
        ("S", {"italic": True}), ("frag", {"sub": True}), ("(f)=3|R", {}), ("1", {"sub": True}), ("|+1.25|R", {}), ("k", {"sub": True, "italic": True}),
        ("|+min(15,0.5M", {}), ("max", {"sub": True}), (")+2.5·I[T=∅∧|R", {}), ("1", {"sub": True}), ("|>0]", {}),
    ], 6)
    add_rich_body(doc, [
        ("Files with |", {}), ("R", {"italic": True}), ("k", {"sub": True, "italic": True}), ("|≥5, |", {}), ("R", {"italic": True}), ("1", {"sub": True}), ("|≥4, or ", {}),
        ("S", {}), ("frag", {"sub": True}), ("≥18.0 are classified ", {}), ("high", {"code": True}), (" risk. Documentation freshness (", {}), ("diff_stale.py", {"code": True}), (") hashes workspace files against stored ", {}),
        ("FileRecord", {"code": True}), (" SHA-256 digests and flags generated Wiki module pages ", {}), ("P", {}), ("m", {"sub": True, "italic": True}),
        (" whose files, 3-hop reverse dependants, imported modules, or header signatures changed. Finally, indexing amortizes over ", {}),
        ("Q", {"italic": True}), ("* queries against repeated ", {}), ("ripgrep", {"code": True}), (" scans when:", {})
    ], space_after=1.0)
    add_equation_row(doc, [
        ("Q* = t", {}), ("index", {"sub": True}), (" / max(ε, t", {}), ("scan", {"sub": True}), (" − t", {}), ("query", {"sub": True}), (")", {}),
    ], 7)

    add_algorithm_box(
        doc, 1, "Evidence Path & GraphDiff Staleness",
        [
            "Input: GraphIR G, seeds S, target u, workspace R_live",
            "for tier in [RESOLVED_ONLY, AMBIG_LEQ_3]: // <=3 hops",
            "  P <- BoundedBFS(G[tier], S, u, k<=3, branch<=64)",
            "  if P != empty: return min(|p|,-high(p),nonh(p),id)",
            "emit Abstain(NO_RESOLVED_PATH)  // keep rank, refuse path",
            "C_mod <- {f in G.files : sha256(R_live[f]) != f.hash}",
            "I_imp <- BoundedBFS(G_rev, C_mod, k<=3) // O(V+E)",
            "return {m : M(m) intersects (C_mod U I_imp) != empty}",
        ],
    )
    add_rich_body(doc, [
        ("Complexity: Indexing executes in O(|", {}), ("F", {"italic": True}), ("|log|", {}), ("F", {"italic": True}), ("| + Σ", {}),
        ("f", {"sub": True, "italic": True}), ("|AST(", {}), ("f", {"italic": True}), (")| + |", {}), ("E", {"italic": True}), ("|log|", {}), ("E", {"italic": True}),
        ("|) time and O(|", {}), ("V", {"italic": True}), ("| + |", {}), ("E", {"italic": True}), ("|) memory; blast-radius BFS and ", {}),
        ("GraphDiff", {"code": True}), (" stale-page scanning execute in O(|", {}), ("V", {"italic": True}), ("files", {"sub": True}), ("| + |", {}), ("E", {"italic": True}),
        ("res", {"sub": True}), ("|) + O(|", {}), ("C", {"italic": True}), ("mod", {"sub": True}), ("|·", {}), ("L", {"italic": True}), (") time, independent of unmodified repository size.", {})
    ])

    # ---------- IV. EXPERIMENTAL SETUP ----------
    add_styled_p(doc, "Heading 1", "Experimental Setup and Datasets")
    add_styled_p(doc, "Heading 2", "Corpus, Governance Splits, and Environment")
    add_rich_body(doc, [
        ("We evaluate on two non-overlapping evidence tracks summarized in Table II on an offline Windows 11 laptop (Intel Core i7-1255U, 12 logical cores, 16 GB RAM, Python 3.13.3). ", {}),
        ("Track A (42-Repo Corpus Baseline)", {"bold": True}), (" spans 42 commit-pinned open-source repositories totaling 3,274,156 LOC (2,596,622 code LOC; 129,039 nodes; 1,016,046 edges) across 7 languages: 5 C, 5 C++, 6 Go, 6 Java, 7 JS, 7 Python, and 6 TS. Every runtime comparison executes on identical filtered file lists inside fresh subprocesses across ≥3 warm repeats following a cold run, reporting matched-pair ratios with 2,000-replicate bootstrap 95% CIs. Within this corpus, 30 repositories form the benchmark split (22 ", {}),
        ("TRAINVAL", {"code": True}), (", 8 locked ", {}), ("TEST", {"code": True}), (" accessed once only for a pre-label smoke check and strictly untouched in all new runs).", {})
    ])

    add_ieee_table(
        doc, "II", "EVALUATION TRACKS AND EXECUTED DATASETS",
        ["Track", "Scope / Dataset", "Scale", "Metrics & Protocol"],
        [
            ["A (Existing)", "42 pinned repos (7 langs)", "2.60M code LOC", "ast/tags/lizard parity, scaling, Q*"],
            ["B-Exp 1 (New)", "16 dev repos (7 langs)", "180 proxy queries", "B0–B4a vs. RRF; repo bootstrap CI"],
            ["B-Exp 2 (New)", "16 dev repos (5 trials/repo)", "4,926 non-test files", "Fragility, k-hop blast, layers, ms"],
            ["B-Exp 3 (New)", "6 dev repos + 5x re-index", "223 Wiki pages", "Pre/post mutation P/R/F1 & hash"],
        ],
        [0.72, 1.00, 0.72, 1.06],
        align_cols=["L", "L", "L", "L"],
        font_pt=7.0,
    )

    add_styled_p(doc, "Heading 2", "Newly Executed Development-Set Benchmarks (Track B)")
    add_rich_body(doc, [
        ("To validate search fusion, impact propagation, and freshness without touching locked ", {}), ("TEST", {"code": True}), (" repositories, we executed three reproducible experiments across all 16 ", {}),
        ("eval_role=dev", {"code": True}), (" repositories (", {}), ("chi, click, date-fns, doctest, express, hono, jansson, llhttp, picocli, pytest-dev, retrofit, sinon, viper, yaml-cpp, yargs, zustand", {"italic": True}), ("): ", {}),
        ("Exp 1", {"bold": True}), (" constructs 180 automated proxy queries (98 identifier-scrubbed docstring queries ", {}), ("Q_doc", {"code": True}), (" across documented functions and 82 indirect caller-context queries ", {}), ("Q_hop", {"code": True}), (" referencing a caller's description rather than the callee's identifier, matching Section I's motivating scenario); ", {}),
        ("Exp 2", {"bold": True}), (" measures 5-trial determinism, timing, fragility tiers, layer violations, and ", {}), ("k", {"italic": True}), ("∈{1..4} blast-radius fractions across 4,926 non-test files; and ", {}),
        ("Exp 3", {"bold": True}), (" generates offline Wikis for 6 multi-language ", {}), ("dev", {"code": True}), (" repositories, verifies zero false alarms before editing, injects controlled mutations (body comments + new function probes), and evaluates ", {}),
        ("analyze_workspace_diff_and_stale_docs", {"code": True}), (" against exhaustive ", {}), ("G", {"italic": True}), ("rev", {"sub": True}), (" oracle pages, alongside 5 repeated cold ", {}), ("index_codebase", {"code": True}), (" runs. RepoLens's pre-registered 41-feature (", {}), ("v1.0.2", {"code": True}), (") LambdaMART ranking pipeline passes synthetic null/planted checks (false rejection 2.5% bootstrap vs. 7.5% Wilcoxon) and awaits human relevance labels.", {})
    ])

    # ---------- V. RESULTS AND DISCUSSION ----------
    add_styled_p(doc, "Heading 1", "Experimental Results and Studio Evaluation")

    add_styled_p(doc, "Heading 2", "RQ1: Symbol Parity, Epistemic Call Status, and Complexity")
    add_rich_body(doc, [
        ("Across 42 repositories (Table III), RepoLens extracts 91,754 definitions and recovers all 18,181 Python ", {}), ("ast", {"code": True}),
        (" oracle definitions (100.0% recall; Jaccard 0.991 due to 158 decorated/synthetic definitions). Agreement with Tree-sitter tags reaches Jaccard 0.865, whereas ", {}),
        ("Universal Ctags", {"code": True}), (" drops to 0.633 because it indexes 101,113 constants/variables while missing 1,875 bound TypeScript arrow functions on ", {}), ("dev", {"code": True}),
        ("; regex ", {}), ("ripgrep", {"code": True}), (" misses multi-line signatures (0.372). Over 75,917 matched functions, RepoLens matches ", {}), ("lizard", {"code": True}),
        (" exactly on 90.9% (Spearman ρ=0.880, Go 97.3%, Python 94.8%, Java 83.2% due to anonymous classes; dev Bland–Altman bias +0.02), whereas agreement with ", {}),
        ("radon", {"code": True}), (" is 48.5% because ", {}), ("radon", {"code": True}), (" rolls nested closures into enclosing functions. On the 26-call Python micro-benchmark, ", {}),
        ("native", {"code": True}), (" attains F1 = 0.929 (prec. 1.000, rec. 0.867) vs. PyCG 0.786 and ", {}), ("naive_name", {"code": True}), (" 0.750; on real Python corpus repos, PyCG crashed or timed out on 5/7 projects.", {})
    ])

    add_ieee_table(
        doc, "III", "42-REPO SYMBOL PARITY & COMPLEXITY CONSISTENCY",
        ["Comparison Oracle / Baseline", "Scope (Repos)", "Matched / Ref", "Agreement / Metric"],
        [
            ["Python ast oracle (defs)", "Python (7)", "18,181 / 18,181", "100% rec, Jaccard 0.991"],
            ["tree-sitter tags (defs)", "All (42)", "83,495 / 88,257", "Jaccard 0.865 [0.80, 0.92]"],
            ["Universal Ctags 6.1 (defs)", "All (42)", "74,732 / 101,113", "Jaccard 0.633 [0.56, 0.72]"],
            ["ripgrep 16.0 regex (defs)", "All (42)", "35,878 / 40,684", "Jaccard 0.372 [0.24, 0.54]"],
            ["lizard 1.26.1 (McCabe CCN)", "All (42)", "75,917 funcs", "90.9% exact, rho = 0.880"],
            ["radon 6.0.1 (McCabe CCN)", "Python (7)", "11,827 funcs", "48.5% exact, rho = 0.425"],
            ["PyCG micro (26 Python calls)", "13 categories", "native vs. PyCG", "F1 0.929 vs. 0.786"],
        ],
        [1.18, 0.58, 0.78, 0.96],
        align_cols=["L", "L", "L", "L"],
        font_pt=6.8,
    )

    add_rich_body(doc, [
        ("As plotted in Fig. 3(a), RepoLens honestly partitions all 666,187 corpus call sites: 23.32% resolved (155,386 vs. 16.32% for ", {}),
        ("naive_name", {"code": True}), ("), 15.43% ambiguous, 0.63% dynamic, and 60.62% unresolved—broken down transparently into missing candidates (155,604), external packages (91,768), stdlib/builtins (62,430), macros (58,993), and partial parses (20,337). On curated 7-language resolver fixtures, pass rates range from 100.0% (TS 27/27) and 94.4% (Python) down to 83.8% for C++ (31/37, labeled experimental). Static ", {}),
        ("TESTS", {"code": True}), (" links achieve 100% status classification (141,578 edges) as non-runtime test-mapping associations.", {})
    ])

    add_styled_p(doc, "Heading 2", "RQ2: Scalability, Cost Ratios, Stage Profile, and Break-Even")
    add_wide_figure(
        doc, ARTIFACTS / "figures" / "fig2_scaling_breakeven.png", 6.72,
        "(a) Log–log indexing wall time vs. repository code LOC across all 42 corpus projects (RepoLens scaling exponent b = 1.150, R^2 = 0.88). (b) Cumulative session latency showing RepoLens Full + BM25F breaking even against repeated ripgrep scans at paired Q* = 14.1 queries (95% CI [8.0, 29.4]), alongside Phase-1 (8.2) and Amdahl stage shares.",
        2,
    )
    add_rich_body(doc, [
        ("Across all 42 repositories (Fig. 2(a), Table IV), RepoLens indexes in 2,291 ms median wall time (IQR 13,113 ms, 7.60 KLOC/s), 83.4 MB median RSS, and 402.6 KB/KLOC disk, with wall exponent b=1.150 vs. b=0.34–0.72 for C/Rust scanners. Because RepoLens runs in interpreted Python with full resolution and WAL SQLite commits, it is ", {}),
        ("19.4x slower than Ctags and 54.4x slower than ripgrep", {"bold": True}), (", though 12.8x faster than PyCG where PyCG completed. Exploratory ", {}), ("dev", {"code": True}),
        (" profiling explains why: pure-Python ingestion dominates (43.0% wall time), followed by SQLite writes (19.9%) and resolution (18.3%), leaving parsing at 6.8% (Amdahl speedup ceiling 1.07x for faster parsers). However, once indexed, ", {}),
        ("BM25F", {"code": True}), (" queries execute in 0.216 ms median across 990 benchmark queries vs. 176.8 ms for a fresh ", {}), ("ripgrep", {"code": True}),
        (" subprocess, yielding a paired break-even of ", {}), ("Q* = 14.1 queries", {"bold": True}), (" (8.2 for Phase-1; Fig. 2(b)). For 1–5 ad-hoc regex lookups, ", {}), ("ripgrep", {"code": True}), (" is strictly superior; beyond 14 queries, RepoLens amortizes upfront indexing while providing typed structure.", {})
    ])

    add_ieee_table(
        doc, "IV", "MATCHED-PAIR INDEXING COST & QUERY BREAK-EVEN (42 REPOS)",
        ["Baseline Comparator", "Repos", "Wall Ratio [95% CI]", "Mem Ratio", "Break-Even Q*"],
        [
            ["ripgrep 16.0.0", "42", "54.4x [35.6, 94.0]", "19.7x", "14.1 [8.0, 29.4]"],
            ["Universal Ctags 6.1", "42", "19.4x [14.8, 27.3]", "11.0x", "— (no search)"],
            ["tree-sitter tags", "42", "3.4x [2.7, 7.9]", "2.4x", "— (tags only)"],
            ["lizard 1.26.1", "42", "3.1x [2.4, 4.1]", "2.7x", "— (metrics only)"],
            ["Aider-style File PPR", "42", "2.5x [2.2, 3.1]", "n/a", "— (offline rank)"],
            ["PyCG 0.0.8", "2/7*", "0.078x [0.05, 0.11]", "0.98x", "PyCG faster=never"],
        ],
        [1.06, 0.42, 0.88, 0.46, 0.68],
        align_cols=["L", "R", "R", "R", "L"],
        font_pt=6.8,
    )
    add_rich_body(doc, [("*PyCG finished only on click and pytest-dev; crashed or timed out on 5/7 Python corpus repositories.", {"italic": True})], space_after=3.5)

    add_styled_p(doc, "Heading 2", "RQ3: Graph-Grounded Fusion, Blast Radius, and Staleness")
    add_wide_figure(
        doc, ARTIFACTS / "figures" / "fig3_epistemic_retrieval_impact.png", 6.72,
        "(a) Epistemic call-site status distribution across 666,187 sites in 42 repositories. (b) Retrieval ablation across 180 queries on 16 dev repositories showing 1-hop B3 gains (+64.3% Hit@5 on indirect Q_hop queries over BM25F) alongside RRF degradation caused by over-weighted B0. (c) Transitive reverse blast-radius growth from k=1 to k=4 hops across 4,926 non-test files.",
        3,
    )
    add_rich_body(doc, [
        ("Table V and Fig. 3(b) present Exp 1 across 180 queries on the 16 ", {}), ("dev", {"code": True}),
        (" repositories. Two clear findings emerge. First, on indirect caller-context queries (", {}), ("Q_hop", {"code": True}),
        ("), ", {}), ("B3 (1-hop graph boost) raises Hit@5 from 0.1707 to 0.2805 (+64.3% relative) and MRR@10 from 0.0800 to 0.1359 (+69.9%)", {"bold": True}),
        (" over ", {}), ("B2", {"code": True}), (", at only 2.86 ms median latency vs. 36.37 ms for 40-iteration PPR (", {}),
        ("B4", {"code": True}), (", MRR 0.1126). Function-level ", {}), ("B3/B4", {"code": True}), (" also outperform file-level Aider PPR (", {}),
        ("B4a", {"code": True}), (" MRR 0.0522 on ", {}), ("Q_hop", {"code": True}), (", 0.3474 overall), confirming that diffusing rank across whole files obscures specific helpers. Second, we uncover an ", {}),
        ("unexpected negative result", {"bold": True}), (": the studio's shipped ", {}), ("HYBRID_RRF", {"code": True}),
        (" formula (", {}), ("w", {"italic": True}), ("B0", {"sub": True}), ("=1.35, ", {}), ("w", {"italic": True}), ("B2", {"sub": True}), ("=1.0, ", {}),
        ("w", {"italic": True}), ("B3", {"sub": True}), ("=1.15) drops overall MRR@10 to 0.2059 vs. 0.4207 for ", {}), ("B4", {"code": True}),
        (". Because ", {}), ("B0", {"code": True}), (" exact-token matching attains only 0.0467 MRR on non-exact queries, giving ", {}), ("B0", {"code": True}),
        (" the largest fusion weight promotes spurious substring matches ahead of strong ", {}), ("B2/B3", {"code": True}), (" ranks.", {})
    ])

    add_ieee_table(
        doc, "V", "DEV-SET RETRIEVAL (180 QUERIES) & STALENESS / BLAST SUMMARY",
        ["Method / Metric", "Q_doc MRR (n=98)", "Q_hop Hit@5 (n=82)", "Q_hop MRR [95% CI]", "Med. ms"],
        [
            ["B0 (Exact Symbol)", "0.0461", "0.0732", "0.0475 [.028, .089]", "11.88"],
            ["B2 (Fielded BM25F)", "0.6613", "0.1707", "0.0800 [.051, .149]", "1.82"],
            ["B3 (1-Hop Boost)", "0.6384", "0.2805", "0.1359 [.109, .304]", "2.49"],
            ["B4 (Fn-Level PPR)", "0.6784", "0.2073", "0.1126 [.084, .213]", "39.02"],
            ["B4a (File-Level PPR)", "0.5944", "0.1341", "0.0522 [.021, .082]", "13.63"],
            ["HYBRID_RRF (shipped)", "0.3145", "0.1341", "0.0761 [.050, .233]", "17.24"],
        ],
        [0.98, 0.62, 0.62, 0.86, 0.42],
        align_cols=["L", "R", "R", "R", "R"],
        font_pt=6.7,
        bold_rows={2, 5},
    )

    add_rich_body(doc, [
        ("In ", {}), ("Exp 2", {"bold": True}), (" across all 16 ", {}), ("dev", {"code": True}),
        (" repositories (4,926 non-test files), fragility and layer recovery run in 59.3 ms median per repository with 100% cross-trial determinism, flagging 1,196 high-risk files—222 (18.6%) with zero statically linked tests—56 upward layer dependency violations, and 549 traced entrypoint flows. As Fig. 3(c) illustrates, mean reverse blast radius expands from 4.89% at ", {}),
        ("k", {"italic": True}), ("=1 hop to 13.87% at ", {}), ("k", {"italic": True}), ("=2 (2.84x jump), before saturating around 20.30% (", {}),
        ("k", {"italic": True}), ("=3) and 23.50% (", {}), ("k", {"italic": True}), ("=4). In ", {}), ("Exp 3", {"bold": True}),
        (" across 6 multi-language repositories (", {}), ("click, chi, express, hono, jansson, doctest", {"italic": True}), ("; 223 generated Wiki pages), pre-mutation controls emit zero false staleness alerts, while post-edit scans achieve ", {}),
        ("Precision 0.9877, Recall 1.000, F1 = 0.9937", {"bold": True}), (" at 92.2 ms median latency. However, ", {}), ("diff_stale.py", {"code": True}),
        ("'s regex header scanner detected 5/6 added probes—missing only C return-type declarations in ", {}), ("jansson", {"code": True}), (". Five repeated cold indexes each on ", {}),
        ("click", {"code": True}), (" (9.03±2.99 s), ", {}), ("chi", {"code": True}), (" (2.87±0.72 s), and ", {}), ("jansson", {"code": True}),
        (" (4.15±1.32 s) yielded 1 unique canonical ", {}), ("graph_hash", {"code": True}), (" per repository.", {})
    ])

    add_styled_p(doc, "Heading 2", "Live Studio Workspace Inspection")
    add_rich_body(doc, [
        ("Figs. 4 and 5 showcase verified 1600×1000 captures of the live offline RepoLens Studio inspecting ", {}),
        ("pallets/click", {"code": True}), (" (179 files indexed; 120 prod files, 762 symbols in Explorer). Fig. 4 pairs the interactive dependency neighborhood (", {}),
        ("core.py", {"code": True}), (" 16 nodes / 15 edges, status legend) with automatic layer recovery and 416 traced CLI/request flows. Fig. 5 illustrates ", {}),
        ("S", {}), ("frag", {"sub": True}), (" and 3-hop reverse blast radius for ", {}), ("src/click/core.py", {"code": True}),
        (" (83 impacted files, 19 covering tests, 38 at Hop 1) alongside verified ", {}), ("HYBRID_RRF", {"code": True}),
        (" search inspection returning 15 of 143 candidates in 152.6 ms with per-signal attribution pills.", {})
    ])
    add_wide_figure(
        doc, ARTIFACTS / "figures" / "fig4_studio_explore_arch.png", 6.72,
        "Live RepoLens Studio captures on pallets/click (Theme: Light, Offline Lock active). (a) Interactive Dependency Graph around src/click/core.py with resolved/ambiguous edge table. (b) Automatic Architecture view showing detected stack, 416 traced flows, Layer Dependency Map, and synchronized Source Inspector.",
        4,
    )
    add_wide_figure(
        doc, ARTIFACTS / "figures" / "fig5_studio_impact_search.png", 6.72,
        "Live RepoLens Studio analytical workflows on pallets/click. (a) 3-hop Change Impact trace on src/click/core.py (83 impacted files, 19 covering tests, 38 at Hop 1). (b) Intelligent Code Search showing HYBRID_RRF ranking for 'parse command line option' with Exact/BM25F/1-Hop/PPR attribution.",
        5,
    )

    # ---------- VI. LIMITATIONS & THREATS TO VALIDITY ----------
    add_styled_p(doc, "Heading 1", "Limitations and Threats to Validity")
    add_rich_body(doc, [
        ("Internal and Construct Validity: ", {"bold": True}),
        ("Zero human relevance judgments (", {}), ("bench/labels/final.jsonl", {"code": True}), (") or ", {}), ("E8", {"code": True}),
        (" evidence audits have been collected yet; Exp 1 proxy queries (", {}), ("Q_doc, Q_hop", {"code": True}),
        (") measure automated docstring/caller-neighbor localization on the 16 ", {}), ("dev", {"code": True}),
        (" repositories rather than confirmatory ", {}), ("RQ-B", {"code": True}), (" human judgments. Outside Python (", {}), ("ast", {"code": True}),
        (" oracle + 26-call micro-benchmark), baseline agreements reflect cross-tool consistency rather than verified edge truth, and curated educational/rule packs in ", {}),
        ("learn/data", {"code": True}), (" remain tagged ", {}), ("draft-needs-review", {"code": True}), (". Also note ", {}),
        ("diff_stale.py", {"code": True}), (" omits C return-type declarations during fast header diffing, and ", {}), ("w", {"italic": True}), ("B0", {"sub": True}),
        ("=1.35 in ", {}), ("HYBRID_RRF", {"code": True}), (" is uncalibrated for non-identifier queries.", {})
    ])
    add_rich_body(doc, [
        ("External and Environment Validity: ", {"bold": True}),
        ("Build-free Tree-sitter parsing achieves low clean-parse rates on macro-heavy C (0.783) and C++ (0.505), leaving 60.62% of corpus calls unresolved by design, while C++ resolution (83.8% fixtures) remains experimental. Timings reflect one Windows 11 laptop comparing Python against native binaries, and optional proprietary/JVM tools (CodeQL, Semgrep, SCIP, Joern) remain unexecuted. Note further that on a separate 100-KLOC synthetic stress check (", {}),
        ("test_ui_scale.py", {"code": True}), ("), Studio ", {}), ("/ask", {"code": True}), (" p95 latency reached 501.8–531.9 ms above its 300 ms interactive budget.", {})
    ])

    # ---------- VII. CONCLUSION & FUTURE WORK ----------
    add_styled_p(doc, "Heading 1", "Conclusion and Future Work")
    add_rich_body(doc, [
        ("RepoLens demonstrates that a single deterministic, offline, non-executing ", {}), ("GraphIR", {"code": True}),
        (" with explicit per-edge epistemic statuses can unify polyglot symbol/complexity extraction (100% Python ", {}),
        ("ast", {"code": True}), (" recall, 90.9% ", {}), ("lizard", {"code": True}),
        (" agreement), bounded ", {}), ("k", {"italic": True}), ("-hop change-impact and fragility analysis, ", {}),
        ("GraphDiff", {"code": True}), (" stale-documentation tracking (F1 = 0.994), and structural retrieval (+64.3% Hit@5 on 1-hop caller queries over BM25F, breaking even at ", {}),
        ("Q* = 14.1", {"bold": True}), (" queries), while transparently surfacing where static analysis stalls (60.6% unresolved calls) and where uncalibrated fusion hurts (over-weighted ", {}),
        ("B0", {"code": True}), (" RRF). Future work will execute human-annotated ", {}), ("TRAINVAL/TEST", {"code": True}),
        (" ranking and ", {}), ("E8", {"code": True}), (" audits, replace uncalibrated ", {}), ("HYBRID_RRF", {"code": True}),
        (" weights via ", {}), ("B3/B4", {"code": True}), (" calibration and Tree-sitter signature diffing, port ingestion to native code, and benchmark on Linux against SCIP and Semgrep.", {})
    ])

    # ---------- REFERENCES (15 VERIFIED REFERENCES, IEEE-formatted with italic venues) ----------
    add_styled_p(doc, "Heading 5", "References")
    refs = [
        [("Z. Chen et al., “LocAgent: Graph-guided LLM agents for code localization,” in ", {}), ("Proc. 63rd Annu. Meeting Assoc. Comput. Linguistics (ACL)", {"italic": True}), (", 2025, arXiv:2503.09089.", {})],
        [("F. J. Fehr, P. T. Sivaprasad, L. Franceschi, and G. Zappella, “CoRet: Improved retriever for code editing,” in ", {}), ("Proc. 63rd Annu. Meeting Assoc. Comput. Linguistics (ACL)", {"italic": True}), (", 2025, arXiv:2505.24715.", {})],
        [("S. Ouyang et al., “RepoGraph: Enhancing AI software engineering with repository-level code graph,” in ", {}), ("Proc. Int. Conf. Learn. Represent. (ICLR)", {"italic": True}), (", 2025, arXiv:2410.14684.", {})],
        [("F. Yamaguchi, N. Golde, D. Arp, and K. Rieck, “Modeling and discovering vulnerabilities with code property graphs,” in ", {}), ("Proc. IEEE Symp. Security Privacy (S&P)", {"italic": True}), (", 2014, pp. 590–604, doi: 10.1109/SP.2014.44.", {})],
        [("S. Ducasse and D. Pollet, “Software architecture reconstruction: A process-oriented taxonomy,” ", {}), ("IEEE Trans. Softw. Eng.", {"italic": True}), (", vol. 35, no. 4, pp. 573–591, 2009, doi: 10.1109/TSE.2009.19.", {})],
        [("R. K. Saha, M. Lease, S. Khurshid, and D. E. Perry, “Improving bug localization using structured information retrieval,” in ", {}), ("Proc. IEEE/ACM Int. Conf. Autom. Softw. Eng. (ASE)", {"italic": True}), (", 2013, pp. 345–355, doi: 10.1109/ASE.2013.6693093.", {})],
        [("V. Salis, T. Sotiropoulos, P. Louridas, D. Spinellis, and D. Mitropoulos, “PyCG: Practical call graph generation in Python,” in ", {}), ("Proc. 43rd IEEE/ACM Int. Conf. Softw. Eng. (ICSE)", {"italic": True}), (", 2021, pp. 1646–1657, doi: 10.1109/ICSE43902.2021.00146.", {})],
        [("T. J. McCabe, “A complexity measure,” ", {}), ("IEEE Trans. Softw. Eng.", {"italic": True}), (", vol. SE-2, no. 4, pp. 308–320, Dec. 1976, doi: 10.1109/TSE.1976.233837.", {})],
        [("K. Barrett et al., “A monotonic superclass linearization for Dylan,” in ", {}), ("Proc. ACM SIGPLAN OOPSLA", {"italic": True}), (", 1996, pp. 69–82, doi: 10.1145/236337.236343.", {})],
        [("S. E. Robertson and H. Zaragoza, “The probabilistic relevance framework: BM25 and beyond,” ", {}), ("Found. Trends Inf. Retr.", {"italic": True}), (", vol. 3, no. 4, pp. 333–389, 2009, doi: 10.1561/1500000019.", {})],
        [("G. V. Cormack, C. L. A. Clarke, and S. Büttcher, “Reciprocal rank fusion outperforms Condorcet and individual rank learning methods,” in ", {}), ("Proc. 32nd Int. ACM SIGIR", {"italic": True}), (", 2009, pp. 758–759, doi: 10.1145/1571941.1572114.", {})],
        [("L. Page, S. Brin, R. Motwani, and T. Winograd, “The PageRank citation ranking: Bringing order to the web,” Stanford InfoLab, Tech. Rep. 1999-66, 1999.", {})],
        [("G. Ke et al., “LightGBM: A highly efficient gradient boosting decision tree,” in ", {}), ("Adv. Neural Inf. Process. Syst. (NIPS)", {"italic": True}), (", vol. 30, 2017, pp. 3149–3157.", {})],
        [("K. Järvelin and J. Kekäläinen, “Cumulated gain-based evaluation of IR techniques,” ", {}), ("ACM Trans. Inf. Syst.", {"italic": True}), (", vol. 20, no. 4, pp. 422–446, Oct. 2002, doi: 10.1145/582415.582418.", {})],
        [("M. Brunsfeld et al., “Tree-sitter: An incremental parsing system for programming tools,” ver. 0.25.2, software. [Online]. Available: https://tree-sitter.github.io/tree-sitter/", {})],
    ]
    assert len(refs) <= 15
    for rf_runs in refs:
        p = doc.add_paragraph(style="references")
        p.paragraph_format.space_after = Pt(1.5)
        for txt, fmt in rf_runs:
            r = p.add_run(txt)
            if fmt.get("italic"):
                r.italic = True

    # Save DOCX to Downloads
    doc.save(str(OUT_DOCX))
    print("Saved DOCX:", OUT_DOCX, OUT_DOCX.stat().st_size, "bytes, refs:", len(refs))

    # Render PDF cleanly via Word COM and inspect page count & page PNGs
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    wdoc = word.Documents.Open(str(OUT_DOCX), False, True)
    wdoc.ExportAsFixedFormat(str(OUT_PDF), 17)
    wpages = wdoc.ComputeStatistics(2)
    wdoc.Close(False)
    word.Quit()

    pdf = fitz.open(str(OUT_PDF))
    print(f"Rendered PDF: {OUT_PDF} -> {len(pdf)} pages (Word stats={wpages})")
    if PAGE_IMG_DIR.exists():
        shutil.rmtree(PAGE_IMG_DIR)
    PAGE_IMG_DIR.mkdir(parents=True, exist_ok=True)
    for i, page in enumerate(pdf):
        pix = page.get_pixmap(dpi=150)
        pix.save(str(PAGE_IMG_DIR / f"page_{i+1}.png"))


if __name__ == "__main__":
    build_document()
