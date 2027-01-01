"""B1–B3: Deterministic declarative rule engine, secret redaction, suppressions, SARIF/MD/JSON."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import FileRecord, GraphIR, NodeRecord
from repolens.learn.architecture import infer_layers
from repolens.learn.content import compute_learn_content_hash, load_all_rules

_SEVERITY_WEIGHT = {"critical": 100.0, "major": 50.0, "minor": 20.0, "info": 5.0}
_CONFIDENCE_WEIGHT = {"high": 1.0, "medium": 0.7, "low": 0.4}

_SECRET_PATTERNS = [
    re.compile(r"(ghp_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{20,}|gho_[A-Za-z0-9]{16,})"),
    re.compile(r"(AKIA[0-9A-Z]{16})"),
    re.compile(r"(sk-[A-Za-z0-9]{20,})"),
    re.compile(
        r"""(?i)(?:password|passwd|api_key|apikey|secret|token|private_key)\s*[:=]\s*(['"])([^'"\n]{6,})\1"""
    ),
]


def redact_secrets(text: str) -> str:
    """Redact secret-like tokens and credential literals from any snippet."""
    out = text
    out = re.sub(r"(ghp_|github_pat_|gho_)[A-Za-z0-9_]{8,}", r"\1[REDACTED]", out)
    out = re.sub(r"AKIA[0-9A-Z]{16}", "AKIA[REDACTED]", out)
    out = re.sub(r"sk-[A-Za-z0-9]{16,}", "sk-[REDACTED]", out)
    out = re.sub(
        r"""(?i)((?:password|passwd|api_key|apikey|secret|token|private_key)\s*[:=]\s*['"])([^'"\n]{4,})(['"])""",
        r"\1[REDACTED]\3",
        out,
    )
    return out


def _fingerprint(rule_id: str, rel_path: str, symbol: str, line: int) -> str:
    raw = f"{rule_id}|{rel_path}|{symbol}|{line}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _read_file_text(graph: GraphIR, f: FileRecord, root_dir: Path | None) -> str:
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is None:
        return ""
    fp = base if graph.snapshot.input_kind == "single_file" else base / f.repo_rel_path
    if not fp.is_file():
        return ""
    return fp.read_text(encoding="utf-8", errors="replace")


def _parse_suppressions(lines: list[str]) -> tuple[set[str], dict[int, set[str]]]:
    file_ignores: set[str] = set()
    line_ignores: dict[int, set[str]] = defaultdict(set)
    pat_file = re.compile(r"repolens:\s*ignore-file\s+([A-Z]+-\d+(?:,\s*[A-Z]+-\d+)*)")
    pat_line = re.compile(r"repolens:\s*ignore\s+([A-Z]+-\d+(?:,\s*[A-Z]+-\d+)*)")
    for idx, ln in enumerate(lines, start=1):
        if idx <= 15:
            mf = pat_file.search(ln)
            if mf:
                for rid in mf.group(1).split(","):
                    file_ignores.add(rid.strip())
        ml = pat_line.search(ln)
        if ml:
            ids = {rid.strip() for rid in ml.group(1).split(",") if rid.strip()}
            line_ignores[idx].update(ids)
            line_ignores[idx + 1].update(ids)
    return file_ignores, line_ignores


def _is_suppressed(
    rule_id: str,
    line: int,
    file_ignores: set[str],
    line_ignores: dict[int, set[str]],
) -> bool:
    if rule_id in file_ignores:
        return True
    return rule_id in line_ignores.get(line, set())


def _normalize_tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z_][A-Za-z0-9_]*|[0-9]+", text)


def _shingles(tokens: list[str], k: int = 5) -> set[tuple[str, ...]]:
    if len(tokens) < k:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def _make_finding(
    rule: dict[str, Any],
    *,
    rel_path: str,
    language: str,
    start_line: int,
    end_line: int,
    symbol: str,
    snippet: str,
    detail: str,
    callers_count: int = 0,
    suppressed: bool = False,
) -> dict[str, Any]:
    sev = str(rule.get("severity", "minor"))
    conf = str(rule.get("confidence", "medium"))
    prio = round(
        _SEVERITY_WEIGHT.get(sev, 10.0) * _CONFIDENCE_WEIGHT.get(conf, 0.5)
        + min(30.0, callers_count * 3.0),
        2,
    )
    rid = str(rule["id"])
    return {
        "fingerprint": _fingerprint(rid, rel_path, symbol, start_line),
        "rule_id": rid,
        "title": str(rule["title"]),
        "category": str(rule.get("category", "maintainability")),
        "severity": sev,
        "confidence": conf,
        "status": str(rule.get("status", "draft-needs-review")),
        "reviewed_by": list(rule.get("reviewed_by", [])),
        "file": rel_path,
        "language": language,
        "start_line": int(start_line),
        "end_line": int(end_line),
        "symbol": symbol,
        "detail": redact_secrets(detail),
        "evidence_excerpt": redact_secrets(snippet)[:300],
        "why_it_matters": str(rule.get("why_it_matters", "")),
        "how_to_improve": str(rule.get("how_to_improve", "")),
        "interview_angle": str(rule.get("interview_angle", "")),
        "false_positive_notes": str(rule.get("false_positive_notes", "")),
        "concepts": list(rule.get("concepts", [])),
        "priority_score": prio,
        "suppressed": suppressed,
        "user_status": "open",
        "label": "STATIC_INFERENCE",
    }


def analyze_findings(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
    include_suppressed: bool = False,
    categories: set[str] | None = None,
    severities: set[str] | None = None,
    exclude_noise: bool = False,
) -> dict[str, Any]:
    """Evaluate all declarative Improve rules deterministically against `graph`."""
    all_rules = load_all_rules()
    rules = list(all_rules)
    if categories:
        rules = [r for r in rules if r.get("category") in categories]
    if severities:
        rules = [r for r in rules if r.get("severity") in severities]

    def _is_noise_file(rp: str) -> bool:
        norm = rp.replace("\\", "/").lstrip("./")
        return any(norm.startswith(pr) or f"/{pr}" in norm for pr in ("corpus/", "tests/fixtures/", ".repolens_demo/", ".repolens/"))

    files_by_id = {
        f.id: f
        for f in graph.files
        if not (exclude_noise and _is_noise_file(f.repo_rel_path))
    }
    metrics_by_nid = {m.node_id: m for m in graph.function_metrics}
    callers_by_nid: Counter[str] = Counter()
    tests_by_nid: Counter[str] = Counter()
    for e in graph.edges:
        if e.dst:
            if e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED:
                callers_by_nid[e.dst] += 1
            elif e.kind == EdgeKind.TESTS:
                tests_by_nid[e.dst] += 1

    # Cache file text + suppressions once
    file_texts: dict[str, str] = {}
    file_lines: dict[str, list[str]] = {}
    file_supps: dict[str, tuple[set[str], dict[int, set[str]]]] = {}
    for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
        txt = _read_file_text(graph, f, root_dir)
        file_texts[f.id] = txt
        lns = txt.splitlines()
        file_lines[f.id] = lns
        file_supps[f.id] = _parse_suppressions(lns)

    func_nodes = [
        n
        for n in sorted(graph.nodes, key=lambda x: (x.file_id or "", x.start_line or 0, x.qualified_name))
        if n.kind in (NodeKind.FUNCTION,)
    ]
    class_nodes = [
        n
        for n in sorted(graph.nodes, key=lambda x: (x.file_id or "", x.start_line or 0, x.qualified_name))
        if n.kind == NodeKind.CLASS
    ]
    methods_by_class: dict[str, list[NodeRecord]] = defaultdict(list)
    func_by_id = {fn.id: fn for fn in func_nodes}
    class_ids = {cn.id for cn in class_nodes}
    for e in graph.edges:
        if e.kind == EdgeKind.CONTAINS and e.src in class_ids and e.dst in func_by_id:
            methods_by_class[e.src].append(func_by_id[e.dst])

    findings: list[dict[str, Any]] = []

    def _emit(
        rule: dict[str, Any],
        fid: str,
        start_line: int,
        end_line: int,
        symbol: str,
        snippet: str,
        detail: str,
        callers: int = 0,
    ) -> None:
        f = files_by_id.get(fid)
        if f is None:
            return
        langs = {str(x).lower() for x in rule.get("languages", [])}
        if langs and f.language.lower() not in langs:
            return
        fi, li = file_supps.get(fid, (set(), {}))
        supp = _is_suppressed(str(rule["id"]), start_line, fi, li)
        if supp and not include_suppressed:
            return
        findings.append(
            _make_finding(
                rule,
                rel_path=f.repo_rel_path,
                language=f.language,
                start_line=start_line,
                end_line=end_line,
                symbol=symbol,
                snippet=snippet,
                detail=detail,
                callers_count=callers,
                suppressed=supp,
            )
        )

    # Precompute repo-level analyses once when needed
    layers_info: dict[str, Any] | None = None
    dup_func_pairs: dict[str, tuple[NodeRecord, float]] = {}
    dup_block_hits: list[tuple[str, int, str, int, int]] = []

    rule_kinds = {str(r["detector"]["kind"]) for r in rules}
    if "upward_layer_dep" in rule_kinds:
        layers_info = infer_layers(graph)

    if "duplicate_functions" in rule_kinds:
        shingle_map: list[tuple[NodeRecord, set[tuple[str, ...]]]] = []
        for fn in func_nodes:
            lns = file_lines.get(fn.file_id, [])
            body = "\n".join(lns[max(0, fn.start_line - 1) : min(len(lns), fn.end_line)])
            toks = _normalize_tokens(body)
            if len(toks) >= 25:
                shingle_map.append((fn, _shingles(toks, 5)))
        for i in range(len(shingle_map)):
            n1, s1 = shingle_map[i]
            for j in range(i + 1, len(shingle_map)):
                n2, s2 = shingle_map[j]
                if not s1 or not s2:
                    continue
                inter = len(s1 & s2)
                if inter == 0:
                    continue
                jac = inter / max(1, len(s1 | s2))
                if jac >= 0.70 and n1.id not in dup_func_pairs:
                    dup_func_pairs[n1.id] = (n2, jac)

    if "duplicate_blocks" in rule_kinds:
        window = max(1, int(next((r["detector"].get("window", 8) for r in rules if r["detector"]["kind"] == "duplicate_blocks"), 8)))
        seen_win: dict[str, tuple[str, int]] = {}
        for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
            lns = [ln.strip() for ln in file_lines.get(f.id, [])]
            if len(lns) < window:
                continue
            for idx in range(len(lns) - window + 1):
                blk = lns[idx : idx + window]
                if sum(1 for x in blk if len(x) > 3 and not x.startswith(("#", "//", "/*", "*"))) < 5:
                    continue
                key = "\n".join(blk)
                if key in seen_win:
                    prev_fid, prev_ln = seen_win[key]
                    if prev_fid != f.id or abs(prev_ln - (idx + 1)) >= window:
                        dup_block_hits.append((f.id, idx + 1, prev_fid, prev_ln, window))
                        break
                else:
                    seen_win[key] = (f.id, idx + 1)

    # Evaluate each rule
    for rule in rules:
        det = rule["detector"]
        kind = str(det["kind"])
        langs = {str(x).lower() for x in rule.get("languages", [])}

        if kind == "metric_gt":
            metric_name = str(det["metric"])
            thresh = float(det["threshold"])
            for fn in func_nodes:
                fm = metrics_by_nid.get(fn.id)
                if fm is None:
                    continue
                val = getattr(fm, metric_name, None)
                if val is not None and float(val) > thresh:
                    lns = file_lines.get(fn.file_id, [])
                    snip = lns[fn.start_line - 1] if 1 <= fn.start_line <= len(lns) else fn.name
                    _emit(
                        rule,
                        fn.file_id,
                        fn.start_line,
                        fn.end_line,
                        fn.qualified_name,
                        snip,
                        f"{metric_name}={val} exceeds threshold {int(thresh)}",
                        callers=callers_by_nid[fn.id],
                    )

        elif kind == "class_methods_gt":
            thresh = int(det["threshold"])
            for cn in class_nodes:
                cnt = len(methods_by_class.get(cn.id, []))
                if cnt > thresh:
                    _emit(
                        rule,
                        cn.file_id,
                        cn.start_line,
                        cn.end_line,
                        cn.qualified_name,
                        cn.signature or cn.name,
                        f"Class defines {cnt} methods (threshold {thresh})",
                    )

        elif kind == "file_loc_gt":
            thresh = int(det["threshold"])
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.loc_code > thresh:
                    _emit(
                        rule,
                        f.id,
                        1,
                        max(1, f.loc_code),
                        f.repo_rel_path,
                        f.repo_rel_path,
                        f"File has {f.loc_code} code lines (threshold {thresh})",
                    )

        elif kind == "duplicate_functions":
            thresh = float(det.get("threshold", 0.75))
            for fn in func_nodes:
                hit = dup_func_pairs.get(fn.id)
                if hit and hit[1] >= thresh:
                    other, sim = hit
                    other_file = files_by_id.get(other.file_id)
                    other_loc = (
                        f"{other_file.repo_rel_path}:{other.start_line}"
                        if other_file
                        else other.qualified_name
                    )
                    _emit(
                        rule,
                        fn.file_id,
                        fn.start_line,
                        fn.end_line,
                        fn.qualified_name,
                        fn.signature or fn.name,
                        f"Token shingle similarity {sim:.2f} with {other.qualified_name} ({other_loc})",
                        callers=callers_by_nid[fn.id],
                    )

        elif kind == "duplicate_blocks":
            for fid, ln, pfid, pln, w in dup_block_hits:
                pf = files_by_id.get(pfid)
                lns = file_lines.get(fid, [])
                snip = "\n".join(lns[ln - 1 : ln + 2])
                _emit(
                    rule,
                    fid,
                    ln,
                    ln + w - 1,
                    f"line:{ln}",
                    snip,
                    f"{w}-line block duplicates {pf.repo_rel_path if pf else pfid}:{pln}",
                )

        elif kind == "dead_candidates":
            for fn in func_nodes:
                if fn.is_test or fn.name in ("main", "__init__", "__main__", "init"):
                    continue
                if fn.name.startswith("test_") or callers_by_nid[fn.id] > 0:
                    continue
                if fn.visibility in ("public", "exported") and not fn.name.startswith("_"):
                    continue
                _emit(
                    rule,
                    fn.file_id,
                    fn.start_line,
                    fn.end_line,
                    fn.qualified_name,
                    fn.signature or fn.name,
                    "Internal function has 0 resolved callers in the repository graph",
                )

        elif kind == "import_cycles":
            adj: dict[str, set[str]] = defaultdict(set)
            for e in graph.edges:
                if e.kind == EdgeKind.IMPORTS and e.status == EdgeStatus.RESOLVED and e.dst:
                    src_nd = next((n for n in graph.nodes if n.id == e.src), None)
                    dst_nd = next((n for n in graph.nodes if n.id == e.dst), None)
                    if src_nd and dst_nd and src_nd.file_id != dst_nd.file_id:
                        adj[src_nd.file_id].add(dst_nd.file_id)
            seen_pairs: set[tuple[str, str]] = set()
            for a, nbrs in sorted(adj.items()):
                for b in sorted(nbrs):
                    if a in adj.get(b, set()):
                        pair = (min(a, b), max(a, b))
                        if pair not in seen_pairs:
                            seen_pairs.add(pair)
                            fa, fb = files_by_id.get(a), files_by_id.get(b)
                            if fa and fb:
                                _emit(
                                    rule,
                                    a,
                                    1,
                                    1,
                                    fa.repo_rel_path,
                                    f"{fa.repo_rel_path} <-> {fb.repo_rel_path}",
                                    f"Mutual import cycle between {fa.repo_rel_path} and {fb.repo_rel_path}",
                                )

        elif kind == "upward_layer_dep" and layers_info:
            for obs in layers_info.get("observations", []):
                src_path = obs.get("src_file") or obs.get("from_file", "")
                f = next((x for x in graph.files if x.repo_rel_path == src_path), None)
                if f:
                    _emit(
                        rule,
                        f.id,
                        1,
                        1,
                        src_path,
                        f"{src_path} -> {obs.get('dst_file') or obs.get('to_file', '')}",
                        str(obs.get("observation") or obs.get("text", "Layer dependency observation")),
                    )

        elif kind == "module_missing_tests":
            tested_files = {
                files_by_id[n.file_id].repo_rel_path
                for n in func_nodes
                if tests_by_nid[n.id] > 0 and n.file_id in files_by_id
            }
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs or f.loc_code < 40:
                    continue
                low = f.repo_rel_path.lower()
                if "test" in low or f.repo_rel_path in tested_files:
                    continue
                _emit(
                    rule,
                    f.id,
                    1,
                    1,
                    f.repo_rel_path,
                    f.repo_rel_path,
                    f"Module ({f.loc_code} LOC) has no statically linked TESTS edges",
                )

        elif kind == "undocumented_hub":
            min_c = int(det.get("min_callers", 3))
            for fn in func_nodes:
                if fn.is_test or callers_by_nid[fn.id] < min_c:
                    continue
                if not (fn.docstring or "").strip():
                    _emit(
                        rule,
                        fn.file_id,
                        fn.start_line,
                        fn.end_line,
                        fn.qualified_name,
                        fn.signature or fn.name,
                        f"Called by {callers_by_nid[fn.id]} functions but lacks a docstring",
                        callers=callers_by_nid[fn.id],
                    )

        elif kind == "untested_hub":
            min_c = int(det.get("min_callers", 3))
            for fn in func_nodes:
                if fn.is_test or callers_by_nid[fn.id] < min_c:
                    continue
                if tests_by_nid[fn.id] == 0:
                    _emit(
                        rule,
                        fn.file_id,
                        fn.start_line,
                        fn.end_line,
                        fn.qualified_name,
                        fn.signature or fn.name,
                        f"Called by {callers_by_nid[fn.id]} functions with 0 linked test functions",
                        callers=callers_by_nid[fn.id],
                    )

        elif kind == "missing_public_docstring":
            for fn in func_nodes:
                if fn.is_test or fn.name.startswith("_"):
                    continue
                if fn.visibility in ("public", "exported", "") and not (fn.docstring or "").strip():
                    fm = metrics_by_nid.get(fn.id)
                    if fm and fm.loc_code >= 8:
                        _emit(
                            rule,
                            fn.file_id,
                            fn.start_line,
                            fn.end_line,
                            fn.qualified_name,
                            fn.signature or fn.name,
                            "Public function has no docstring or leading comment",
                            callers=callers_by_nid[fn.id],
                        )

        elif kind == "hardcoded_secret":
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs:
                    continue
                for idx, ln in enumerate(file_lines.get(f.id, []), start=1):
                    if any(p.search(ln) for p in _SECRET_PATTERNS):
                        _emit(
                            rule,
                            f.id,
                            idx,
                            idx,
                            f"line:{idx}",
                            ln.strip(),
                            "Potential hardcoded credential or secret token literal",
                        )

        elif kind == "line_regex":
            pat = re.compile(str(det["pattern"]))
            test_only = bool(det.get("test_only", False))
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs:
                    continue
                is_test_f = "test" in f.repo_rel_path.lower()
                if test_only and not is_test_f:
                    continue
                for idx, ln in enumerate(file_lines.get(f.id, []), start=1):
                    if pat.search(ln):
                        _emit(
                            rule,
                            f.id,
                            idx,
                            idx,
                            f"line:{idx}",
                            ln.strip(),
                            f"Matched pattern in {f.repo_rel_path}:{idx}",
                        )

        elif kind == "long_line":
            max_len = int(det.get("max_len", 120))
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs:
                    continue
                for idx, ln in enumerate(file_lines.get(f.id, []), start=1):
                    if len(ln) > max_len:
                        _emit(
                            rule,
                            f.id,
                            idx,
                            idx,
                            f"line:{idx}",
                            ln[:120],
                            f"Line length {len(ln)} exceeds {max_len} characters",
                        )
                        break

        elif kind == "empty_catch_except":
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs:
                    continue
                lns = file_lines.get(f.id, [])
                for idx, ln in enumerate(lns, start=1):
                    st = ln.strip()
                    if re.match(r"^except\b.*:\s*(pass|\.\.\.)\s*$", st) or re.match(
                        r"^except\b.*:\s*$", st
                    ) and idx < len(lns) and lns[idx].strip() in ("pass", "..."):
                        _emit(rule, f.id, idx, idx + 1, f"line:{idx}", st, "Empty except block swallows errors")
                    elif re.match(r"^(?:\}\s*)?catch\s*\([^)]*\)\s*\{\s*\}\s*$", st):
                        _emit(rule, f.id, idx, idx, f"line:{idx}", st, "Empty catch block swallows errors")

        elif kind == "unreachable_after_return":
            for fn in func_nodes:
                f = files_by_id.get(fn.file_id)
                if not f or f.language.lower() not in langs:
                    continue
                lns = file_lines.get(fn.file_id, [])
                for idx in range(fn.start_line, min(fn.end_line, len(lns))):
                    cur = lns[idx - 1]
                    nxt = lns[idx]
                    if not cur.strip() or not nxt.strip():
                        continue
                    indent_c = len(cur) - len(cur.lstrip())
                    indent_n = len(nxt) - len(nxt.lstrip())
                    if (
                        re.match(r"^\s*(?:return\b|raise\b|throw\b)", cur)
                        and indent_c == indent_n
                        and not re.match(r"^\s*(?:except\b|elif\b|else:|finally:|catch\b|\}|case\b)", nxt)
                        and not nxt.strip().startswith(("#", "//", "/*"))
                    ):
                        _emit(
                            rule,
                            fn.file_id,
                            idx + 1,
                            idx + 1,
                            fn.qualified_name,
                            nxt.strip(),
                            f"Statement immediately follows unconditional exit at line {idx}",
                        )
                        break

        elif kind == "elif_chain_gt":
            thresh = int(det.get("threshold", 4))
            for fn in func_nodes:
                f = files_by_id.get(fn.file_id)
                if not f or f.language.lower() not in langs:
                    continue
                lns = file_lines.get(fn.file_id, [])
                body = lns[max(0, fn.start_line - 1) : min(len(lns), fn.end_line)]
                cnt = sum(1 for x in body if re.match(r"^\s*(?:elif\b|else\s+if\b)", x))
                if cnt > thresh:
                    _emit(
                        rule,
                        fn.file_id,
                        fn.start_line,
                        fn.end_line,
                        fn.qualified_name,
                        fn.signature or fn.name,
                        f"Branch chain has {cnt} elif/else-if clauses (threshold {thresh})",
                    )

        elif kind == "blocking_in_async":
            for fn in func_nodes:
                f = files_by_id.get(fn.file_id)
                if not f or f.language.lower() not in langs:
                    continue
                lns = file_lines.get(fn.file_id, [])
                body_lns = lns[max(0, fn.start_line - 1) : min(len(lns), fn.end_line)]
                if not body_lns or "async " not in body_lns[0]:
                    continue
                for off, ln in enumerate(body_lns):
                    if re.search(r"\b(time\.sleep|requests\.(get|post|put|delete)|fs\.readFileSync)\b", ln):
                        _emit(
                            rule,
                            fn.file_id,
                            fn.start_line + off,
                            fn.start_line + off,
                            fn.qualified_name,
                            ln.strip(),
                            "Synchronous blocking call inside async function",
                        )
                        break

        elif kind == "call_in_loop":
            pats = [str(p) for p in det.get("patterns", [])]
            for fn in func_nodes:
                f = files_by_id.get(fn.file_id)
                if not f or f.language.lower() not in langs:
                    continue
                lns = file_lines.get(fn.file_id, [])
                in_loop = False
                loop_indent = -1
                for idx in range(fn.start_line, min(fn.end_line, len(lns)) + 1):
                    ln = lns[idx - 1]
                    st = ln.strip()
                    ind = len(ln) - len(ln.lstrip())
                    if re.match(r"^(?:for|while)\b", st):
                        in_loop = True
                        loop_indent = ind
                    elif in_loop and st and ind <= loop_indent and not st.startswith("}"):
                        in_loop = False
                    if in_loop and any(p in ln for p in pats):
                        _emit(
                            rule,
                            fn.file_id,
                            idx,
                            idx,
                            fn.qualified_name,
                            st,
                            "I/O or query call inside loop body (potential N+1 pattern)",
                        )
                        break

        elif kind == "resource_without_cleanup":
            for fn in func_nodes:
                f = files_by_id.get(fn.file_id)
                if not f or f.language.lower() not in langs:
                    continue
                lns = file_lines.get(fn.file_id, [])
                body = "\n".join(lns[max(0, fn.start_line - 1) : min(len(lns), fn.end_line)])
                if f.language.lower() == "python":
                    if re.search(r"=\s*open\(", body) and "with open(" not in body and ".close(" not in body:
                        _emit(rule, fn.file_id, fn.start_line, fn.end_line, fn.qualified_name, fn.name, "`open()` called without `with` or `.close()`")
                elif f.language.lower() in ("c", "cpp") and (
                    re.search(r"\b(?:malloc|calloc|fopen)\s*\(", body)
                    and not re.search(r"\b(?:free|fclose)\s*\(", body)
                ):
                    _emit(rule, fn.file_id, fn.start_line, fn.end_line, fn.qualified_name, fn.name, "Resource allocation without matching release in function")

        elif kind == "test_no_assertions":
            for fn in func_nodes:
                f = files_by_id.get(fn.file_id)
                if not f or f.language.lower() not in langs:
                    continue
                if not (fn.is_test or fn.name.startswith("test_")):
                    continue
                lns = file_lines.get(fn.file_id, [])
                body = "\n".join(lns[max(0, fn.start_line - 1) : min(len(lns), fn.end_line)])
                if not re.search(r"\b(assert|expect|assertEquals|assertEqual|t\.Error|t\.Fatal|CHECK|REQUIRE)\b", body):
                    _emit(rule, fn.file_id, fn.start_line, fn.end_line, fn.qualified_name, fn.name, "Test function contains no recognized assertion call")

        elif kind == "commented_out_code":
            min_lns = int(det.get("min_lines", 4))
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs:
                    continue
                streak = 0
                start_ln = 1
                for idx, ln in enumerate(file_lines.get(f.id, []), start=1):
                    st = ln.strip()
                    if (st.startswith("#") or st.startswith("//")) and re.search(r"[=(){};]|def |return ", st):
                        if streak == 0:
                            start_ln = idx
                        streak += 1
                    else:
                        if streak >= min_lns:
                            _emit(rule, f.id, start_ln, idx - 1, f"line:{start_ln}", st, f"{streak} consecutive lines look like commented-out code")
                            break
                        streak = 0

        elif kind == "repeated_magic_number":
            min_cnt = int(det.get("min_count", 3))
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs:
                    continue
                txt = file_texts.get(f.id, "")
                nums = [n for n in re.findall(r"(?<![A-Za-z0-9_])([2-9][0-9]{1,}|[1-9][0-9]{2,})(?![A-Za-z0-9_])", txt)]
                counts = Counter(nums)
                for num, cnt in sorted(counts.items()):
                    if cnt >= min_cnt:
                        _emit(rule, f.id, 1, 1, f.repo_rel_path, num, f"Magic number `{num}` appears {cnt} times")
                        break

        elif kind == "mixed_naming_in_file":
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() not in langs:
                    continue
                names = [n.name for n in func_nodes if n.file_id == f.id and not n.name.startswith("_")]
                snake = sum(1 for nm in names if "_" in nm and nm == nm.lower())
                camel = sum(1 for nm in names if "_" not in nm and any(c.isupper() for c in nm[1:]))
                if snake >= 2 and camel >= 2:
                    _emit(rule, f.id, 1, 1, f.repo_rel_path, f.repo_rel_path, f"Mixed snake_case ({snake}) and camelCase ({camel}) function names")

        elif kind == "unused_import":
            for f in sorted(files_by_id.values(), key=lambda x: x.repo_rel_path):
                if f.language.lower() != "python":
                    continue
                lns = file_lines.get(f.id, [])
                full = "\n".join(lns)
                for idx, ln in enumerate(lns, start=1):
                    m = re.match(r"^\s*import\s+([A-Za-z_][A-Za-z0-9_]*)\s*$", ln)
                    if m:
                        sym = m.group(1)
                        if len(re.findall(rf"\b{re.escape(sym)}\b", full)) <= 1:
                            _emit(rule, f.id, idx, idx, sym, ln.strip(), f"Imported module `{sym}` appears unused in file")
                            break

        elif kind == "unused_param":
            for fn in func_nodes:
                f = files_by_id.get(fn.file_id)
                if not f or f.language.lower() not in langs or fn.is_test:
                    continue
                m = re.search(r"\(([^)]*)\)", fn.signature or "")
                if not m or not m.group(1).strip():
                    continue
                lns = file_lines.get(fn.file_id, [])
                body = "\n".join(lns[max(0, fn.start_line) : min(len(lns), fn.end_line)])
                if not body.strip():
                    continue
                for raw_p in m.group(1).split(","):
                    p = raw_p.strip().split(":")[0].split("=")[0].strip().lstrip("*")
                    if not p or p in ("self", "cls", "this", "_") or p.startswith("_"):
                        continue
                    if not re.search(rf"\b{re.escape(p)}\b", body):
                        _emit(rule, fn.file_id, fn.start_line, fn.end_line, fn.qualified_name, fn.signature or fn.name, f"Parameter `{p}` is not referenced in function body")
                        break

    findings.sort(
        key=lambda x: (-float(x["priority_score"]), str(x["rule_id"]), str(x["file"]), int(x["start_line"]), str(x["fingerprint"]))
    )

    by_sev = Counter(f["severity"] for f in findings)
    by_cat = Counter(f["category"] for f in findings)
    checklist = build_vibe_checklist(graph, findings)
    return {
        "rules_version": "1.0.0",
        "rules_hash": compute_learn_content_hash(),
        "rules_count": len(all_rules),
        "total_findings": len(findings),
        "by_severity": dict(sorted(by_sev.items())),
        "by_category": dict(sorted(by_cat.items())),
        "findings": findings,
        "vibe_checklist": checklist,
    }


def build_vibe_checklist(graph: GraphIR, findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deterministic pre-interview checklist over graph + findings (never claims AI detection)."""
    def _item(cid: str, title: str, rule_prefixes: tuple[str, ...], advice: str) -> dict[str, Any]:
        hits = [f for f in findings if any(f["rule_id"].startswith(p) for p in rule_prefixes)]
        return {
            "id": cid,
            "title": title,
            "status": "attention" if hits else "passed",
            "finding_count": len(hits),
            "top_fingerprints": [h["fingerprint"] for h in hits[:5]],
            "advice": advice,
        }

    return [
        _item("chk-secrets", "No hardcoded credentials or tokens", ("SEC-001",), "Move secrets to environment variables."),
        _item("chk-errors", "Errors are handled explicitly (no silent catch)", ("ERR-",), "Log, wrap, or propagate errors instead of ignoring."),
        _item("chk-complexity", "Functions are modular and readable", ("STR-001", "STR-002", "STR-003"), "Split long or deeply nested functions before explaining them."),
        _item("chk-duplication", "Minimal copy-pasted logic", ("DUP-",), "Extract shared helpers so you don't maintain two copies."),
        _item("chk-docs", "Key hub functions have docstrings", ("DOC-",), "Add brief docstrings explaining contracts and edge cases."),
        _item("chk-tests", "Core functions have tests with assertions", ("TST-", "REL-003"), "Ensure tests verify outcomes rather than just running code."),
        _item("chk-layers", "Dependencies respect module layers", ("DEP-",), "Break circular imports and avoid lower layers importing routes."),
        _item("chk-perf", "No obvious blocking or N+1 calls in loops", ("PERF-",), "Batch queries or use async I/O inside async handlers."),
    ]


def format_findings_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, sort_keys=True)


def format_findings_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# RepoLens Improve Report ({report['total_findings']} findings)",
        "",
        f"Rules version `{report['rules_version']}` (`{report['rules_hash']}`)",
        "",
        "## Fix-First Findings",
        "",
    ]
    for f in report["findings"]:
        lines.append(
            f"- **[{f['severity'].upper()}] {f['rule_id']} {f['title']}** "
            f"(`{f['file']}:{f['start_line']}`, `{f['symbol']}`) — {f['detail']}"
        )
    lines.extend(["", "## Pre-Interview Checklist", ""])
    for c in report["vibe_checklist"]:
        lines.append(f"- [{c['status'].upper()}] {c['title']} ({c['finding_count']} findings)")
    return "\n".join(lines) + "\n"


def format_findings_sarif(report: dict[str, Any]) -> str:
    rules_seen: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    sev_map = {"critical": "error", "major": "warning", "minor": "note", "info": "note"}
    for f in report["findings"]:
        rid = f["rule_id"]
        if rid not in rules_seen:
            rules_seen[rid] = {
                "id": rid,
                "name": f["title"],
                "shortDescription": {"text": f["title"]},
                "fullDescription": {"text": f["why_it_matters"]},
            }
        results.append(
            {
                "ruleId": rid,
                "level": sev_map.get(f["severity"], "note"),
                "message": {"text": f"{f['detail']} — {f['how_to_improve']}"},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": f["file"]},
                            "region": {"startLine": max(1, int(f["start_line"]))},
                        }
                    }
                ],
                "partialFingerprints": {"repolensFingerprint/v1": f["fingerprint"]},
            }
        )
    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "RepoLens",
                        "version": "0.1.0",
                        "rules": [rules_seen[k] for k in sorted(rules_seen)],
                    }
                },
                "results": results,
            }
        ],
    }
    return json.dumps(sarif, indent=2)
