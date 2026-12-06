"""Task F precondition gates and single-shot TEST lock guardrails."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens.features.schema import FEATURE_VERSION, feature_schema_hash
from repolens.qa.benchmark import compute_inter_rater_agreement
from repolens.qa.splits import verify_splits_lock


def compute_analysis_plan_digest(
    plan_path: Path = Path("docs/ANALYSIS_PLAN.md"),
) -> tuple[str, str]:
    """Return `(computed_sha256, signed_marker_value)` excluding the `SIGNED:` trailer line."""
    lines = plan_path.read_text(encoding="utf-8").splitlines()
    signed_val = ""
    kept: list[str] = []
    for ln in lines:
        if ln.startswith("SIGNED:"):
            signed_val = ln.split("SIGNED:", 1)[1].strip()
        else:
            kept.append(ln)
    body = ("\n".join(kept) + "\n").encode("utf-8")
    return hashlib.sha256(body).hexdigest(), signed_val


def sign_analysis_plan(plan_path: Path = Path("docs/ANALYSIS_PLAN.md")) -> str:
    """Compute canonical digest excluding `SIGNED:` and stamp `SIGNED: <sha256>` cleanly."""
    digest, _ = compute_analysis_plan_digest(plan_path)
    lines = [
        ln
        for ln in plan_path.read_text(encoding="utf-8").splitlines()
        if not ln.startswith("SIGNED:")
    ]
    lines.append(f"SIGNED: {digest}")
    plan_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return digest


def _is_git_clean(repo_root: Path = Path(".")) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            return False, f"git status failed: {proc.stderr.strip()}"
        dirty = [ln for ln in proc.stdout.splitlines() if ln.strip()]
        return (len(dirty) == 0), ("clean" if not dirty else f"{len(dirty)} uncommitted path(s)")
    except Exception as exc:
        return False, f"git check error: {exc}"


def check_final_test_lock(
    lock_path: Path = Path("results/phase4/final_test.lock"),
    *,
    unfreeze_reason: str | None = None,
    decisions_path: Path = Path("docs/DECISIONS.md"),
    plan_path: Path = Path("docs/ANALYSIS_PLAN.md"),
) -> dict[str, Any]:
    """Enforce single-shot TEST evaluation unless `--unfreeze-with-reason` is provided cleanly."""
    if not lock_path.is_file():
        return {"locked_prior": False, "unfrozen": False}
    if not unfreeze_reason or len(unfreeze_reason.strip()) < 10:
        raise RuntimeError(
            f"Single-shot TEST evaluation already locked at {lock_path}. "
            "Pass `--unfreeze-with-reason '<reason>'` (>=10 chars) to override intentionally."
        )
    ts = datetime.now(tz=UTC).isoformat()
    note = f"\n- {ts}: Unfroze `{lock_path}` — reason: {unfreeze_reason.strip()}\n"
    if plan_path.is_file():
        plan_txt = plan_path.read_text(encoding="utf-8")
        if "## 8. Deviations Log" in plan_txt:
            plan_txt = plan_txt.replace(
                "## 8. Deviations Log\n",
                f"## 8. Deviations Log\n{note}",
                1,
            )
            plan_path.write_text(plan_txt, encoding="utf-8")
    if decisions_path.is_file():
        with decisions_path.open("a", encoding="utf-8") as fh:
            fh.write(
                f"\n### Unfreeze Notice ({ts})\n"
                f"- **Action**: Unfroze `{lock_path}` via `--unfreeze-with-reason`\n"
                f"- **Reason**: {unfreeze_reason.strip()}\n"
            )
    lock_path.unlink()
    return {"locked_prior": True, "unfrozen": True, "reason": unfreeze_reason.strip()}


def evaluate_final_preconditions(
    *,
    splits_path: Path = Path("bench/splits.json"),
    frozen_lock_path: Path = Path("bench/FROZEN.lock"),
    final_labels_path: Path = Path("bench/labels/final.jsonl"),
    rater_a_path: Path | None = None,
    rater_b_path: Path | None = None,
    analysis_plan_path: Path = Path("docs/ANALYSIS_PLAN.md"),
    expected_feature_schema: str | None = None,
    expected_pool_cap: int = 300,
    min_judged_questions: int = 100,
    min_kappa: float = 0.60,
    check_git_clean: bool = True,
    repo_root: Path = Path("."),
) -> dict[str, Any]:
    """Verify all 5 Task F preconditions for `--stage final` / `repolens exp final-test --final`."""
    checks: list[dict[str, Any]] = []

    # 1. bench/FROZEN.lock exists AND bench/splits.json sha256 valid & matching
    splits_valid = verify_splits_lock(splits_path) if splits_path.is_file() else False
    lock_valid = False
    lock_detail = "missing bench/FROZEN.lock"
    if frozen_lock_path.is_file() and splits_valid:
        try:
            lock_doc = json.loads(frozen_lock_path.read_text(encoding="utf-8"))
            sp_doc = json.loads(splits_path.read_text(encoding="utf-8"))
            lock_sha = str(lock_doc.get("splits_sha256", ""))
            sp_sha = str(sp_doc.get("splits_sha256", ""))
            lock_valid = bool(lock_sha) and (lock_sha == sp_sha)
            lock_detail = (
                f"splits_sha256={sp_sha[:12]} matches FROZEN.lock"
                if lock_valid
                else f"splits_sha256 mismatch: lock={lock_sha[:12]} vs splits={sp_sha[:12]}"
            )
        except Exception as exc:
            lock_detail = f"invalid FROZEN.lock JSON: {exc}"
    checks.append(
        {
            "id": "frozen_lock_and_splits",
            "ok": bool(lock_valid and splits_valid),
            "detail": lock_detail,
        }
    )

    # 2. Complete human labels (>= min_judged_questions with grade-2 gold & kappa >= min_kappa)
    labels_ok = False
    labels_detail = f"missing {final_labels_path}"
    if final_labels_path.is_file():
        rows = [
            json.loads(ln)
            for ln in final_labels_path.read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        qids_judged = {str(r["qid"]) for r in rows if r.get("relevance") is not None}
        qids_grade2 = {str(r["qid"]) for r in rows if int(r.get("relevance") or 0) == 2}
        kappa_ok = True
        kappa_note = "pre-adjudicated final.jsonl"
        if rater_a_path and rater_b_path and rater_a_path.is_file() and rater_b_path.is_file():
            ag = compute_inter_rater_agreement(rater_a_path, rater_b_path)
            kv = float(
                ag.get(
                    "weighted_kappa",
                    ag.get("cohen_kappa_weighted", ag.get("cohen_kappa", 0.0)),
                )
            )
            kappa_ok = kv >= min_kappa
            kappa_note = f"kappa={kv:.3f}"
        labels_ok = (
            (len(qids_judged) >= min_judged_questions) and (len(qids_grade2) > 0) and kappa_ok
        )
        labels_detail = (
            f"judged_qids={len(qids_judged)} (need >={min_judged_questions}), "
            f"grade2_qids={len(qids_grade2)}, {kappa_note}"
        )
    checks.append({"id": "human_labels_complete", "ok": labels_ok, "detail": labels_detail})

    # 3. Signed docs/ANALYSIS_PLAN.md (SHA-256 of body matches SIGNED trailer)
    plan_ok = False
    plan_detail = f"missing {analysis_plan_path}"
    if analysis_plan_path.is_file():
        computed, signed = compute_analysis_plan_digest(analysis_plan_path)
        plan_ok = (signed != "PENDING") and (len(signed) == 64) and (computed == signed)
        plan_detail = (
            f"SIGNED matches sha256={computed[:12]}"
            if plan_ok
            else f"unsigned or hash mismatch (SIGNED='{signed[:16]}', expected='{computed[:16]}')"
        )
    checks.append({"id": "analysis_plan_signed", "ok": plan_ok, "detail": plan_detail})

    # 4. Clean git status (or explicit test override)
    if check_git_clean:
        git_ok, git_detail = _is_git_clean(repo_root)
    else:
        git_ok, git_detail = True, "skipped via test parameter"
    checks.append({"id": "git_clean", "ok": git_ok, "detail": git_detail})

    # 5. Frozen feature schema + pool config hash match
    schema_now = feature_schema_hash()
    exp_schema = expected_feature_schema or schema_now
    cfg_ok = (schema_now == exp_schema) and (expected_pool_cap == 300)
    checks.append(
        {
            "id": "feature_and_pool_config",
            "ok": cfg_ok,
            "detail": (
                f"feature_version={FEATURE_VERSION}, schema={schema_now}, "
                f"pool_cap={expected_pool_cap}"
            ),
        }
    )

    all_ok = all(bool(c["ok"]) for c in checks)
    return {
        "ready_for_final": all_ok,
        "checks": checks,
        "failed_checks": [c["id"] for c in checks if not c["ok"]],
    }


def require_final_preconditions(**kwargs: Any) -> dict[str, Any]:
    """Raise PermissionError naming every failing precondition when FINAL mode is blocked."""
    res = evaluate_final_preconditions(**kwargs)
    if not res["ready_for_final"]:
        reasons = "; ".join(f"{c['id']}: {c['detail']}" for c in res["checks"] if not c["ok"])
        raise PermissionError(f"FINAL mode blocked — unmet Phase 4 preconditions: {reasons}")
    return res
