"""Task C corpus selection (O1), frozen splits + 5-fold CV (O2), and test-split guardrails."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from repolens.eval.corpus import load_manifest_roles, save_manifest_and_lock
from repolens.graph.enums import NodeKind
from repolens.store import SQLiteStore

O1_QUOTAS: dict[str, int] = {
    "python": 5,
    "javascript": 4,
    "typescript": 4,
    "java": 5,
    "go": 5,
    "c": 3,
    "cpp": 4,
}

O2_TEST_QUOTAS: dict[str, int] = {
    "python": 2,
    "javascript": 1,
    "typescript": 1,
    "java": 1,
    "go": 1,
    "c": 1,
    "cpp": 1,
}


def _repo_digest_key(seed: int, lang: str, name: str) -> str:
    return hashlib.sha256(f"{seed}:{lang}:{name}".encode()).hexdigest()


def collect_repo_inventory(
    manifest_path: Path,
    *,
    corpus_stats_csv: Path | None = Path("results/phase2/corpus_stats.csv"),
    dbs_dir: Path | None = Path("bench/dbs"),
) -> list[dict[str, Any]]:
    """Gather language, eval_role, code LOC, clean_parse_rate, and function count per repo."""
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = data.get("repos", []) if isinstance(data, dict) else []
    roles = load_manifest_roles(manifest_path)

    stats_by_repo: dict[str, dict[str, str]] = {}
    if corpus_stats_csv is not None and corpus_stats_csv.is_file():
        with corpus_stats_csv.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                stats_by_repo[str(row["repo"])] = dict(row)

    out: list[dict[str, Any]] = []
    for e in entries:
        name = str(e["name"])
        lang = str(e["primary_language"])
        role = roles.get(name, str(e.get("eval_role", "dev")))
        st = stats_by_repo.get(name, {})

        loc_code = int(float(st["loc_code"])) if st.get("loc_code") else 0
        files_parsed = int(float(st["files_parsed"])) if st.get("files_parsed") else 0
        files_seen = int(float(st["files_seen"])) if st.get("files_seen") else 0
        files_partial = int(float(st["files_partial"])) if st.get("files_partial") else 0
        nodes_count = int(float(st["nodes_count"])) if st.get("nodes_count") else 0

        if st.get("clean_parse_rate"):
            clean_rate = float(st["clean_parse_rate"])
        elif files_seen > 0:
            # Approximate clean ratio cleanly from parsed vs seen; exact from DB when present
            clean_rate = round(max(0.0, files_parsed - files_partial) / max(1, files_seen), 4)
        else:
            clean_rate = 0.0

        func_count = nodes_count // 3
        if dbs_dir is not None and (dbs_dir / name / "repolens.db").is_file():
            with SQLiteStore(dbs_dir / name / "repolens.db") as store:
                snap = store.load_snapshot()
                fn_row = store.connection.execute(
                    "SELECT COUNT(*) FROM nodes WHERE snapshot_id = ? AND kind = ?",
                    (snap.id, NodeKind.FUNCTION.value),
                ).fetchone()
                func_count = int(fn_row[0]) if fn_row else func_count
                stats = store.get_stats() if hasattr(store, "get_stats") else None
                _ = stats
                c_row = store.connection.execute(
                    """
                    SELECT
                        SUM(loc_code) AS lc,
                        COUNT(*) AS cs,
                        SUM(CASE WHEN parse_status = 'parsed' THEN 1 ELSE 0 END) AS cp
                    FROM files
                    WHERE snapshot_id = ? AND tier >= 1 AND parse_status != 'skipped'
                    """,
                    (snap.id,),
                ).fetchone()
                if c_row and c_row["cs"]:
                    loc_code = int(c_row["lc"] or loc_code)
                    clean_rate = round(int(c_row["cp"] or 0) / int(c_row["cs"]), 4)

        out.append(
            {
                "name": name,
                "url": e["url"],
                "pinned_commit": e.get("pinned_commit", "unverified"),
                "licence": e.get("licence", "unverified"),
                "language": lang,
                "eval_role": role,
                "loc_code": loc_code,
                "clean_parse_rate": clean_rate,
                "func_count": func_count,
                "in_loc_band": 5000 <= loc_code <= 100000,
                "meets_quality_pref": clean_rate >= 0.9 and func_count >= 200,
            }
        )
    return out


def select_benchmark_corpus(
    manifest_path: Path = Path("corpus/manifest.yaml"),
    *,
    corpus_stats_csv: Path | None = Path("results/phase2/corpus_stats.csv"),
    dbs_dir: Path | None = Path("bench/dbs"),
    seed: int = 20260301,
    out_path: Path | None = Path("bench/benchmark_repos.json"),
) -> dict[str, Any]:
    """Select 30 benchmark repos (O1) deterministically respecting quotas and O2 constraints."""
    inv = collect_repo_inventory(manifest_path, corpus_stats_csv=corpus_stats_csv, dbs_dir=dbs_dir)
    by_lang: dict[str, list[dict[str, Any]]] = {}
    for item in inv:
        by_lang.setdefault(item["language"], []).append(item)

    def _loc_dist(loc: int) -> int:
        if loc < 5000:
            return 5000 - loc
        if loc > 100000:
            return loc - 100000
        return 0

    selected: list[dict[str, Any]] = []
    relaxed_notes: list[str] = []

    for lang, quota in O1_QUOTAS.items():
        pool = list(by_lang.get(lang, []))
        # Rank within language: (1) inside 5k-100k LOC band, (2) clean>=0.9 & funcs>=200,
        # (3) smallest LOC band overshoot if fallback needed, (4) seeded SHA-256 hash
        pool.sort(
            key=lambda r: (
                0 if r["in_loc_band"] else 1,
                0 if r["meets_quality_pref"] else 1,
                _loc_dist(int(r["loc_code"])),
                _repo_digest_key(seed, lang, str(r["name"])),
            )
        )
        chosen = pool[:quota]
        # Ensure selected slice contains at least O2_TEST_QUOTAS[lang] eligible heldout candidates
        need_heldout = O2_TEST_QUOTAS[lang]
        eligible = [
            r
            for r in chosen
            if r["eval_role"] == "heldout" and (lang != "c" or int(r["func_count"]) >= 200)
        ]
        if len(eligible) < need_heldout:
            rem_held = [
                r
                for r in pool[quota:]
                if r["eval_role"] == "heldout" and (lang != "c" or int(r["func_count"]) >= 200)
            ]
            while len(eligible) < need_heldout and rem_held:
                # Replace the last non-eligible item cleanly
                swap_out_idx = next(
                    (i for i in range(len(chosen) - 1, -1, -1) if chosen[i] not in eligible),
                    None,
                )
                if swap_out_idx is None:
                    break
                replacement = rem_held.pop(0)
                chosen[swap_out_idx] = replacement
                eligible.append(replacement)

        for r in chosen:
            if not r["in_loc_band"]:
                relaxed_notes.append(
                    f"{r['name']} ({lang}, loc_code={r['loc_code']}) selected as "
                    f"closest fallback to [5k,100k] to fulfill quota={quota}"
                )
        selected.extend(chosen)

    selected_names = {r["name"] for r in selected}
    weak_only = sorted(r["name"] for r in inv if r["name"] not in selected_names)
    payload: dict[str, Any] = {
        "seed": seed,
        "quotas": dict(O1_QUOTAS),
        "selected_count": len(selected),
        "weak_only_count": len(weak_only),
        "selected": sorted(selected, key=lambda r: (r["language"], r["name"])),
        "weak_only": weak_only,
        "notes": relaxed_notes,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def freeze_ml_splits(
    benchmark_repos_path: Path = Path("bench/benchmark_repos.json"),
    manifest_path: Path = Path("corpus/manifest.yaml"),
    lock_path: Path = Path("corpus/manifest.lock.json"),
    *,
    seed: int = 20260301,
    n_folds: int = 5,
    out_splits_path: Path = Path("bench/splits.json"),
) -> dict[str, Any]:
    """Create frozen O2 TEST (8 heldout) + 5-fold stratified TRAINVAL (22) + WEAK_ONLY (12)."""
    bdata = json.loads(benchmark_repos_path.read_text(encoding="utf-8"))
    selected: list[dict[str, Any]] = bdata["selected"]
    weak_only: list[str] = list(bdata["weak_only"])

    # Step 1: Draw exact 8 TEST repos strictly from eval_role == 'heldout'
    test_repos: list[dict[str, Any]] = []
    by_lang: dict[str, list[dict[str, Any]]] = {}
    for r in selected:
        by_lang.setdefault(str(r["language"]), []).append(r)

    for lang, t_need in O2_TEST_QUOTAS.items():
        cands = [
            r
            for r in by_lang.get(lang, [])
            if r["eval_role"] == "heldout" and (lang != "c" or int(r["func_count"]) >= 200)
        ]
        cands.sort(
            key=lambda r: (
                0 if r.get("in_loc_band", True) else 1,
                _repo_digest_key(seed, f"test:{lang}", str(r["name"])),
            )
        )
        if len(cands) < t_need:
            raise RuntimeError(
                f"Cannot satisfy O2 test quota={t_need} for {lang}: "
                f"only {len(cands)} eligible heldout repos"
            )
        test_repos.extend(cands[:t_need])

    test_names = {r["name"] for r in test_repos}
    trainval = [r for r in selected if r["name"] not in test_names]

    # Step 2: Stratify 22 TRAINVAL repos across 5 repo-grouped folds balanced by language
    trainval_sorted = sorted(
        trainval,
        key=lambda r: (
            str(r["language"]),
            _repo_digest_key(seed, f"fold:{r['language']}", str(r["name"])),
        ),
    )
    folds: dict[str, int] = {}
    for i, r in enumerate(trainval_sorted):
        folds[str(r["name"])] = i % n_folds

    fold_members: dict[str, list[str]] = {
        str(f): sorted(rn for rn, fv in folds.items() if fv == f) for f in range(n_folds)
    }

    core_payload = {
        "seed": seed,
        "n_folds": n_folds,
        "test": sorted(test_names),
        "trainval": sorted(str(r["name"]) for r in trainval),
        "weak_only": sorted(weak_only),
        "folds": dict(sorted(folds.items())),
        "fold_members": fold_members,
        "test_details": [
            {
                "name": r["name"],
                "language": r["language"],
                "eval_role": r["eval_role"],
                "loc_code": r["loc_code"],
                "func_count": r["func_count"],
            }
            for r in sorted(test_repos, key=lambda x: (x["language"], x["name"]))
        ],
    }
    lock_sha = hashlib.sha256(json.dumps(core_payload, sort_keys=True).encode("utf-8")).hexdigest()
    splits_doc = {**core_payload, "splits_sha256": lock_sha}

    out_splits_path.parent.mkdir(parents=True, exist_ok=True)
    out_splits_path.write_text(
        json.dumps(splits_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    # Update corpus/manifest.yaml & manifest.lock.json ml_split honestly
    manifest_raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = (
        manifest_raw.get("repos", []) if isinstance(manifest_raw, dict) else []
    )
    updated: list[dict[str, Any]] = []
    for e in entries:
        nm = str(e["name"])
        item = dict(e)
        if nm in test_names:
            item["ml_split"] = "test"
            item.pop("ml_fold", None)
        elif nm in folds:
            item["ml_split"] = "train"
            item["ml_fold"] = int(folds[nm])
        else:
            item["ml_split"] = "weak_only"
            item.pop("ml_fold", None)
        updated.append(item)
    save_manifest_and_lock(manifest_path, lock_path, updated)
    return splits_doc


def verify_splits_lock(splits_path: Path = Path("bench/splits.json")) -> bool:
    """Verify SHA-256 lock on bench/splits.json matches exact split payload."""
    data = json.loads(splits_path.read_text(encoding="utf-8"))
    recorded = str(data.get("splits_sha256", ""))
    core = {k: v for k, v in data.items() if k != "splits_sha256"}
    expected = hashlib.sha256(json.dumps(core, sort_keys=True).encode("utf-8")).hexdigest()
    return recorded == expected


def verify_test_parse_quality(
    splits_path: Path = Path("bench/splits.json"),
    benchmark_repos_path: Path = Path("bench/benchmark_repos.json"),
    *,
    min_clean_parse_rate: float = 0.2,
) -> list[dict[str, Any]]:
    """Return TEST repos below `min_clean_parse_rate` lacking an explicit documented exception."""
    splits = json.loads(splits_path.read_text(encoding="utf-8"))
    bdata = json.loads(benchmark_repos_path.read_text(encoding="utf-8"))
    selected_map = {str(r["name"]): r for r in bdata.get("selected", [])}
    exceptions = splits.get("clean_parse_exceptions", {})
    if not isinstance(exceptions, dict):
        exceptions = {}

    failures: list[dict[str, Any]] = []
    for repo_name in sorted(splits.get("test", [])):
        meta = selected_map.get(str(repo_name), {})
        rate = float(meta.get("clean_parse_rate", 0.0))
        if rate >= min_clean_parse_rate:
            continue
        exc_entry = exceptions.get(str(repo_name))
        has_valid_exc = (
            isinstance(exc_entry, dict)
            and bool(str(exc_entry.get("reason", "")).strip())
        )
        if not has_valid_exc:
            failures.append({"repo": str(repo_name), "clean_parse_rate": rate})
    return failures


def guard_test_split(
    repos: list[str] | set[str],
    *,
    splits_path: Path = Path("bench/splits.json"),
    final: bool = False,
    caller: str = "repolens",
    log_path: Path = Path("bench/test_access.log"),
) -> None:
    """Refuse operations on `ml_split=test` repos unless `--final` is set; log `--final` access."""
    if not splits_path.is_file():
        return
    data = json.loads(splits_path.read_text(encoding="utf-8"))
    test_set = set(data.get("test", []))
    touched_test = sorted(set(repos) & test_set)
    if not touched_test:
        return
    if not final:
        raise PermissionError(
            f"Refusing to touch ml_split=test repos {touched_test} in dev mode "
            "(pass `--final` to unlock)."
        )
    log_path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(
        {
            "timestamp_utc": datetime.now(tz=UTC).isoformat(),
            "caller": caller,
            "test_repos": touched_test,
        },
        sort_keys=True,
    )
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def apply_o2_fmt_amendment(
    *,
    splits_path: Path = Path("bench/splits.json"),
    benchmark_repos_path: Path = Path("bench/benchmark_repos.json"),
    manifest_path: Path = Path("corpus/manifest.yaml"),
    lock_path: Path = Path("corpus/manifest.lock.json"),
    questions_dir: Path = Path("bench/questions"),
) -> dict[str, Any]:
    """O2-AMENDMENT: swap `fmt` -> `spdlog` in TEST when zero TEST labels exist."""
    splits = json.loads(splits_path.read_text(encoding="utf-8"))
    if "fmt" not in splits.get("test", []):
        return {
            "applied": False,
            "reason": "fmt already absent from TEST",
            "test": splits.get("test", []),
        }

    # Verify zero TEST questions exist cleanly
    fmt_q = questions_dir / "fmt.yaml"
    if fmt_q.is_file():
        qdata = yaml.safe_load(fmt_q.read_text(encoding="utf-8")) or {}
        if qdata.get("questions"):
            return {"applied": False, "reason": "fmt already has human questions; keeping split"}

    bdata = json.loads(benchmark_repos_path.read_text(encoding="utf-8"))
    # Prefer another eval_role=heldout C++ repo inside the 30 benchmark repos with >=200 functions
    cands = [
        r
        for r in bdata.get("selected", [])
        if r["language"] == "cpp"
        and r["eval_role"] == "heldout"
        and r["name"] != "fmt"
        and int(r.get("func_count", 0)) >= 200
    ]
    cands.sort(key=lambda r: (-float(r.get("clean_parse_rate", 0.0)), str(r["name"])))
    if not cands:
        raise RuntimeError("No eligible held-out C++ replacement inside 30 benchmark repos")
    rep = cands[0]
    rep_name = str(rep["name"])
    rep_fold = int(splits["folds"].pop(rep_name))

    test_list = sorted([r for r in splits["test"] if r != "fmt"] + [rep_name])
    trainval_list = sorted([r for r in splits["trainval"] if r != rep_name] + ["fmt"])
    splits["folds"]["fmt"] = rep_fold
    splits["folds"] = dict(sorted(splits["folds"].items()))
    splits["fold_members"][str(rep_fold)] = sorted(
        rn for rn, fv in splits["folds"].items() if fv == rep_fold
    )
    splits["test"] = test_list
    splits["trainval"] = trainval_list
    splits["test_details"] = [
        (
            {
                "name": rep_name,
                "language": rep["language"],
                "eval_role": rep["eval_role"],
                "loc_code": rep["loc_code"],
                "func_count": rep["func_count"],
            }
            if d["name"] == "fmt"
            else d
        )
        for d in splits["test_details"]
    ]
    splits["test_details"].sort(key=lambda x: (x["language"], x["name"]))
    core = {k: v for k, v in splits.items() if k != "splits_sha256"}
    new_sha = hashlib.sha256(json.dumps(core, sort_keys=True).encode("utf-8")).hexdigest()
    splits["splits_sha256"] = new_sha
    splits_path.write_text(json.dumps(splits, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Sync corpus/manifest.yaml & manifest.lock.json
    manifest_raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = (
        manifest_raw.get("repos", []) if isinstance(manifest_raw, dict) else []
    )
    updated: list[dict[str, Any]] = []
    for e in entries:
        item = dict(e)
        if item["name"] == rep_name:
            item["ml_split"] = "test"
            item.pop("ml_fold", None)
        elif item["name"] == "fmt":
            item["ml_split"] = "train"
            item["ml_fold"] = rep_fold
        updated.append(item)
    save_manifest_and_lock(manifest_path, lock_path, updated)
    return {
        "applied": True,
        "replaced": "fmt",
        "with": rep_name,
        "fmt_new_fold": rep_fold,
        "splits_sha256": new_sha,
    }
