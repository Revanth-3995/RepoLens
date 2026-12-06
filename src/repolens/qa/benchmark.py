"""Human-annotated QA benchmark lifecycle tooling (Task C)."""

from __future__ import annotations

import hashlib
import html
import json
import math
import random
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from repolens.qa.splits import guard_test_split, verify_splits_lock
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.dense import DenseIndex, detect_dense_availability
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.store import SQLiteStore

ALLOWED_CATEGORIES: tuple[str, ...] = (
    "exact_symbol",
    "behaviour_how",
    "control_flow",
    "dependency",
    "error_path",
    "test_coverage",
)


def _load_questions_raw(path: Path) -> list[dict[str, Any]]:
    if path.is_dir():
        out: list[dict[str, Any]] = []
        for p in sorted(path.glob("*.yaml")):
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            repo_default = data.get("repo", p.stem) if isinstance(data, dict) else p.stem
            qs = data.get("questions", []) if isinstance(data, dict) else data
            for q in qs:
                item = dict(q)
                item.setdefault("repo", repo_default)
                out.append(item)
        return out
    if path.suffix in (".yaml", ".yml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        qs = data.get("questions", []) if isinstance(data, dict) else data
        repo_default = data.get("repo", path.stem) if isinstance(data, dict) else path.stem
        return [{**q, "repo": q.get("repo", repo_default)} for q in qs]
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def init_question_stubs(
    benchmark_repos_path: Path = Path("bench/benchmark_repos.json"),
    out_dir: Path = Path("bench/questions"),
) -> dict[str, Any]:
    """Create empty human-authorable YAML question stubs for every selected benchmark repo."""
    bdata = json.loads(benchmark_repos_path.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[str] = []
    skipped: list[str] = []
    for r in bdata["selected"]:
        name = str(r["name"])
        lang = str(r["language"])
        p = out_dir / f"{name}.yaml"
        if p.is_file():
            skipped.append(str(p))
            continue
        header = (
            "# Human-authored benchmark questions ONLY (never AI-generated or model-extracted).\n"
            "# Allowed categories: exact_symbol | behaviour_how | control_flow\n"
            "#                     | dependency | error_path | test_coverage\n"
            "# Expected entry format inside `questions:`:\n"
            "#   - qid: <repo>_001\n"
            '#     text: "Where is ... handled?"\n'
            "#     category: behaviour_how\n"
            "#     difficulty: medium   # easy | medium | hard\n"
            '#     notes: ""\n'
        )
        body = yaml.safe_dump(
            {
                "repo": name,
                "language": lang,
                "questions": [],
            },
            sort_keys=False,
            allow_unicode=True,
        )
        p.write_text(header + body, encoding="utf-8")
        created.append(str(p))
    return {"created": len(created), "existing": len(skipped), "out_dir": str(out_dir)}


def validate_questions(
    questions_path: Path = Path("bench/questions"),
    *,
    require_nonempty: bool = False,
) -> dict[str, Any]:
    """Validate schema, unique qids, categories, and lengths on question files."""
    files = sorted(questions_path.glob("*.yaml")) if questions_path.is_dir() else [questions_path]
    errors: list[str] = []
    seen_qids: set[str] = set()
    seen_texts: set[tuple[str, str]] = set()
    total_q = 0
    nonempty_files = 0

    for fp in files:
        if not fp.is_file():
            errors.append(f"Missing questions file: {fp}")
            continue
        data = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict) or "questions" not in data:
            errors.append(f"{fp}: root must be mapping with 'questions' key")
            continue
        repo = str(data.get("repo", fp.stem))
        qs = data.get("questions", [])
        if not isinstance(qs, list):
            errors.append(f"{fp}: 'questions' must be a list")
            continue
        if qs:
            nonempty_files += 1
        elif require_nonempty:
            errors.append(f"{fp}: 'questions' is empty (require_nonempty=True)")

        for i, q in enumerate(qs):
            if not isinstance(q, dict):
                errors.append(f"{fp}[{i}]: question item must be dict")
                continue
            qid = str(q.get("qid", "")).strip()
            text = str(q.get("text", "")).strip()
            cat = str(q.get("category", "")).strip()
            if not qid:
                errors.append(f"{fp}[{i}]: missing qid")
            elif qid in seen_qids:
                errors.append(f"{fp}[{i}]: duplicate qid '{qid}'")
            else:
                seen_qids.add(qid)
            if len(text) < 8:
                errors.append(f"{fp}[{i}] ({qid}): question text too short (<8 chars)")
            tkey = (repo, text.lower())
            if tkey in seen_texts:
                errors.append(f"{fp}[{i}] ({qid}): duplicate question text in {repo}")
            seen_texts.add(tkey)
            if cat and cat not in ALLOWED_CATEGORIES:
                errors.append(
                    f"{fp}[{i}] ({qid}): invalid category '{cat}'; allowed={ALLOWED_CATEGORIES}"
                )
            total_q += 1

    return {
        "valid": len(errors) == 0,
        "files_checked": len(files),
        "files_with_questions": nonempty_files,
        "total_questions": total_q,
        "errors": errors,
    }


def _load_qrels_map(qrels_path: Path) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    if not qrels_path.is_file():
        return out
    for raw in qrels_path.read_text(encoding="utf-8").splitlines():
        parts = raw.strip().split()
        if len(parts) >= 4:
            out.setdefault(parts[0], {})[parts[2]] = int(parts[3])
    return out


def qa_status_dashboard(
    *,
    benchmark_repos_path: Path = Path("bench/benchmark_repos.json"),
    splits_path: Path = Path("bench/splits.json"),
    questions_dir: Path = Path("bench/questions"),
    qrels_path: Path = Path("bench/qrels/qrels.txt"),
    dbs_dir: Path = Path("bench/dbs"),
) -> dict[str, Any]:
    """Compute per-repo progress dashboard across all 30 benchmark repositories."""
    bdata = json.loads(benchmark_repos_path.read_text(encoding="utf-8"))
    splits = json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    test_set = set(splits.get("test", []))
    folds = splits.get("folds", {})
    qrels = _load_qrels_map(qrels_path)

    rows: list[dict[str, Any]] = []
    for r in bdata["selected"]:
        name = str(r["name"])
        qfile = questions_dir / f"{name}.yaml"
        qs = _load_questions_raw(qfile) if qfile.is_file() else []
        judged_cnt = sum(1 for q in qs if str(q.get("qid")) in qrels)
        ml_split = "test" if name in test_set else f"train_fold_{folds.get(name, '?')}"
        has_db = (dbs_dir / name / "repolens.db").is_file()
        rows.append(
            {
                "repo": name,
                "language": r["language"],
                "ml_split": ml_split,
                "db_indexed": has_db,
                "questions_count": len(qs),
                "judged_questions": judged_cnt,
            }
        )
    return {
        "benchmark_repos": len(rows),
        "total_questions": sum(x["questions_count"] for x in rows),
        "total_judged_questions": sum(x["judged_questions"] for x in rows),
        "repos": rows,
    }


def build_annotation_pool(
    *,
    questions_path: Path,
    dbs_dir: Path,
    out_dir: Path,
    splits_path: Path = Path("bench/splits.json"),
    systems: tuple[str, ...] = ("B1", "B2", "B3", "B4", "B5"),
    top_s: int = 10,
    seed: int = 20260301,
    final: bool = False,
    log_path: Path = Path("bench/test_access.log"),
) -> dict[str, Any]:
    """Build blind shuffled union-of-top-S annotation pool with separate provenance."""
    qs = _load_questions_raw(questions_path)
    repos = sorted({str(q["repo"]) for q in qs})
    guard_test_split(
        repos, splits_path=splits_path, final=final, caller="qa pool", log_path=log_path
    )

    dense_ok, _ = detect_dense_availability()
    out_dir.mkdir(parents=True, exist_ok=True)
    blind_items: list[dict[str, Any]] = []
    provenance_rows: list[dict[str, Any]] = []

    by_repo: dict[str, list[dict[str, Any]]] = {}
    for q in qs:
        by_repo.setdefault(str(q["repo"]), []).append(q)

    for rname, r_qs in sorted(by_repo.items()):
        db_p = dbs_dir / rname / "repolens.db"
        if not db_p.is_file():
            raise FileNotFoundError(f"Missing indexed DB for '{rname}': {db_p}")
        with SQLiteStore(db_p) as store:
            graph = store.load_graph(provider="native")
        cdir = db_p.parent / "retrieval_cache"
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=cdir)
        adj = FunctionGraphAdj.build(graph, idx, edge_view="native")
        didx = None
        if "B5" in systems and dense_ok:
            try:
                didx, _ = DenseIndex.load_or_build(
                    graph.snapshot.graph_hash, idx.docs, cache_dir=cdir, local_files_only=True
                )
            except Exception:
                didx = None

        for q in r_qs:
            qid = str(q["qid"])
            qtext = str(q["text"])
            cand_sys: dict[str, dict[str, int]] = {}
            for sname in systems:
                if sname.upper() == "B5" and didx is None:
                    continue
                hits, _ = run_system_query(
                    sname, idx, adj, qid, qtext, top_k=top_s, dense_index=didx
                )
                for h in hits:
                    cand_sys.setdefault(h.doc_id, {})[sname] = h.rank

            # Deterministic blind shuffle per (seed, qid) removing ALL system provenance
            cand_docs = sorted(cand_sys.keys())
            rng = random.Random(
                int.from_bytes(hashlib.sha256(f"{seed}:{qid}".encode()).digest()[:8], "big")
            )
            rng.shuffle(cand_docs)

            for pos, did in enumerate(cand_docs, start=1):
                doc = idx.docs[idx.doc_idx_by_external[did]]
                item_id = hashlib.sha256(f"{qid}:{did}".encode()).hexdigest()[:16]
                blind_items.append(
                    {
                        "item_id": item_id,
                        "qid": qid,
                        "repo": rname,
                        "language": doc.language,
                        "question": qtext,
                        "category": q.get("category", ""),
                        "blind_position": pos,
                        "doc_id": did,
                        "qualified_name": doc.qualified_name,
                        "signature": doc.signature,
                        "file": doc.repo_rel_path,
                        "start_line": doc.start_line,
                        "end_line": doc.end_line,
                        "docstring": doc.docstring[:1000],
                        "body": doc.body[:4000],
                        "relevance": None,
                        "rationale": "",
                        "rater_id": "",
                    }
                )
                provenance_rows.append(
                    {
                        "item_id": item_id,
                        "qid": qid,
                        "doc_id": did,
                        "blind_position": pos,
                        "system_ranks": cand_sys[did],
                    }
                )

    blind_path = out_dir / "blind_pool.jsonl"
    prov_path = out_dir / "provenance.private.json"
    blind_path.write_text(
        "\n".join(json.dumps(x, sort_keys=True) for x in blind_items)
        + ("\n" if blind_items else ""),
        encoding="utf-8",
    )
    prov_path.write_text(
        json.dumps(provenance_rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {
        "questions_pooled": len(qs),
        "blind_candidates": len(blind_items),
        "blind_pool": str(blind_path),
        "provenance": str(prov_path),
    }


def generate_label_pack(
    *,
    pool_jsonl: Path,
    out_dir: Path,
) -> dict[str, Any]:
    """Generate offline blind JSONL + self-contained HTML annotation viewer (no provenance)."""
    rows = [
        json.loads(line)
        for line in pool_jsonl.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    # Strip any accidental provenance keys strictly
    clean_rows = [
        {
            k: v
            for k, v in r.items()
            if k not in ("system_ranks", "score", "status", "dst", "method", "provenance")
        }
        for r in rows
    ]
    jsonl_out = out_dir / "label_pack.jsonl"
    html_out = out_dir / "label_pack.html"
    jsonl_out.write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in clean_rows) + ("\n" if clean_rows else ""),
        encoding="utf-8",
    )
    cards_data = json.dumps(clean_rows).replace("</", "<\\/")
    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>RepoLens Blind Retrieval Annotation</title>
<style>
body {{ font-family: system-ui, sans-serif; max-width: 960px; margin: 24px auto;
  padding: 0 16px; background: #f7f8fa; color: #1b1f23; }}
.bar {{ display:flex; gap:12px; align-items:center; background:#fff; padding:12px;
  border-radius:8px; border:1px solid #d0d7de; margin-bottom:16px; }}
.card {{ background:#fff; padding:16px; border-radius:8px;
  border:1px solid #d0d7de; margin-bottom:16px; }}
pre {{ background:#f6f8fa; padding:12px; border-radius:6px; overflow-x:auto;
  font-size:12.5px; line-height:1.45; }}
.btns button {{ margin-right:8px; padding:6px 14px; border-radius:6px;
  border:1px solid #8c959f; background:#fff; cursor:pointer; }}
.btns button.active {{ background:#0969da; color:#fff; border-color:#0969da; font-weight:600; }}
</style>
</head>
<body>
<h2>RepoLens Blind Annotation (0=Irrelevant, 1=Supporting, 2=Direct Evidence)</h2>
<div class="bar">
  <label>Rater ID: <input id="rater" placeholder="annotator_1"/></label>
  <span id="progress">0 / 0 graded</span>
  <button onclick="downloadJsonl()">Export Annotated JSONL</button>
</div>
<div id="root"></div>
<script>
const ITEMS = {cards_data};
function render() {{
  const root = document.getElementById('root');
  root.innerHTML = '';
  let done = 0;
  ITEMS.forEach((it, idx) => {{
    if (it.relevance !== null && it.relevance !== undefined) done++;
    const div = document.createElement('div');
    div.className = 'card';
    const docTxt = it.docstring ? it.docstring + '\\n---\\n' : '';
    const hdr = '[' + (idx+1) + '] ' + escapeHtml(it.repo) + ' :: ' + escapeHtml(it.qid);
    const meta = escapeHtml(it.file) + ':' + it.start_line + '-' + it.end_line;
    div.innerHTML = `
      <div><strong>${{hdr}}</strong> — <em>${{escapeHtml(it.question)}}</em></div>
      <div style="margin:6px 0;color:#57606a;font-size:13px">${{meta}} |
        <code>${{escapeHtml(it.qualified_name)}}</code></div>
      <pre>${{escapeHtml(docTxt)}}${{escapeHtml(it.body)}}</pre>
      <div class="btns">
        <button class="${{it.relevance===0?'active':''}}"
          onclick="setRel(${{idx}},0)">0 Irrelevant</button>
        <button class="${{it.relevance===1?'active':''}}"
          onclick="setRel(${{idx}},1)">1 Supporting</button>
        <button class="${{it.relevance===2?'active':''}}"
          onclick="setRel(${{idx}},2)">2 Direct Evidence</button>
        <input style="width:300px;margin-left:8px" placeholder="Optional rationale"
          value="${{escapeHtml(it.rationale||'')}}"
          onchange="ITEMS[${{idx}}].rationale=this.value"/>
      </div>`;
    root.appendChild(div);
  }});
  document.getElementById('progress').textContent = done + ' / ' + ITEMS.length + ' graded';
}}
function setRel(idx, val) {{ ITEMS[idx].relevance = val; render(); }}
function escapeHtml(s) {{
  return String(s||'').replace(/[&<>"']/g, c => (
    {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]
  ));
}}
function downloadJsonl() {{
  const rater = document.getElementById('rater').value || 'anonymous';
  const lines = ITEMS.map(it => JSON.stringify({{...it, rater_id: rater}})).join('\\n') + '\\n';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([lines], {{type: 'application/x-ndjson'}}));
  a.download = 'annotated_labels.jsonl';
  a.click();
}}
render();
</script>
</body>
</html>"""
    html_out.write_text(html_doc, encoding="utf-8")
    return {"items": len(clean_rows), "jsonl": str(jsonl_out), "html": str(html_out)}


def merge_labels(
    label_files: list[Path],
    *,
    out_qrels: Path,
    audit_out: Path | None = None,
) -> dict[str, Any]:
    """Validate human label JSONL(s) and emit canonical 4-column TREC qrels."""
    merged: dict[tuple[str, str], int] = {}
    audit_rows: list[dict[str, Any]] = []
    for lp in label_files:
        for raw in lp.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            obj = json.loads(raw)
            rel = obj.get("relevance")
            if rel is None:
                continue
            rel_int = int(rel)
            if rel_int not in (0, 1, 2):
                raise ValueError(f"Invalid relevance '{rel}' in {lp}; expected 0, 1, or 2")
            qid = str(obj["qid"])
            did = str(obj["doc_id"])
            merged[(qid, did)] = rel_int
            audit_rows.append(
                {
                    "qid": qid,
                    "doc_id": did,
                    "relevance": rel_int,
                    "rater_id": str(obj.get("rater_id", "")),
                    "rationale": str(obj.get("rationale", "")),
                    "source_file": str(lp),
                }
            )

    out_qrels.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(merged.items(), key=lambda kv: kv[0])
    out_qrels.write_text(
        "\n".join(f"{qid} 0 {did} {rel}" for (qid, did), rel in ordered)
        + ("\n" if ordered else ""),
        encoding="utf-8",
    )
    if audit_out is not None:
        audit_out.parent.mkdir(parents=True, exist_ok=True)
        audit_out.write_text(
            "\n".join(json.dumps(r, sort_keys=True) for r in audit_rows)
            + ("\n" if audit_rows else ""),
            encoding="utf-8",
        )
    return {
        "qrels_entries": len(ordered),
        "queries_covered": len({qid for qid, _ in ordered}),
        "out_qrels": str(out_qrels),
    }


def verify_qrels(qrels_path: Path, dbs_dir: Path) -> dict[str, Any]:
    """Verify every `doc_id` in `qrels` exists in snapshot FUNCTION universe."""
    rows = [
        line.strip().split()
        for line in qrels_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_repo_needed: dict[str, set[str]] = {}
    malformed: list[str] = []
    for parts in rows:
        if len(parts) < 4:
            malformed.append(" ".join(parts))
            continue
        qid, _zero, did, rel_s = parts[0], parts[1], parts[2], parts[3]
        if rel_s not in ("0", "1", "2"):
            malformed.append(f"bad rel {rel_s} for {qid}/{did}")
            continue
        if "@" not in did:
            malformed.append(f"malformed doc_id {did}")
            continue
        rname = did.split("@", 1)[0]
        by_repo_needed.setdefault(rname, set()).add(did)

    missing_docs: list[str] = []
    for rname, expected_ids in sorted(by_repo_needed.items()):
        db_p = dbs_dir / rname / "repolens.db"
        if not db_p.is_file():
            missing_docs.extend(sorted(expected_ids))
            continue
        with SQLiteStore(db_p) as store:
            graph = store.load_graph(provider="native")
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=db_p.parent / "retrieval_cache")
        for did in sorted(expected_ids):
            if did not in idx.doc_idx_by_external:
                missing_docs.append(did)

    return {
        "valid": len(malformed) == 0 and len(missing_docs) == 0,
        "rows_checked": len(rows),
        "malformed": malformed,
        "missing_docs": missing_docs,
    }


def compute_inter_rater_agreement(rater_a: Path, rater_b: Path) -> dict[str, Any]:
    """Compute unweighted + linearly/quadratically weighted Cohen's kappa & confusion matrix."""

    def _load(p: Path) -> dict[tuple[str, str], dict[str, Any]]:
        res: dict[tuple[str, str], dict[str, Any]] = {}
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            if o.get("relevance") is None:
                continue
            res[(str(o["qid"]), str(o["doc_id"]))] = o
        return res

    a = _load(rater_a)
    b = _load(rater_b)
    shared = sorted(set(a.keys()) & set(b.keys()))
    if not shared:
        return {"shared_items": 0, "cohen_kappa": 0.0, "weighted_kappa": 0.0, "disagreements": []}

    mat = [[0, 0, 0] for _ in range(3)]
    disagreements: list[dict[str, Any]] = []
    for key in shared:
        ra = int(a[key]["relevance"])
        rb = int(b[key]["relevance"])
        mat[ra][rb] += 1
        if ra != rb:
            disagreements.append({"qid": key[0], "doc_id": key[1], "rater_a": ra, "rater_b": rb})

    n = len(shared)
    po = sum(mat[i][i] for i in range(3)) / n
    row_m = [sum(mat[i]) / n for i in range(3)]
    col_m = [sum(mat[r][c] for r in range(3)) / n for c in range(3)]
    pe = sum(row_m[i] * col_m[i] for i in range(3))
    kappa = (po - pe) / (1.0 - pe) if pe < 1.0 else 1.0

    # Quadratic weighted kappa on {0, 1, 2}
    num = 0.0
    den = 0.0
    for i in range(3):
        for j in range(3):
            w = ((i - j) ** 2) / 4.0
            num += w * (mat[i][j] / n)
            den += w * (row_m[i] * col_m[j])
    w_kappa = 1.0 - (num / den) if den > 0.0 else 1.0

    return {
        "shared_items": n,
        "exact_agreement": round(po, 4),
        "cohen_kappa": round(kappa, 4),
        "weighted_kappa": round(w_kappa, 4),
        "confusion_matrix": mat,
        "disagreements": disagreements,
    }


def generate_adjudication_pack(
    rater_a: Path,
    rater_b: Path,
    out_dir: Path,
) -> dict[str, Any]:
    """Write blind disagreement adjudication JSONL + HTML viewer."""
    ag = compute_inter_rater_agreement(rater_a, rater_b)
    dis_keys = {(d["qid"], d["doc_id"]): d for d in ag["disagreements"]}
    by_key_info: dict[tuple[str, str], dict[str, Any]] = {}
    for line in rater_a.read_text(encoding="utf-8").splitlines():
        if line.strip():
            o = json.loads(line)
            k = (str(o["qid"]), str(o["doc_id"]))
            if k in dis_keys:
                by_key_info[k] = {**o, **dis_keys[k], "relevance": None, "adjudicator_note": ""}

    rows = [by_key_info[k] for k in sorted(by_key_info.keys())]
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_p = out_dir / "adjudicate.jsonl"
    html_p = out_dir / "adjudicate.html"
    jsonl_p.write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in rows) + ("\n" if rows else ""),
        encoding="utf-8",
    )
    html_p.write_text(
        "<html><body><h3>Disagreements ("
        + str(len(rows))
        + ")</h3><pre>"
        + html.escape(json.dumps(rows, indent=2))
        + "</pre></body></html>",
        encoding="utf-8",
    )
    return {"disagreements": len(rows), "jsonl": str(jsonl_p), "html": str(html_p)}


def compute_benchmark_stats(
    *,
    questions_path: Path,
    qrels_path: Path,
    splits_path: Path = Path("bench/splits.json"),
) -> dict[str, Any]:
    """Compute distribution statistics across splits, categories, and relevance grades."""
    qs = _load_questions_raw(questions_path)
    qrels = _load_qrels_map(qrels_path)
    splits = json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    test_set = set(splits.get("test", []))

    cat_counts = Counter(str(q.get("category", "uncategorized")) for q in qs)
    rel_counts = Counter(rel for q in qs for rel in qrels.get(str(q.get("qid")), {}).values())
    split_counts = Counter("test" if str(q.get("repo")) in test_set else "trainval" for q in qs)
    return {
        "total_questions": len(qs),
        "splits": dict(split_counts),
        "categories": dict(cat_counts),
        "relevance_grades": {str(k): v for k, v in sorted(rel_counts.items())},
        "judged_questions": sum(1 for q in qs if str(q.get("qid")) in qrels),
    }


def freeze_benchmark(
    *,
    splits_path: Path = Path("bench/splits.json"),
    questions_dir: Path = Path("bench/questions"),
    qrels_path: Path = Path("bench/qrels/qrels.txt"),
    dbs_dir: Path = Path("bench/dbs"),
    out_lock: Path = Path("bench/BENCHMARK_LOCK.json"),
) -> dict[str, Any]:
    """Validate splits, questions, and qrels cleanly and freeze SHA-256 checksums."""
    if not verify_splits_lock(splits_path):
        raise ValueError("bench/splits.json SHA-256 verification failed")
    q_val = validate_questions(questions_dir, require_nonempty=True)
    if not q_val["valid"]:
        raise ValueError(f"Question validation failed: {q_val['errors']}")
    qr_val = verify_qrels(qrels_path, dbs_dir)
    if not qr_val["valid"]:
        raise ValueError(f"Qrels validation failed: {qr_val}")

    checksums: dict[str, str] = {
        str(splits_path): hashlib.sha256(splits_path.read_bytes()).hexdigest(),
        str(qrels_path): hashlib.sha256(qrels_path.read_bytes()).hexdigest(),
    }
    for p in sorted(questions_dir.glob("*.yaml")):
        checksums[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    lock = {
        "frozen": True,
        "questions": q_val["total_questions"],
        "qrels_rows": qr_val["rows_checked"],
        "checksums": checksums,
    }
    out_lock.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return lock


def compute_statistical_power(
    *,
    sd_diff: float = 0.14,
    intra_repo_corr: float = 0.08,
    queries_per_repo: int = 8,
    alpha: float = 0.05,
    power: float = 0.80,
) -> dict[str, Any]:
    """Compute required effective queries & repos under two-sided paired cluster design."""
    # z_{1-alpha/2} = 1.96, z_{power=0.80} = 0.8416
    z_alpha = 1.95996
    z_beta = 0.84162
    if alpha == 0.01:
        z_alpha = 2.57583
    if power == 0.90:
        z_beta = 1.28155

    deff = 1.0 + (queries_per_repo - 1) * intra_repo_corr
    grid: list[dict[str, Any]] = []
    for mde in (0.02, 0.03, 0.04, 0.05, 0.06):
        n_srs = math.ceil(((z_alpha + z_beta) * sd_diff / mde) ** 2)
        n_clustered = math.ceil(n_srs * deff)
        repos_needed = math.ceil(n_clustered / queries_per_repo)
        grid.append(
            {
                "mde_ndcg10": mde,
                "unclustered_queries": n_srs,
                "design_effect": round(deff, 3),
                "required_queries": n_clustered,
                "required_repos_at_qpr": repos_needed,
            }
        )
    return {
        "sd_diff": sd_diff,
        "intra_repo_corr": intra_repo_corr,
        "queries_per_repo": queries_per_repo,
        "alpha": alpha,
        "target_power": power,
        "scenarios": grid,
    }
