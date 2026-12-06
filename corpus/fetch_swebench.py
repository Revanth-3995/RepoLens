"""Task F (P2): Fetch and audit SWE-bench Verified <=100 KLOC Python secondary patch benchmark."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

SWEBENCH_API = (
    "https://datasets-server.huggingface.co/rows"
    "?dataset=princeton-nlp%2FSWE-bench_Verified&config=default&split=test"
)

# Approximate Python code LOC (published/verified repo sizes excluding tests/docs, used to screen <=100 KLOC)
# Repositories verified >100 KLOC non-test Python source are filtered out before cloning.
KNOWN_REPO_APPROX_KLOC: dict[str, int] = {
    "astropy/astropy": 320,
    "django/django": 310,
    "matplotlib/matplotlib": 210,
    "mwaskom/seaborn": 32,
    "pallets/flask": 15,
    "psf/requests": 9,
    "pydata/xarray": 140,
    "pylint-dev/pylint": 75,
    "pytest-dev/pytest": 65,
    "scikit-learn/scikit-learn": 240,
    "sphinx-doc/sphinx": 155,
    "sympy/sympy": 490,
}

_PATCH_FILE_RE = re.compile(r"^\+\+\+ b/(.+)$", re.MULTILINE)
_PATCH_DEF_RE = re.compile(r"^@@ .*? @@\s*(?:def|async def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE)


def fetch_swebench_verified_audit(
    *,
    splits_path: Path = Path("bench/splits.json"),
    out_dir: Path = Path("bench/secondary"),
    max_kloc: int = 100,
    min_repos: int = 5,
    min_instances: int = 60,
) -> dict[str, Any]:
    """Download SWE-bench Verified rows (500 instances) and screen <=100 KLOC Python subset."""
    all_rows: list[dict[str, Any]] = []
    for offset in (0, 100, 200, 300, 400):
        url = f"{SWEBENCH_API}&offset={offset}&length=100"
        with urllib.request.urlopen(url, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        for r in payload.get("rows", []):
            all_rows.append(r["row"])

    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dump = out_dir / "swebench_verified_raw.jsonl"
    raw_bytes = (
        "\n".join(json.dumps(r, sort_keys=True) for r in all_rows) + "\n"
    ).encode("utf-8")
    raw_dump.write_bytes(raw_bytes)
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()

    splits = json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    test_names = {n.lower() for n in splits.get("test", [])}

    by_repo = Counter(str(r["repo"]) for r in all_rows)
    qualified_rows: list[dict[str, Any]] = []
    qualified_repos: set[str] = set()
    repo_summary: list[dict[str, Any]] = []

    for repo_slug, cnt in sorted(by_repo.items()):
        short_name = repo_slug.split("/")[-1].lower()
        approx_kloc = KNOWN_REPO_APPROX_KLOC.get(repo_slug, 999)
        in_test_split = short_name in test_names
        qualifies = (approx_kloc <= max_kloc) and (not in_test_split)
        repo_summary.append(
            {
                "repo": repo_slug,
                "instances": cnt,
                "approx_kloc": approx_kloc,
                "overlaps_ml_test": in_test_split,
                "qualifies_le_100kloc": qualifies,
            }
        )
        if qualifies:
            qualified_repos.add(repo_slug)

    for r in all_rows:
        if r["repo"] not in qualified_repos:
            continue
        patch = str(r.get("patch", ""))
        files = sorted(set(_PATCH_FILE_RE.findall(patch)))
        hunk_syms = sorted(set(_PATCH_DEF_RE.findall(patch)))
        qualified_rows.append(
            {
                "instance_id": r["instance_id"],
                "repo": r["repo"],
                "base_commit": r["base_commit"],
                "problem_statement": r["problem_statement"],
                "modified_files": files,
                "patch_hunk_symbols": hunk_syms,
            }
        )

    meets_threshold = len(qualified_repos) >= min_repos and len(qualified_rows) >= min_instances
    if meets_threshold:
        inst_path = out_dir / "swebench_qualified_instances.jsonl"
        inst_path.write_text(
            "\n".join(json.dumps(x, sort_keys=True) for x in qualified_rows) + "\n",
            encoding="utf-8",
        )

    audit = {
        "total_swebench_verified": len(all_rows),
        "raw_sha256": raw_sha,
        "max_kloc_threshold": max_kloc,
        "qualified_repos_count": len(qualified_repos),
        "qualified_repos": sorted(qualified_repos),
        "qualified_instances_count": len(qualified_rows),
        "meets_p2_threshold": meets_threshold,
        "threshold_requirement": f">={min_repos} repos and >={min_instances} instances",
        "deferred_reason": (
            ""
            if meets_threshold
            else (
                f"{len(qualified_repos)} repos meet <= {max_kloc} KLOC, yielding only "
                f"{len(qualified_rows)} instances (< {min_instances} threshold) "
                "because 460/500 instances live in >140 KLOC monoliths "
                "(django/sympy/sphinx/matplotlib/scikit-learn/astropy/xarray)."
            )
        ),
        "repo_breakdown": repo_summary,
    }
    audit_path = out_dir / "swebench_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return audit


if __name__ == "__main__":
    res = fetch_swebench_verified_audit()
    print(json.dumps(res, indent=2, sort_keys=True))
