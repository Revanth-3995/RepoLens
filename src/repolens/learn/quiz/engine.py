"""C1: Deterministic predict-then-reveal quiz generators, seeded distractors, Leitner sessions."""

from __future__ import annotations

import hashlib
import random
from pathlib import Path
from typing import Any

from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind, ParseStatus
from repolens.graph.ir import GraphIR, NodeRecord
from repolens.learn.architecture import detect_technology_profile, infer_layers
from repolens.learn.explain_file import classify_file_roles
from repolens.learn.explain_function import detect_side_effects

GENERATORS = (
    "predict_callee",
    "predict_caller",
    "predict_return_behavior",
    "predict_file_layer",
    "predict_file_role",
    "predict_side_effect",
    "predict_import_target",
    "predict_test_link",
    "predict_complexity_hotspot",
    "predict_inheritance",
    "predict_entry_point",
    "predict_tech_category",
)


def _qid(gen: str, subject: str, answer: str) -> str:
    return hashlib.sha256(f"{gen}|{subject}|{answer}".encode()).hexdigest()[:16]


def _pick_options(
    rng: random.Random,
    correct: str,
    pool: list[str],
    k: int = 4,
) -> tuple[list[str], int] | None:
    distractors = sorted({p for p in pool if p and p != correct})
    if not distractors:
        return None
    rng.shuffle(distractors)
    chosen = [correct] + distractors[: k - 1]
    if len(chosen) < 2:
        return None
    rng.shuffle(chosen)
    return chosen, chosen.index(correct)


def generate_quiz_pool(
    graph: GraphIR,
    *,
    seed: int = 42,
    root_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Generate deterministic predict-then-reveal questions from `graph`."""
    rng = random.Random(seed)
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    metrics_by_nid = {m.node_id: m for m in graph.function_metrics}

    clean_file_ids = {
        f.id for f in graph.files if f.parse_status == ParseStatus.PARSED
    }
    func_nodes = [
        n
        for n in sorted(graph.nodes, key=lambda x: (x.file_id or "", x.start_line or 0, x.qualified_name))
        if n.kind in (NodeKind.FUNCTION,)
        and n.file_id in clean_file_ids
    ]
    all_func_names = [n.qualified_name for n in func_nodes]
    all_file_paths = [f.repo_rel_path for f in sorted(graph.files, key=lambda x: x.repo_rel_path)]

    questions: list[dict[str, Any]] = []

    def _add(
        gen: str,
        prompt: str,
        correct: str,
        distractor_pool: list[str],
        *,
        explanation: str,
        file_path: str,
        line: int,
        subject: str,
        provenance: str = "STATIC_INFERENCE",
    ) -> None:
        picked = _pick_options(rng, correct, distractor_pool)
        if picked is None:
            return
        options, idx = picked
        questions.append(
            {
                "question_id": _qid(gen, subject, correct),
                "generator": gen,
                "prompt": prompt,
                "options": options,
                "correct_index": idx,
                "correct_answer": correct,
                "explanation": explanation,
                "file": file_path,
                "line": int(line),
                "subject": subject,
                "provenance": provenance,
                "edge_status": "resolved",
            }
        )

    # 1. predict_callee & 2. predict_caller (RESOLVED only, clean files only)
    resolved_calls: list[tuple[NodeRecord, NodeRecord, int]] = []
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind != EdgeKind.CALLS or e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        src_nd = nodes_by_id.get(e.src)
        dst_nd = nodes_by_id.get(e.dst)
        if not src_nd or not dst_nd:
            continue
        if src_nd.file_id not in clean_file_ids or dst_nd.file_id not in clean_file_ids:
            continue
        if src_nd.id == dst_nd.id:
            continue
        ln = e.call_site.start_line if e.call_site else src_nd.start_line
        resolved_calls.append((src_nd, dst_nd, ln))

    seen_callee_src: set[str] = set()
    seen_caller_dst: set[str] = set()
    for src_nd, dst_nd, ln in resolved_calls:
        sf = files_by_id.get(src_nd.file_id)
        df = files_by_id.get(dst_nd.file_id)
        if src_nd.id not in seen_callee_src and len(seen_callee_src) < 6:
            seen_callee_src.add(src_nd.id)
            _add(
                "predict_callee",
                f"Which internal function does `{src_nd.qualified_name}` directly call (line {ln})?",
                dst_nd.qualified_name,
                [x for x in all_func_names if x != src_nd.qualified_name],
                explanation=f"Resolved CALLS edge from `{src_nd.qualified_name}` to `{dst_nd.qualified_name}` at `{sf.repo_rel_path if sf else ''}:{ln}`.",
                file_path=sf.repo_rel_path if sf else "",
                line=ln,
                subject=src_nd.qualified_name,
            )
        if dst_nd.id not in seen_caller_dst and len(seen_caller_dst) < 6:
            seen_caller_dst.add(dst_nd.id)
            _add(
                "predict_caller",
                f"Which function directly calls `{dst_nd.qualified_name}`?",
                src_nd.qualified_name,
                [x for x in all_func_names if x != dst_nd.qualified_name],
                explanation=f"`{src_nd.qualified_name}` calls `{dst_nd.qualified_name}` at `{sf.repo_rel_path if sf else ''}:{ln}`.",
                file_path=df.repo_rel_path if df else "",
                line=dst_nd.start_line,
                subject=dst_nd.qualified_name,
            )

    # 3. predict_return_behavior (from function_metrics return_count)
    ret_buckets = ["0 (void / implicit None)", "1 return point", "2+ return points (early exits)"]
    for fn in func_nodes[:12]:
        fm = metrics_by_nid.get(fn.id)
        f = files_by_id.get(fn.file_id)
        if not fm or not f:
            continue
        if fm.return_count == 0:
            ans = ret_buckets[0]
        elif fm.return_count == 1:
            ans = ret_buckets[1]
        else:
            ans = ret_buckets[2]
        _add(
            "predict_return_behavior",
            f"Before reading `{fn.qualified_name}` completely, how many return exit points does it have?",
            ans,
            ret_buckets,
            explanation=f"Static AST count: `{fn.qualified_name}` has `return_count={fm.return_count}`.",
            file_path=f.repo_rel_path,
            line=fn.start_line,
            subject=fn.qualified_name,
            provenance="EXTRACTED_FACT",
        )
        if sum(1 for q in questions if q["generator"] == "predict_return_behavior") >= 4:
            break

    # 4. predict_file_layer & 5. predict_file_role
    layers = infer_layers(graph)
    all_layer_names = ["presentation", "business_logic", "data_access", "infrastructure", "utilities", "tests"]
    for fp, layer in sorted(layers.get("file_layers", {}).items())[:5]:
        if layer == "unknown":
            continue
        _add(
            "predict_file_layer",
            f"Which architectural layer does `{fp}` belong to in this codebase?",
            layer,
            all_layer_names,
            explanation=f"Layer inference assigned `{fp}` to `{layer}` based on its path, imports, and symbols.",
            file_path=fp,
            line=1,
            subject=fp,
        )

    role_universe = [
        "entry point",
        "route/controller",
        "service/business logic",
        "data model/schema",
        "utility/helper",
        "configuration",
        "test",
    ]
    for f in sorted(graph.files, key=lambda x: x.repo_rel_path)[:12]:
        rlist = classify_file_roles(graph, f)
        if rlist and rlist[0]["role"] != "role unclear from structure":
            ans = str(rlist[0]["role"])
            _add(
                "predict_file_role",
                f"What structural role does `{f.repo_rel_path}` serve?",
                ans,
                role_universe,
                explanation=f"Detected role `{ans}`: {'; '.join(rlist[0].get('evidence', []))}.",
                file_path=f.repo_rel_path,
                line=1,
                subject=f.repo_rel_path,
            )
            if sum(1 for q in questions if q["generator"] == "predict_file_role") >= 4:
                break

    # 6. predict_side_effect
    se_universe = [
        "file_io",
        "network",
        "database",
        "subprocess",
        "env_config",
        "logging",
        "no detected side effects",
    ]
    base_dir = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    for fn in func_nodes[:12]:
        f = files_by_id.get(fn.file_id)
        if not f or not base_dir:
            continue
        fp = base_dir if graph.snapshot.input_kind == "single_file" else base_dir / f.repo_rel_path
        if not fp.is_file():
            continue
        lns = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        body_lines = [
            (fn.start_line + i, txt)
            for i, txt in enumerate(lns[max(0, fn.start_line - 1) : min(len(lns), fn.end_line)])
        ]
        hits = detect_side_effects(f.language, body_lines)
        ans = hits[0]["category"] if hits else "no detected side effects"
        _add(
            "predict_side_effect",
            f"What kind of external side effect (if any) is detected inside `{fn.qualified_name}`?",
            ans,
            se_universe,
            explanation=(
                f"Pattern `{hits[0]['pattern']}` matched at line {hits[0]['line']}."
                if hits
                else "No curated side-effect API pattern matched inside this function."
            ),
            file_path=f.repo_rel_path,
            line=fn.start_line,
            subject=fn.qualified_name,
        )
        if sum(1 for q in questions if q["generator"] == "predict_side_effect") >= 4:
            break

    # 7. predict_import_target (RESOLVED IMPORTS only)
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind != EdgeKind.IMPORTS or e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        sn, dn = nodes_by_id.get(e.src), nodes_by_id.get(e.dst)
        if not sn or not dn or sn.file_id == dn.file_id:
            continue
        sf, df = files_by_id.get(sn.file_id), files_by_id.get(dn.file_id)
        if not sf or not df:
            continue
        _add(
            "predict_import_target",
            f"Which internal file does `{sf.repo_rel_path}` import?",
            df.repo_rel_path,
            [p for p in all_file_paths if p != sf.repo_rel_path],
            explanation=f"Resolved IMPORTS edge from `{sf.repo_rel_path}` to `{df.repo_rel_path}`.",
            file_path=sf.repo_rel_path,
            line=e.call_site.start_line if e.call_site else 1,
            subject=sf.repo_rel_path,
        )
        if sum(1 for q in questions if q["generator"] == "predict_import_target") >= 4:
            break

    # 8. predict_test_link
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind != EdgeKind.TESTS or not e.dst:
            continue
        sn, dn = nodes_by_id.get(e.src), nodes_by_id.get(e.dst)
        if not sn or not dn:
            continue
        sf = files_by_id.get(sn.file_id)
        _add(
            "predict_test_link",
            f"Which test function statically exercises `{dn.qualified_name}`?",
            sn.qualified_name,
            [x for x in all_func_names if x != dn.qualified_name],
            explanation=f"Statically detected `TESTS` edge from `{sn.qualified_name}` to `{dn.qualified_name}`.",
            file_path=sf.repo_rel_path if sf else "",
            line=sn.start_line,
            subject=dn.qualified_name,
        )
        if sum(1 for q in questions if q["generator"] == "predict_test_link") >= 4:
            break

    # 9. predict_complexity_hotspot
    ranked_cc = sorted(
        [(metrics_by_nid[n.id].cyclomatic, n) for n in func_nodes if n.id in metrics_by_nid],
        key=lambda x: (-x[0], x[1].qualified_name),
    )
    if len(ranked_cc) >= 2:
        top_cc, top_fn = ranked_cc[0]
        tf = files_by_id.get(top_fn.file_id)
        others = [n.qualified_name for cc, n in ranked_cc[1:] if cc < top_cc]
        if others:
            _add(
                "predict_complexity_hotspot",
                "Which of these functions has the highest cyclomatic complexity in the repository?",
                top_fn.qualified_name,
                others,
                explanation=f"`{top_fn.qualified_name}` has `cyclomatic={top_cc}`, highest among compared functions.",
                file_path=tf.repo_rel_path if tf else "",
                line=top_fn.start_line,
                subject=top_fn.qualified_name,
                provenance="EXTRACTED_FACT",
            )

    # 10. predict_inheritance
    cls_names = [n.qualified_name for n in graph.nodes if n.kind == NodeKind.CLASS]
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind not in (EdgeKind.INHERITS, EdgeKind.IMPLEMENTS) or e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        sn, dn = nodes_by_id.get(e.src), nodes_by_id.get(e.dst)
        if not sn or not dn:
            continue
        sf = files_by_id.get(sn.file_id)
        _add(
            "predict_inheritance",
            f"Which base class or interface does `{sn.qualified_name}` inherit/implement?",
            dn.qualified_name,
            [c for c in cls_names if c != sn.qualified_name],
            explanation=f"Resolved `{e.kind.value}` edge from `{sn.qualified_name}` to `{dn.qualified_name}`.",
            file_path=sf.repo_rel_path if sf else "",
            line=sn.start_line,
            subject=sn.qualified_name,
        )
        if sum(1 for q in questions if q["generator"] == "predict_inheritance") >= 3:
            break

    # 11. predict_entry_point
    ep_nodes = [n for n in func_nodes if n.name in ("main", "__main__", "app", "cli", "run", "serve")]
    if ep_nodes and len(all_func_names) >= 2:
        ep = ep_nodes[0]
        ef = files_by_id.get(ep.file_id)
        _add(
            "predict_entry_point",
            "Which function acts as a primary entry point in this project?",
            ep.qualified_name,
            [x for x in all_func_names if x != ep.qualified_name],
            explanation=f"`{ep.qualified_name}` matches entry-point naming at `{ef.repo_rel_path if ef else ''}:{ep.start_line}`.",
            file_path=ef.repo_rel_path if ef else "",
            line=ep.start_line,
            subject=ep.qualified_name,
        )

    # 12. predict_tech_category
    tech = detect_technology_profile(graph, root_dir=base_dir)
    cat_universe = ["web_framework", "orm", "database", "testing", "cli", "http_client", "auth", "cache"]
    for fw in tech.get("detected_libraries", [])[:3]:
        _add(
            "predict_tech_category",
            f"What architectural category does detected dependency `{fw['name']}` belong to?",
            str(fw["category"]),
            cat_universe,
            explanation=f"`{fw['name']}` is classified as `{fw['category']}` ({fw['purpose']}).",
            file_path="",
            line=1,
            subject=str(fw["name"]),
        )

    questions.sort(key=lambda q: (q["generator"], q["question_id"]))
    return questions


def verify_quiz_generators(questions: list[dict[str, Any]]) -> dict[str, Any]:
    """Self-check quiz integrity: distinct options, valid correct_index, no ambiguous/unresolved edges."""
    errors: list[str] = []
    for q in questions:
        opts = q.get("options", [])
        idx = q.get("correct_index", -1)
        if len(opts) < 2 or len(set(opts)) != len(opts):
            errors.append(f"{q.get('question_id')}: duplicate or <2 options")
        if not (0 <= idx < len(opts)) or opts[idx] != q.get("correct_answer"):
            errors.append(f"{q.get('question_id')}: invalid correct_index")
        if q.get("edge_status") in ("ambiguous", "unresolved", "dynamic"):
            errors.append(f"{q.get('question_id')}: uses non-resolved edge")
        if not str(q.get("explanation", "")).strip():
            errors.append(f"{q.get('question_id')}: empty explanation")
    return {
        "total": len(questions),
        "generators_used": sorted({q["generator"] for q in questions}),
        "ok": len(errors) == 0,
        "errors": errors,
    }


def build_quiz_session(
    graph: GraphIR,
    *,
    store: Any | None = None,
    n: int = 5,
    mode: str = "adaptive",
    seed: int = 42,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Build a deterministic quiz session ordered by Leitner box / adaptive priority."""
    pool = generate_quiz_pool(graph, seed=seed, root_dir=root_dir)
    if store is not None and mode == "adaptive":
        prog = store.get_progress_summary()
        box_map = {
            row["question_id"]: int(row["leitner_box"])
            for row in prog.get("quiz_items", [])
            if "question_id" in row
        }
        pool.sort(key=lambda q: (box_map.get(q["question_id"], 1), q["generator"], q["question_id"]))
    selected = pool[: max(1, int(n))]
    return {
        "mode": mode,
        "seed": seed,
        "available_count": len(pool),
        "count": len(selected),
        "questions": selected,
    }
