"""Deterministic O17 Evidence Bundle Builder + jsonschema validation."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import jsonschema  # type: ignore[import-untyped]
import yaml

from repolens.adapters.registry import AdapterRegistry
from repolens.evidence.paths import PathStep, find_evidence_paths, node_display_label
from repolens.features.lexical import compute_lexical_context
from repolens.graph.enums import Confidence, EdgeKind, EdgeStatus, ParseStatus
from repolens.graph.ir import EdgeRecord, FileRecord, GraphIR, NodeRecord
from repolens.ingest.source_reader import SourceReader
from repolens.rank.families import family_of_feature
from repolens.retrieve.bm25 import FIELDS, RetrievalIndex

_PKG_DIR = Path(__file__).resolve().parent
_TEMPLATE_PATH = _PKG_DIR / "templates" / "en.yaml"
_SCHEMA_PATH = _PKG_DIR / "schema.json"

SCHEMA_VERSION = "1.0.0"


@lru_cache(maxsize=1)
def load_evidence_templates() -> tuple[dict[str, Any], str]:
    """Load `templates/en.yaml` and compute its canonical SHA-256 hash."""
    raw = _TEMPLATE_PATH.read_bytes()
    data = yaml.safe_load(raw.decode("utf-8"))
    thash = hashlib.sha256(raw).hexdigest()[:16]
    return dict(data), thash


@lru_cache(maxsize=1)
def load_evidence_schema() -> dict[str, Any]:
    """Load draft-2020-12 JSON schema for evidence bundles."""
    return dict(json.loads(_SCHEMA_PATH.read_text(encoding="utf-8")))


def validate_evidence_bundle(bundle: dict[str, Any]) -> None:
    """Validate `bundle` strictly against `evidence/schema.json` using `jsonschema`."""
    schema = load_evidence_schema()
    jsonschema.validate(instance=bundle, schema=schema)


def _format_statement(
    *,
    idx: int,
    template_key: str,
    confidence: str,
    fact_ids: list[str],
    fields: dict[str, Any],
) -> dict[str, Any]:
    tpls, _ = load_evidence_templates()
    spec = tpls["statements"][template_key]
    label = str(spec["label"])
    if label == "OBSERVED":
        raise AssertionError("OBSERVED statement label is reserved and unused at runtime.")
    text = str(spec["template"]).format(**fields)
    return {
        "statement_id": f"st_{idx:03d}_{template_key}",
        "template_key": template_key,
        "label": label,
        "confidence": confidence,
        "text": text,
        "fact_ids": list(fact_ids),
        "fields": dict(fields),
    }


def _read_verified_excerpt(
    graph: GraphIR,
    file_rec: FileRecord | None,
    start_byte: int,
    end_byte: int,
    fallback_text: str,
    *,
    max_lines: int = 40,
) -> tuple[str, int, bool, bool]:
    """Return `(excerpt, line_count, truncated, content_verified)` capped at `max_lines`."""
    raw_text = fallback_text
    verified = False
    if file_rec is not None and graph.snapshot.root_path:
        try:
            reader = SourceReader()
            raw_text = reader.read_text(
                graph.snapshot, file_rec, start_byte, end_byte, verify_hash=True
            )
            verified = True
        except Exception:
            verified = False

    lines = raw_text.splitlines()
    truncated = len(lines) > max_lines
    kept = lines[:max_lines]
    excerpt = "\n".join(kept)
    return excerpt, len(kept), truncated, verified


def _read_call_site_excerpt(
    graph: GraphIR,
    file_by_id: dict[str, FileRecord],
    edge: EdgeRecord,
) -> str:
    cs = edge.call_site
    if cs is None or not cs.file_id:
        return ""
    frec = file_by_id.get(cs.file_id)
    if frec is None or not graph.snapshot.root_path:
        return ""
    try:
        reader = SourceReader()
        if cs.end_byte >= cs.start_byte:
            txt = reader.read_text(
                graph.snapshot,
                frec,
                cs.start_byte,
                cs.end_byte,
                verify_hash=True,
            )
            return txt.strip()[:240]
        fp = reader.resolve_file_path(graph.snapshot, frec)
        all_lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        if cs.start_line and 1 <= cs.start_line <= len(all_lines):
            return all_lines[cs.start_line - 1].strip()[:240]
    except Exception:
        return ""
    return ""


def _resolution_depth_for_language(language: str) -> str:
    reg = AdapterRegistry()
    ad = reg.get(language.lower())
    if ad is None:
        return "none"
    depth = ad.capabilities().resolution_depth
    return depth if depth in ("full", "partial", "none") else "partial"


def _serialize_step(
    step: PathStep,
    graph: GraphIR,
    nodes_by_id: dict[str, NodeRecord],
    files_by_id: dict[str, FileRecord],
) -> dict[str, Any]:
    e = step.edge
    cs = e.call_site
    cfile = ""
    if cs is not None and cs.file_id in files_by_id:
        cfile = files_by_id[cs.file_id].repo_rel_path
    elif e.src in nodes_by_id and nodes_by_id[e.src].file_id in files_by_id:
        fid = nodes_by_id[e.src].file_id
        cfile = files_by_id[fid].repo_rel_path if fid else ""

    cand_labels = [node_display_label(cid, nodes_by_id) for cid in e.candidates[:5]]
    dst_lbl = (
        node_display_label(e.dst, nodes_by_id)
        if e.dst is not None
        else (", ".join(cand_labels) if cand_labels else (e.target_name or "<unresolved>"))
    )
    return {
        "edge_id": e.id,
        "src_node_id": e.src,
        "dst_node_id": e.dst,
        "src_label": node_display_label(e.src, nodes_by_id),
        "dst_label": dst_lbl,
        "kind": e.kind.value,
        "direction": step.direction,
        "status": e.status.value,
        "method": e.method or "syntax",
        "confidence": step.confidence.value,
        "provider": e.provider or "native",
        "is_ambiguous": e.status == EdgeStatus.AMBIGUOUS,
        "candidates": cand_labels,
        "call_site_file": cfile,
        "call_site_line": (cs.start_line if cs is not None else None),
        "call_site_excerpt": _read_call_site_excerpt(graph, files_by_id, e),
    }


def _edge_statement_for_step(
    stmt_idx: int,
    ed: dict[str, Any],
) -> dict[str, Any]:
    kind = str(ed["kind"])
    is_amb = bool(ed["is_ambiguous"])
    if is_amb:
        cands = ed.get("candidates", [])
        return _format_statement(
            idx=stmt_idx,
            template_key="call_ambiguous",
            confidence=str(ed["confidence"]),
            fact_ids=[str(ed["edge_id"])],
            fields={
                "line": ed["call_site_line"] or 0,
                "src": ed["src_label"],
                "target_name": ed["dst_label"],
                "candidate_count": len(cands),
                "candidates_preview": ", ".join(cands[:3]) or "<none>",
                "method": ed["method"],
                "confidence": ed["confidence"],
                "provider": ed["provider"],
            },
        )
    if ed["status"] in ("unresolved", "dynamic"):
        return _format_statement(
            idx=stmt_idx,
            template_key="call_unresolved",
            confidence=str(ed["confidence"]),
            fact_ids=[str(ed["edge_id"])],
            fields={
                "src": ed["src_label"],
                "target_name": ed["dst_label"],
                "line": ed["call_site_line"] or 0,
                "status": ed["status"],
                "confidence": ed["confidence"],
                "provider": ed["provider"],
            },
        )
    if kind == "imports":
        tkey = "import_edge"
        extra: dict[str, Any] = {}
    elif kind in ("inherits", "implements"):
        tkey = "inherits_implements"
        extra = {"rel_verb": kind}
    elif kind == "references":
        tkey = "reference_edge"
        extra = {}
    elif kind == "tests":
        tkey = "test_link"
        extra = {}
    else:
        tkey = "call_resolved"
        extra = {}

    fields: dict[str, Any] = {
        "src": ed["src_label"],
        "dst": ed["dst_label"],
        "line": ed["call_site_line"] or 0,
        "status": ed["status"],
        "method": ed["method"],
        "confidence": ed["confidence"],
        "provider": ed["provider"],
        **extra,
    }
    return _format_statement(
        idx=stmt_idx,
        template_key=tkey,
        confidence=str(ed["confidence"]),
        fact_ids=[str(ed["edge_id"])],
        fields=fields,
    )


def build_evidence_bundle(
    graph: GraphIR,
    index: RetrievalIndex,
    *,
    query_id: str,
    query_text: str,
    system: str,
    edge_view: str,
    target_doc_id: str,
    rank: int,
    score: float,
    model_hash: str | None = None,
    feature_contributions: dict[str, float] | None = None,
    learner_name: str | None = None,
    b2_seeds_override: list[tuple[str, float]] | None = None,
) -> dict[str, Any]:
    """Construct a schema-validated, byte-deterministic O17 evidence bundle for one result."""
    if target_doc_id not in index.doc_idx_by_external:
        raise KeyError(f"Target doc_id '{target_doc_id}' not found in RetrievalIndex")
    target_idx = index.doc_idx_by_external[target_doc_id]
    doc = index.docs[target_idx]

    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    target_node = nodes_by_id.get(doc.node_id)
    file_rec = files_by_id.get(target_node.file_id or "") if target_node else None

    tpls, tpl_hash = load_evidence_templates()

    # Lexical context + top-10 B2 seeds
    lex_ctx = compute_lexical_context(index, query_text=query_text, candidate_indices=[target_idx])
    b2_raw: dict[int, float] = lex_ctx["b2_raw"]
    if b2_seeds_override is not None:
        seeds_payload = []
        for s_rk, (s_did, s_sc) in enumerate(b2_seeds_override[:10], start=1):
            if s_did in index.doc_idx_by_external:
                sd = index.docs[index.doc_idx_by_external[s_did]]
                seeds_payload.append(
                    {
                        "rank": s_rk,
                        "doc_id": sd.doc_id,
                        "node_id": sd.node_id,
                        "qualified_name": sd.qualified_name,
                        "b2_score": round(float(s_sc), 6),
                    }
                )
    else:
        b2_ranked = sorted(
            ((i, sc) for i, sc in b2_raw.items() if sc > 0.0),
            key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
        )[:10]
        seeds_payload = [
            {
                "rank": s_rk,
                "doc_id": index.docs[i].doc_id,
                "node_id": index.docs[i].node_id,
                "qualified_name": index.docs[i].qualified_name,
                "b2_score": round(float(sc), 6),
            }
            for s_rk, (i, sc) in enumerate(b2_ranked, start=1)
        ]

    seed_node_ids = [str(s["node_id"]) for s in seeds_payload]
    path_res = find_evidence_paths(
        graph,
        seed_node_ids=seed_node_ids,
        target_node_id=doc.node_id,
        max_hops=3,
        max_alternatives=3,
    )
    selected_edges = [
        _serialize_step(st, graph, nodes_by_id, files_by_id) for st in path_res["selected_path"]
    ]
    alt_paths = [
        [_serialize_step(st, graph, nodes_by_id, files_by_id) for st in alt]
        for alt in path_res["alternative_paths"]
    ]

    start_byte = int(target_node.start_byte or 0) if target_node else 0
    end_byte = int(target_node.end_byte or 0) if target_node else 0
    excerpt, line_cnt, truncated, verified = _read_verified_excerpt(
        graph, file_rec, start_byte, end_byte, doc.body, max_lines=40
    )
    parse_status = file_rec.parse_status.value if file_rec is not None else ParseStatus.PARSED.value
    res_depth = _resolution_depth_for_language(doc.language)

    # Matched query tokens per field
    q_unique: set[str] = lex_ctx["q_unique"]
    matched_by_field: dict[str, list[str]] = {}
    matched_all_set: set[str] = set()
    for fname in FIELDS:
        ftoks = sorted(
            term
            for term in q_unique
            if any(d_i == target_idx for d_i, _ in index.field_postings[fname].get(term, ()))
        )
        matched_by_field[fname] = ftoks
        matched_all_set.update(ftoks)
    matched_all = sorted(matched_all_set)

    # Optional ML attribution summary
    ml_attr: dict[str, Any] | None = None
    if feature_contributions is not None:
        fam_totals: dict[str, float] = {}
        fam_by_feat: dict[str, str] = {}
        for feat_nm, val in sorted(feature_contributions.items()):
            try:
                fam = family_of_feature(feat_nm)
            except KeyError:
                fam = "other"
            fam_by_feat[feat_nm] = fam
            fam_totals[fam] = round(fam_totals.get(fam, 0.0) + float(val), 6)
        top5 = [
            {
                "feature": k,
                "family": fam_by_feat.get(k, "other"),
                "contribution": round(float(v), 6),
            }
            for k, v in sorted(feature_contributions.items(), key=lambda kv: (-abs(kv[1]), kv[0]))[
                :5
            ]
        ]
        ml_attr = {
            "learner": learner_name or system,
            "top_contributions": top5,
            "family_totals": fam_totals,
        }

    # Build strict template-generated statements (zero free text)
    statements: list[dict[str, Any]] = []
    caveats: list[str] = []

    def _add(stmt: dict[str, Any]) -> None:
        statements.append(stmt)

    _add(
        _format_statement(
            idx=len(statements) + 1,
            template_key="definition",
            confidence=Confidence.HIGH.value,
            fact_ids=[doc.node_id],
            fields={
                "qualified_name": doc.qualified_name,
                "language": doc.language,
                "file": doc.repo_rel_path,
                "start_line": doc.start_line,
                "end_line": doc.end_line,
                "start_byte": start_byte,
                "end_byte": end_byte,
            },
        )
    )

    # Optional parent containment fact
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind == EdgeKind.CONTAINS and e.dst == doc.node_id and e.src in nodes_by_id:
            parent_nd = nodes_by_id[e.src]
            _add(
                _format_statement(
                    idx=len(statements) + 1,
                    template_key="containment",
                    confidence=Confidence.HIGH.value,
                    fact_ids=[e.id],
                    fields={
                        "child_kind": (target_node.kind.value if target_node else "function"),
                        "child_name": doc.name,
                        "parent_kind": parent_nd.kind.value,
                        "parent_name": parent_nd.qualified_name or parent_nd.name,
                        "file": doc.repo_rel_path,
                    },
                )
            )
            break

    # Lexical statement
    fields_summary = (
        ", ".join(f"{f}({len(toks)})" for f, toks in matched_by_field.items() if toks) or "none"
    )
    _add(
        _format_statement(
            idx=len(statements) + 1,
            template_key="lexical_match",
            confidence=Confidence.HIGH.value,
            fact_ids=[doc.doc_id],
            fields={
                "fields_summary": fields_summary,
                "tokens": ", ".join(matched_all) if matched_all else "none",
                "bm25f_score": round(float(b2_raw.get(target_idx, 0.0)), 4),
            },
        )
    )

    # Path edge statements or explicit NO_RESOLVED_PATH statement
    if path_res["path_tier"] == "none":
        _add(
            _format_statement(
                idx=len(statements) + 1,
                template_key="no_resolved_path",
                confidence=Confidence.LOW.value,
                fact_ids=[doc.node_id],
                fields={"target": doc.qualified_name, "edge_view": edge_view},
            )
        )
    else:
        for ed in selected_edges:
            _add(_edge_statement_for_step(len(statements) + 1, ed))

    # ML attribution statement when learned ranker contributions exist
    if ml_attr is not None:
        top_str = ", ".join(
            f"{item['feature']}={item['contribution']:+.4f}"
            for item in ml_attr["top_contributions"]
        )
        fam_str = ", ".join(
            f"{fk}:{fv:+.4f}" for fk, fv in sorted(ml_attr["family_totals"].items())
        )
        _add(
            _format_statement(
                idx=len(statements) + 1,
                template_key="ml_attribution",
                confidence=Confidence.MEDIUM.value,
                fact_ids=[doc.doc_id],
                fields={
                    "system": system,
                    "learner": ml_attr["learner"],
                    "score": round(float(score), 4),
                    "top_features": top_str or "none",
                    "family_totals": fam_str or "none",
                },
            )
        )

    # Partial-parse warning & language capability caveat
    if file_rec is not None and file_rec.parse_status != ParseStatus.PARSED:
        warn_stmt = _format_statement(
            idx=len(statements) + 1,
            template_key="partial_file_warning",
            confidence=Confidence.HIGH.value,
            fact_ids=[file_rec.id],
            fields={"file": file_rec.repo_rel_path, "parse_status": parse_status},
        )
        _add(warn_stmt)
        caveats.append(str(warn_stmt["text"]))

    lang_cav = str(
        tpls.get("language_caveats", {}).get(
            doc.language.lower(), "Static analysis without target code execution."
        )
    )
    cav_stmt = _format_statement(
        idx=len(statements) + 1,
        template_key="capability_caveat",
        confidence=Confidence.HIGH.value,
        fact_ids=[doc.node_id],
        fields={
            "language": doc.language,
            "resolution_depth": res_depth,
            "caveat": lang_cav,
        },
    )
    _add(cav_stmt)
    caveats.append(str(cav_stmt["text"]))

    bid_raw = f"{query_id}:{doc.doc_id}:{system}:{edge_view}:{graph.snapshot.graph_hash}:{tpl_hash}"
    bundle_id = hashlib.sha256(bid_raw.encode("utf-8")).hexdigest()[:16]

    bundle: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": bundle_id,
        "query_id": query_id,
        "query_text": query_text,
        "system": system,
        "edge_view": edge_view,
        "rank": int(rank),
        "score": round(float(score), 6),
        "graph_hash": graph.snapshot.graph_hash,
        "tokenizer_hash": index.tokenizer_hash,
        "template_hash": tpl_hash,
        "model_hash": model_hash,
        "result": {
            "doc_id": doc.doc_id,
            "node_id": doc.node_id,
            "qualified_name": doc.qualified_name,
            "language": doc.language,
            "file": doc.repo_rel_path,
            "start_line": doc.start_line,
            "end_line": doc.end_line,
            "start_byte": start_byte,
            "end_byte": end_byte,
            "body_excerpt": excerpt,
            "body_line_count": line_cnt,
            "body_truncated": truncated,
            "content_verified": verified,
            "parse_status": parse_status,
            "resolution_depth": res_depth,
        },
        "seeds": seeds_payload,
        "path_tier": str(path_res["path_tier"]),
        "no_resolved_path": path_res["path_tier"] == "none",
        "selected_path": selected_edges,
        "alternative_paths": alt_paths,
        "lexical_match": {
            "bm25f_score": round(float(b2_raw.get(target_idx, 0.0)), 6),
            "matched_tokens_by_field": matched_by_field,
            "matched_tokens_all": matched_all,
        },
        "ml_attribution": ml_attr,
        "statements": statements,
        "caveats": caveats,
    }
    validate_evidence_bundle(bundle)
    return bundle
