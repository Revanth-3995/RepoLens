"""Task E (P1): Weakly supervised training query generator strictly on non-test splits."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.graph.enums import EdgeKind, EdgeStatus
from repolens.retrieve.dense import extract_proxy_queries
from repolens.retrieve.tokenizer import split_code_identifier
from repolens.retrieve.universe import RetrievalDoc, build_retrieval_universe
from repolens.store import SQLiteStore

_BAD_COMMIT_RE = re.compile(r"^(?:merge |bump |release |chore\(deps\)|revert )", re.IGNORECASE)


def _git_commit_weak_pairs(
    repo_dir: Path,
    docs: list[RetrievalDoc],
    *,
    max_commits: int = 40,
    max_pairs: int = 60,
) -> list[dict[str, Any]]:
    """Map local descriptive git commits to touched functions (strictly 1-4 functions)."""
    if not (repo_dir / ".git").exists() or not docs:
        return []
    res = subprocess.run(
        ["git", "log", "--no-merges", f"-n{max_commits}", "--format=%H\t%s"],
        cwd=str(repo_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if res.returncode != 0:
        return []

    by_file: dict[str, list[RetrievalDoc]] = {}
    for d in docs:
        by_file.setdefault(d.repo_rel_path, []).append(d)

    out: list[dict[str, Any]] = []
    for raw_line in res.stdout.splitlines():
        if "\t" not in raw_line:
            continue
        sha, subject = raw_line.split("\t", 1)
        subj = subject.strip()
        if len(subj.split()) < 4 or _BAD_COMMIT_RE.search(subj):
            continue
        diff_res = subprocess.run(
            ["git", "show", "--unified=0", "--format=", sha],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if diff_res.returncode != 0:
            continue

        cur_file: str | None = None
        touched_docs: set[RetrievalDoc] = set()
        for line in diff_res.stdout.splitlines():
            if line.startswith("+++ b/"):
                cur_file = line[6:].strip().replace("\\", "/")
            elif line.startswith("@@ ") and cur_file and cur_file in by_file:
                m = re.search(r"\+(\d+)(?:,(\d+))?", line)
                if not m:
                    continue
                l_start = int(m.group(1))
                l_len = int(m.group(2) or "1")
                l_end = l_start + max(0, l_len - 1)
                for d in by_file[cur_file]:
                    if d.start_line <= l_end and d.end_line >= l_start:
                        touched_docs.add(d)
        if 1 <= len(touched_docs) <= 4:
            for d in sorted(touched_docs, key=lambda x: x.doc_id):
                out.append(
                    {
                        "kind": "commit_to_func",
                        "repo": d.repo_name,
                        "language": d.language,
                        "query": subj,
                        "gold_doc_id": d.doc_id,
                        "commit_sha": sha[:12],
                    }
                )
                if len(out) >= max_pairs:
                    return out
    return out


def generate_weak_supervision(
    *,
    splits_path: Path = Path("bench/splits.json"),
    dbs_dir: Path = Path("bench/dbs"),
    repos_dir: Path = Path("corpus/repos"),
    out_jsonl: Path = Path("bench/weak/weak_queries.jsonl"),
    max_per_repo_per_kind: int = 60,
) -> dict[str, Any]:
    """Generate weak supervision pairs strictly from `train` + `weak_only` repos (NEVER `test`)."""
    splits = json.loads(splits_path.read_text(encoding="utf-8"))
    test_set = set(splits.get("test", []))
    allowed: list[tuple[str, str]] = [
        *((r, "train") for r in sorted(splits.get("trainval", [])) if r not in test_set),
        *((r, "weak_only") for r in sorted(splits.get("weak_only", [])) if r not in test_set),
    ]

    all_rows: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str, str]] = set()

    for rname, ml_split in allowed:
        if rname in test_set:
            raise PermissionError(f"Leakage blocked: test repo '{rname}' cannot enter weak-gen")
        db_p = dbs_dir / rname / "repolens.db"
        if not db_p.is_file():
            continue
        with SQLiteStore(db_p) as store:
            graph = store.load_graph(provider="native")
        docs = build_retrieval_universe(graph, repo_name=rname)
        doc_by_node = {d.node_id: d for d in docs}

        # 1) Docstring first sentence -> function (own name tokens stripped)
        for q_text, gold_idx in extract_proxy_queries(docs, max_per_repo=max_per_repo_per_kind):
            gd = docs[gold_idx]
            key = (rname, q_text.lower(), gd.doc_id)
            if key not in seen_keys:
                seen_keys.add(key)
                all_rows.append(
                    {
                        "weak_id": hashlib.sha256(
                            f"doc:{rname}:{gd.doc_id}:{q_text}".encode()
                        ).hexdigest()[:16],
                        "weak_supervision": True,
                        "kind": "docstring_proxy",
                        "ml_split": ml_split,
                        "repo": rname,
                        "language": gd.language,
                        "query": q_text,
                        "gold_doc_id": gd.doc_id,
                    }
                )

        # 2) Resolved static TESTS edges -> target production function
        t2t_count = 0
        for e in sorted(graph.edges, key=lambda x: x.id):
            if e.kind != EdgeKind.TESTS or e.status != EdgeStatus.RESOLVED or e.dst is None:
                continue
            src_doc = doc_by_node.get(e.src)
            dst_doc = doc_by_node.get(e.dst)
            if src_doc is None or dst_doc is None or src_doc.doc_id == dst_doc.doc_id:
                continue
            raw_toks = [
                t
                for t in split_code_identifier(src_doc.name)
                if t not in ("test", "tests", "spec", "unit")
            ]
            # Keep descriptive test name intent when at least 2 domain tokens remain
            if len(raw_toks) < 2:
                continue
            q_text = " ".join(raw_toks) + f" behavior in {Path(dst_doc.repo_rel_path).stem}"
            key = (rname, q_text.lower(), dst_doc.doc_id)
            if key not in seen_keys:
                seen_keys.add(key)
                all_rows.append(
                    {
                        "weak_id": hashlib.sha256(
                            f"test:{rname}:{src_doc.doc_id}:{dst_doc.doc_id}".encode()
                        ).hexdigest()[:16],
                        "weak_supervision": True,
                        "kind": "test_to_target",
                        "ml_split": ml_split,
                        "repo": rname,
                        "language": dst_doc.language,
                        "query": q_text,
                        "gold_doc_id": dst_doc.doc_id,
                    }
                )
                t2t_count += 1
                if t2t_count >= max_per_repo_per_kind:
                    break

        # 3) Local descriptive git commit messages -> modified functions
        rdir = repos_dir / rname
        if rdir.is_dir():
            for crow in _git_commit_weak_pairs(rdir, docs, max_pairs=max_per_repo_per_kind):
                key = (rname, crow["query"].lower(), crow["gold_doc_id"])
                if key not in seen_keys:
                    seen_keys.add(key)
                    all_rows.append(
                        {
                            "weak_id": hashlib.sha256(
                                f"git:{rname}:{crow['commit_sha']}:{crow['gold_doc_id']}".encode()
                            ).hexdigest()[:16],
                            "weak_supervision": True,
                            "ml_split": ml_split,
                            **crow,
                        }
                    )

    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    out_jsonl.write_text(
        "\n".join(json.dumps(r, sort_keys=True) for r in all_rows) + ("\n" if all_rows else ""),
        encoding="utf-8",
    )
    summary = {
        "total_weak_pairs": len(all_rows),
        "repos_processed": len({r["repo"] for r in all_rows}),
        "by_kind": dict(Counter(r["kind"] for r in all_rows)),
        "by_split": dict(Counter(r["ml_split"] for r in all_rows)),
        "by_language": dict(Counter(r["language"] for r in all_rows)),
        "test_repos_excluded": len(test_set),
        "out_jsonl": str(out_jsonl),
    }
    (out_jsonl.parent / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary
