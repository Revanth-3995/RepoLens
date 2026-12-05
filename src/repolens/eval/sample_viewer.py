"""Task H3: Blind stratified held-out sampler and standalone HTML annotation viewer."""

from __future__ import annotations

import hashlib
import html
import json
import random
from pathlib import Path
from typing import Any

import yaml

from repolens.config import IndexConfig
from repolens.eval.corpus import load_manifest_roles
from repolens.graph.enums import EdgeKind
from repolens.pipeline import index_codebase

FORBIDDEN_BLIND_KEYS = (
    '"status":',
    '"dst_qname":',
    '"method":',
    '"reason":',
    '"candidates":',
    '"confidence":',
    '"provider":',
)


def _extract_snippet(file_path: Path, line_no: int, context_lines: int = 12) -> str:
    try:
        lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    if not lines or line_no <= 0:
        return ""
    lo = max(1, line_no - context_lines)
    hi = min(len(lines), line_no + context_lines)
    rendered = []
    for ln in range(lo, hi + 1):
        marker = ">>" if ln == line_no else "  "
        rendered.append(f"{marker} {ln:4d} | {lines[ln - 1]}")
    return "\n".join(rendered)


def build_annotation_html(items: list[dict[str, Any]], *, kind: str, seed: int) -> str:
    """Build a standalone offline HTML viewer with ZERO prediction/status/provider data."""
    payload_json = json.dumps(items, ensure_ascii=True)
    for forbidden in FORBIDDEN_BLIND_KEYS:
        if forbidden in payload_json:
            raise AssertionError(f"Blind viewer leaked forbidden field: {forbidden}")

    title = html.escape(f"RepoLens Held-Out Annotation ({kind}, seed={seed})")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title}</title>
<style>
  body {{
    font-family: system-ui, -apple-system, sans-serif;
    margin: 0; padding: 20px; background: #0f172a; color: #e2e8f0;
  }}
  .container {{ max-width: 1050px; margin: 0 auto; }}
  .card {{
    background: #1e293b; border: 1px solid #334155;
    border-radius: 10px; padding: 18px; margin-bottom: 16px;
  }}
  .meta {{
    display: flex; flex-wrap: wrap; gap: 12px;
    font-size: 13px; color: #94a3b8; margin-bottom: 12px;
  }}
  .badge {{
    background: #334155; color: #f8fafc;
    padding: 3px 8px; border-radius: 6px; font-family: monospace;
  }}
  pre {{
    background: #020617; padding: 14px; border-radius: 8px;
    overflow-x: auto; font-size: 13px; line-height: 1.45; border: 1px solid #1e293b;
  }}
  .controls {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0; }}
  button {{
    padding: 8px 14px; border-radius: 6px; border: 1px solid #475569;
    background: #334155; color: #f8fafc; cursor: pointer; font-size: 13px;
  }}
  button.active {{ background: #2563eb; border-color: #3b82f6; }}
  button.primary {{ background: #059669; border-color: #10b981; }}
  input[type="text"] {{
    width: 100%; padding: 8px; border-radius: 6px; border: 1px solid #475569;
    background: #0f172a; color: #f8fafc; box-sizing: border-box; margin-top: 6px;
  }}
</style>
</head>
<body>
<div class="container">
  <h2>{title}</h2>
  <p style="color:#94a3b8;font-size:14px;">
    Blind annotation package. Labels: EXACT, AMBIGUOUS, EXTERNAL, BUILTIN_OR_STDLIB, DYNAMIC,
    CANNOT_DETERMINE. Progress saves in browser localStorage; export annotated JSONL when done.
  </p>
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
      <div>
        Item <strong id="idxLabel">1 / {len(items)}</strong>
        <span id="doneCount" class="badge"></span>
      </div>
      <div style="display:flex;gap:8px;">
        <button onclick="move(-1)">Prev</button>
        <button onclick="move(1)">Next</button>
        <button class="primary" onclick="exportJsonl()">Download Annotated JSONL</button>
      </div>
    </div>
    <div id="meta" class="meta"></div>
    <pre id="snippet"></pre>
    <div class="controls" id="labelButtons"></div>
    <label style="font-size:13px;">Expected Target Qualified Name (optional for EXACT/AMBIGUOUS):
      <input type="text" id="targetInput" oninput="saveField('gold_target', this.value)" />
    </label>
    <label style="font-size:13px;display:block;margin-top:8px;">Annotator Notes:
      <input type="text" id="notesInput" oninput="saveField('notes', this.value)" />
    </label>
  </div>
</div>
<script>
const ITEMS = {payload_json};
const KEY = "repolens_annot_{kind}_{seed}";
const LABELS = [
  "EXACT", "AMBIGUOUS", "EXTERNAL", "BUILTIN_OR_STDLIB", "DYNAMIC", "CANNOT_DETERMINE"
];
let cur = 0;
const saved = JSON.parse(localStorage.getItem(KEY) || "{{}}");
ITEMS.forEach(it => {{ if (saved[it.item_id]) Object.assign(it, saved[it.item_id]); }});

function render() {{
  if (!ITEMS.length) return;
  const it = ITEMS[cur];
  document.getElementById("idxLabel").textContent = (cur + 1) + " / " + ITEMS.length;
  const done = ITEMS.filter(x => x.gold_label).length;
  document.getElementById("doneCount").textContent = done + "/" + ITEMS.length + " labeled";
  document.getElementById("meta").innerHTML =
    `<span class="badge">${{it.repo}}</span>` +
    `<span class="badge">${{it.language}}</span>` +
    `<span class="badge">${{it.src_file}}:${{it.src_line}}</span>` +
    `<span class="badge">src=${{it.src_qname}}</span>` +
    `<span class="badge">target=${{it.target_name}}</span>` +
    (it.in_overlap ? `<span class="badge">overlap(A+B)</span>` : "");
  document.getElementById("snippet").textContent = it.code_snippet || "(source unavailable)";
  document.getElementById("targetInput").value = it.gold_target || "";
  document.getElementById("notesInput").value = it.notes || "";
  const box = document.getElementById("labelButtons");
  box.innerHTML = "";
  LABELS.forEach(lbl => {{
    const b = document.createElement("button");
    b.textContent = lbl;
    if (it.gold_label === lbl) b.className = "active";
    b.onclick = () => {{ saveField("gold_label", lbl); render(); }};
    box.appendChild(b);
  }});
}}
function saveField(field, val) {{
  const it = ITEMS[cur];
  it[field] = val;
  saved[it.item_id] = {{
    gold_label: it.gold_label || "",
    gold_target: it.gold_target || "",
    notes: it.notes || ""
  }};
  localStorage.setItem(KEY, JSON.stringify(saved));
}}
function move(delta) {{ cur = Math.max(0, Math.min(ITEMS.length - 1, cur + delta)); render(); }}
function exportJsonl() {{
  const txt = ITEMS.map(x => JSON.stringify(x)).join("\\n") + "\\n";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([txt], {{ type: "application/jsonl" }}));
  a.download = "annotated_{kind}_{seed}.jsonl";
  a.click();
}}
render();
</script>
</body>
</html>
"""


def generate_blind_sample(
    *,
    manifest_path: Path,
    repos_dir: Path,
    out_jsonl: Path,
    kind: str = "calls",
    seed: int = 20260101,
    per_language: int = 15,
    overlap_fraction: float = 0.25,
    out_html: Path | None = None,
    work_dir: Path | None = None,
) -> dict[str, Any]:
    """Generate stratified blind annotation package strictly from held-out corpus repos."""
    if kind not in ("calls", "imports", "tests"):
        raise ValueError(f"Unsupported sample kind '{kind}'")

    roles = load_manifest_roles(manifest_path)
    entries = yaml.safe_load(manifest_path.read_text(encoding="utf-8")).get("repos", [])
    heldout_by_lang: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        name = str(entry["name"])
        if roles.get(name) != "heldout":
            continue
        lang = str(entry["primary_language"])
        if (repos_dir / name).is_dir():
            heldout_by_lang.setdefault(lang, []).append(entry)

    target_kind = {
        "calls": EdgeKind.CALLS,
        "imports": EdgeKind.IMPORTS,
        "tests": EdgeKind.TESTS,
    }[kind]

    rng = random.Random(seed)
    tmp_root = work_dir or (out_jsonl.parent / ".sample_tmp")
    tmp_root.mkdir(parents=True, exist_ok=True)
    sampled_items: list[dict[str, Any]] = []

    for lang, repo_entries in sorted(heldout_by_lang.items()):
        pool: list[dict[str, Any]] = []
        for entry in sorted(repo_entries, key=lambda x: str(x["name"])):
            rname = str(entry["name"])
            rdir = repos_dir / rname
            cached_db = tmp_root / rname / "repolens.db"
            if cached_db.is_file():
                from repolens.store import SQLiteStore

                with SQLiteStore(cached_db) as store:
                    graph_obj = store.load_graph()
            else:
                res = index_codebase(
                    IndexConfig(
                        target_path=rdir,
                        out_dir=tmp_root / rname,
                        providers=("native",),
                    )
                )
                graph_obj = res.graph
            nodes_by_id = {n.id: n for n in graph_obj.nodes}
            files_by_id = {f.id: f for f in graph_obj.files}
            for e in sorted(graph_obj.edges, key=lambda x: x.id):
                if e.kind != target_kind:
                    continue
                src_n = nodes_by_id.get(e.src)
                if src_n is None:
                    continue
                if kind in ("calls", "imports") and src_n.language != lang:
                    continue
                f_id = e.call_site.file_id if e.call_site else src_n.file_id
                frec = files_by_id.get(f_id) if f_id else None
                if frec is None:
                    continue
                ln = e.call_site.start_line if e.call_site else (src_n.start_line or 1)
                col = e.call_site.start_col if e.call_site else (src_n.start_col or 0)
                end_ln = e.call_site.end_line if e.call_site else (src_n.end_line or ln)
                raw_key = f"{kind}:{rname}:{e.id}"
                item_id = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:16]
                pool.append(
                    {
                        "item_id": item_id,
                        "edge_id": e.id,
                        "repo": rname,
                        "language": lang,
                        "kind": kind,
                        "src_file": frec.repo_rel_path,
                        "src_line": ln,
                        "src_col": col,
                        "end_line": end_ln,
                        "src_qname": src_n.qualified_name,
                        "target_name": e.target_name or "",
                        "code_snippet": "",
                        "in_overlap": False,
                        "annotator_slots": ["A"],
                        "gold_label": "",
                        "gold_target": "",
                        "notes": "",
                    }
                )
        if not pool:
            continue
        k = min(per_language, len(pool))
        chosen = rng.sample(pool, k)
        for item in chosen:
            item["code_snippet"] = _extract_snippet(
                repos_dir / str(item["repo"]) / str(item["src_file"]),
                int(item["src_line"]),
            )
        n_ov = round(overlap_fraction * len(chosen))
        for idx in range(n_ov):
            chosen[idx]["in_overlap"] = True
            chosen[idx]["annotator_slots"] = ["A", "B"]
        sampled_items.extend(chosen)

    sampled_items.sort(key=lambda x: (str(x["language"]), str(x["repo"]), str(x["item_id"])))
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    jsonl_text = "\n".join(json.dumps(it, ensure_ascii=True) for it in sampled_items)
    if jsonl_text:
        jsonl_text += "\n"
    for forbidden in FORBIDDEN_BLIND_KEYS:
        if forbidden in jsonl_text:
            raise AssertionError(f"Blind JSONL leaked forbidden key: {forbidden}")
    out_jsonl.write_text(jsonl_text, encoding="utf-8")

    html_path = out_html or out_jsonl.with_suffix(".html")
    html_txt = build_annotation_html(sampled_items, kind=kind, seed=seed)
    html_path.write_text(html_txt, encoding="utf-8")

    return {
        "kind": kind,
        "seed": seed,
        "total_items": len(sampled_items),
        "overlap_items": sum(1 for it in sampled_items if it["in_overlap"]),
        "languages": sorted({str(it["language"]) for it in sampled_items}),
        "jsonl_path": str(out_jsonl),
        "html_path": str(html_path),
    }
