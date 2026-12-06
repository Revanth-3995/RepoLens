"""Offline blind HTML + JSONL E8 audit pack generator (Task B2, 25% dual-auditor overlap)."""

from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
from typing import Any

from repolens.evidence.render import render_bundle_markdown


def _context_block_html(title: str, ctx: dict[str, Any]) -> str:
    if not ctx.get("lines"):
        return f"<div class='ctx'><strong>{html.escape(title)}</strong>: <em>source not on disk</em></div>"
    hl = int(ctx.get("highlight_line") or 0)
    rows = []
    for ln in ctx["lines"]:
        lnum = int(ln["line"])
        cls = "line hl" if lnum == hl else "line"
        rows.append(
            f"<div class='{cls}'><span class='lnum'>{lnum:4d}</span> "
            f"<code>{html.escape(str(ln['text']))}</code></div>"
        )
    return (
        f"<div class='ctx'><div class='ctx-hdr'>{html.escape(title)} — "
        f"{html.escape(str(ctx.get('file', '')))}:{hl}</div>"
        f"<pre class='codebox'>{''.join(rows)}</pre></div>"
    )


def build_e8_audit_pack(
    *,
    sample_path: Path,
    auditor: str,
    primary_auditor: str | None = None,
    overlap: float = 0.25,
    out_dir: Path = Path("bench/audit/packs"),
    seed: int = 20260401,
) -> dict[str, Any]:
    """Emit offline self-contained HTML + JSONL audit pack for one human auditor."""
    items = [
        json.loads(ln) for ln in sample_path.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    if primary_auditor and primary_auditor.strip().lower() == auditor.strip().lower():
        raise ValueError("Second auditor must differ from primary_auditor for 25% overlap audit.")

    ordered = sorted(
        items,
        key=lambda x: hashlib.sha256(f"{seed}:pack:{x['audit_item_id']}".encode()).hexdigest(),
    )
    if primary_auditor:
        # Secondary auditor receives exact deterministic overlap fraction
        k_ov = max(1, int(round(len(ordered) * overlap))) if ordered else 0
        assigned = ordered[:k_ov]
    else:
        assigned = ordered

    out_dir.mkdir(parents=True, exist_ok=True)
    slug = auditor.strip().lower().replace(" ", "_")
    jsonl_out = out_dir / f"audit_{slug}.jsonl"
    html_out = out_dir / f"audit_{slug}.html"

    # Strip any extra provenance outside the bundle's designed display cleanly
    pack_rows: list[dict[str, Any]] = []
    for pos, it in enumerate(assigned, start=1):
        b = dict(it["bundle"])
        # Note: per O18, bundle already displays method/confidence by design ("as displayed" condition);
        # zero ground-truth labels or qrels exist in audit pack.
        pack_rows.append(
            {
                "audit_item_id": it["audit_item_id"],
                "auditor": auditor,
                "position": pos,
                "qid": it["qid"],
                "repo": it["repo"],
                "language": it["language"],
                "question": it["question"],
                "stratum": it["stratum"],
                "bundle_markdown": render_bundle_markdown(b),
                "statements": b.get("statements", []),
                "selected_path": b.get("selected_path", []),
                "edge_contexts": it.get("edge_contexts", []),
                "edge_verdicts": {},
                "statement_verdicts": {},
                "notes": "",
            }
        )

    jsonl_out.write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in pack_rows),
        encoding="utf-8",
    )

    cards_html: list[str] = []
    for it in pack_rows:
        aid = html.escape(str(it["audit_item_id"]))
        ctx_map = {c["edge_id"]: c for c in it.get("edge_contexts", [])}
        edge_blocks: list[str] = []
        for ed in it.get("selected_path", []):
            eid = str(ed["edge_id"])
            cobj = ctx_map.get(eid, {})
            edge_blocks.append(
                f"<div class='edge-card' data-edge-id='{html.escape(eid)}'>"
                f"<div><strong>Edge {html.escape(eid)}</strong>: "
                f"{html.escape(str(ed['src_label']))} -[{html.escape(str(ed['kind']))} "
                f"({html.escape(str(ed['status']))})]-&gt; {html.escape(str(ed['dst_label']))}</div>"
                f"{_context_block_html('Call Site', cobj.get('call_site_context', {}))}"
                f"{_context_block_html('Source Symbol', cobj.get('src_context', {}))}"
                f"{_context_block_html('Target Symbol', cobj.get('dst_context', {}))}"
                f"<div class='verdicts'>"
                f"<label><input type='radio' name='e_{aid}_{html.escape(eid)}' value='CORRECT'> CORRECT</label>"
                f"<label><input type='radio' name='e_{aid}_{html.escape(eid)}' value='WRONG_TARGET'> WRONG_TARGET</label>"
                f"<label><input type='radio' name='e_{aid}_{html.escape(eid)}' value='NO_SUCH_EDGE'> NO_SUCH_EDGE</label>"
                f"<label><input type='radio' name='e_{aid}_{html.escape(eid)}' value='CANNOT_DETERMINE'> CANNOT_DETERMINE</label>"
                f"</div></div>"
            )

        stmt_blocks: list[str] = []
        for st in it.get("statements", []):
            sid = html.escape(str(st["statement_id"]))
            stmt_blocks.append(
                f"<div class='stmt-card'>"
                f"<span class='badge'>{html.escape(str(st['label']))}</span> "
                f"{html.escape(str(st['text']))}"
                f"<div class='verdicts'>"
                f"<label><input type='radio' name='s_{aid}_{sid}' value='SUPPORTED'> SUPPORTED</label>"
                f"<label><input type='radio' name='s_{aid}_{sid}' value='UNSUPPORTED'> UNSUPPORTED</label>"
                f"<label><input type='radio' name='s_{aid}_{sid}' value='CANNOT_DETERMINE'> CANNOT_DETERMINE</label>"
                f"</div></div>"
            )

        cards_html.append(
            f"<section class='audit-item' id='item_{aid}' data-id='{aid}'>"
            f"<h3>#{it['position']} [{html.escape(str(it['repo']))} / {html.escape(str(it['language']))}] {aid}</h3>"
            f"<p class='q'><strong>Question:</strong> {html.escape(str(it['question']))}</p>"
            f"<pre class='bundle-md'>{html.escape(str(it['bundle_markdown']))}</pre>"
            f"<h4>Edges ({len(edge_blocks)})</h4>{''.join(edge_blocks) or '<p><em>NO_RESOLVED_PATH (0 edges)</em></p>'}"
            f"<h4>Template Statements ({len(stmt_blocks)})</h4>{''.join(stmt_blocks)}"
            f"<textarea class='note' data-note='{aid}' placeholder='Auditor notes (optional)...'></textarea>"
            f"</section>"
        )

    raw_state_json = json.dumps(
        [
            {
                "audit_item_id": r["audit_item_id"],
                "auditor": auditor,
                "qid": r["qid"],
                "repo": r["repo"],
                "language": r["language"],
                "edge_ids": [e["edge_id"] for e in r.get("selected_path", [])],
                "statement_ids": [s["statement_id"] for s in r.get("statements", [])],
            }
            for r in pack_rows
        ]
    ).replace("</", "<\\/")

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>RepoLens E8 Audit — {html.escape(auditor)}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 1.5rem; background: #fafafa; color: #1f2937; }}
header {{ position: sticky; top: 0; background: #fff; padding: 0.75rem 1rem; border: 1px solid #d1d5db; z-index: 10; display: flex; gap: 1rem; align-items: center; flex-wrap: wrap; }}
.audit-item {{ background: #fff; border: 1px solid #d1d5db; border-radius: 6px; padding: 1rem; margin: 1rem 0; }}
.bundle-md {{ background: #f3f4f6; padding: 0.75rem; white-space: pre-wrap; border-radius: 4px; font-size: 0.9rem; }}
.edge-card, .stmt-card {{ border-left: 3px solid #2563eb; padding: 0.5rem 0.75rem; margin: 0.6rem 0; background: #f9fafb; }}
.verdicts label {{ margin-right: 0.9rem; font-size: 0.9rem; }}
.codebox {{ background: #111827; color: #e5e7eb; padding: 0.5rem; overflow-x: auto; font-size: 0.82rem; border-radius: 4px; }}
.line.hl {{ background: #78350f; color: #fef3c7; }}
.lnum {{ color: #9ca3af; user-select: none; }}
.badge {{ background: #e0f2fe; color: #0369a1; padding: 0.1rem 0.35rem; border-radius: 3px; font-size: 0.78rem; font-weight: 600; }}
textarea.note {{ width: 100%; min-height: 48px; margin-top: 0.5rem; }}
</style>
</head>
<body>
<header>
  <strong>RepoLens E8 Validity Audit — Auditor: {html.escape(auditor)}</strong>
  <span id="progress">0 / {len(pack_rows)} completed</span>
  <button type="button" onclick="exportJsonl()">Export JSONL</button>
  <input type="file" id="imp" accept=".jsonl" onchange="importJsonl(event)">
</header>
<main>{"".join(cards_html)}</main>
<script>
const ITEMS = {raw_state_json};
const STORE_KEY = "repolens_e8_{html.escape(slug)}";
function saveState() {{
  const out = {{}};
  for (const it of ITEMS) {{
    const aid = it.audit_item_id;
    const ev = {{}};
    for (const eid of it.edge_ids) {{
      const chk = document.querySelector(`input[name="e_${{aid}}_${{eid}}"]:checked`);
      if (chk) ev[eid] = chk.value;
    }}
    const sv = {{}};
    for (const sid of it.statement_ids) {{
      const chk = document.querySelector(`input[name="s_${{aid}}_${{sid}}"]:checked`);
      if (chk) sv[sid] = chk.value;
    }}
    const nt = document.querySelector(`textarea[data-note="${{aid}}"]`);
    out[aid] = {{ edge_verdicts: ev, statement_verdicts: sv, notes: nt ? nt.value : "" }};
  }}
  localStorage.setItem(STORE_KEY, JSON.stringify(out));
  let done = 0;
  for (const it of ITEMS) {{
    const st = out[it.audit_item_id];
    const edgesOk = it.edge_ids.every(eid => st.edge_verdicts[eid]);
    const stmtsOk = it.statement_ids.every(sid => st.statement_verdicts[sid]);
    if (edgesOk && stmtsOk) done++;
  }}
  document.getElementById("progress").textContent = `${{done}} / ${{ITEMS.length}} completed`;
}}
document.addEventListener("change", saveState);
document.addEventListener("input", saveState);
window.addEventListener("load", () => {{
  const raw = localStorage.getItem(STORE_KEY);
  if (!raw) return;
  try {{
    const st = JSON.parse(raw);
    for (const [aid, obj] of Object.entries(st)) {{
      for (const [eid, val] of Object.entries(obj.edge_verdicts || {{}})) {{
        const el = document.querySelector(`input[name="e_${{aid}}_${{eid}}"][value="${{val}}"]`);
        if (el) el.checked = true;
      }}
      for (const [sid, val] of Object.entries(obj.statement_verdicts || {{}})) {{
        const el = document.querySelector(`input[name="s_${{aid}}_${{sid}}"][value="${{val}}"]`);
        if (el) el.checked = true;
      }}
      const nt = document.querySelector(`textarea[data-note="${{aid}}"]`);
      if (nt) nt.value = obj.notes || "";
    }}
    saveState();
  }} catch (e) {{}}
}});
function exportJsonl() {{
  saveState();
  const st = JSON.parse(localStorage.getItem(STORE_KEY) || "{{}}");
  const lines = ITEMS.map(it => JSON.stringify({{
    audit_item_id: it.audit_item_id,
    auditor: it.auditor,
    qid: it.qid,
    repo: it.repo,
    language: it.language,
    edge_verdicts: (st[it.audit_item_id] || {{}}).edge_verdicts || {{}},
    statement_verdicts: (st[it.audit_item_id] || {{}}).statement_verdicts || {{}},
    notes: (st[it.audit_item_id] || {{}}).notes || ""
  }}));
  const blob = new Blob([lines.join("\\n") + "\\n"], {{ type: "application/jsonl" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "audit_{html.escape(slug)}_completed.jsonl";
  a.click();
}}
function importJsonl(ev) {{
  const f = ev.target.files[0];
  if (!f) return;
  const rd = new FileReader();
  rd.onload = () => {{
    const st = {{}};
    for (const ln of rd.result.split(/\\r?\\n/)) {{
      if (!ln.trim()) continue;
      const obj = JSON.parse(ln);
      st[obj.audit_item_id] = {{
        edge_verdicts: obj.edge_verdicts || {{}},
        statement_verdicts: obj.statement_verdicts || {{}},
        notes: obj.notes || ""
      }};
    }}
    localStorage.setItem(STORE_KEY, JSON.stringify(st));
    location.reload();
  }};
  rd.readAsText(f);
}}
</script>
</body>
</html>
"""
    html_out.write_text(html_doc, encoding="utf-8")
    return {
        "auditor": auditor,
        "overlap_mode": bool(primary_auditor),
        "assigned_items": len(pack_rows),
        "jsonl": str(jsonl_out),
        "html": str(html_out),
    }
