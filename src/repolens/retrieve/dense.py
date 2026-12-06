"""Optional [dense] offline local embedding index (B5) + O7 docstring proxy selector."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from repolens.retrieve.tokenizer import split_code_identifier
from repolens.retrieve.universe import RetrievalDoc

# Frozen O7 model selected via dev-TRAIN docstring-first-sentence proxy MRR (D-3-06)
DEFAULT_DENSE_MODEL = "intfloat/e5-small-v2"
DEFAULT_DENSE_MODEL_SHA = "ffb93f3bd4047442299a41ebb6fa998a38507c52"

CANDIDATE_DENSE_MODELS: tuple[dict[str, str], ...] = (
    {
        "model_id": "sentence-transformers/all-MiniLM-L6-v2",
        "params": "22.7M",
        "licence": "Apache-2.0",
    },
    {
        "model_id": "BAAI/bge-small-en-v1.5",
        "params": "33.4M",
        "licence": "MIT",
    },
    {
        "model_id": "intfloat/e5-small-v2",
        "params": "33.4M",
        "licence": "MIT",
    },
)


def detect_dense_availability() -> tuple[bool, str]:
    """Return `(available, reason)` for optional `[dense]` packages."""
    try:
        for mod in ("numpy", "torch", "sentence_transformers"):
            importlib.import_module(mod)

        return True, "ok"
    except Exception as exc:
        return False, f"optional [dense] unavailable ({exc}); install `repolens[dense]`"


def _model_slug(model_id: str) -> str:
    # Bump e5 cache key because Phase 4 Task 0.5 fixed `"passage: "` / `"query: "` prefixes
    key = f"{model_id}:e5v2" if "e5-" in model_id.lower() else model_id
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def _doc_text_for_dense(doc: RetrievalDoc, *, model_id: str = "", max_body_chars: int = 500) -> str:
    parts = [doc.repo_rel_path, doc.qualified_name]
    if doc.docstring:
        parts.append(doc.docstring[:400])
    if doc.body:
        parts.append(doc.body[:max_body_chars])
    txt = "\n".join(parts)
    if "e5-" in model_id.lower():
        return f"passage: {txt}"
    return txt


def _format_dense_query(query_text: str, *, model_id: str = "") -> str:
    if "e5-" in model_id.lower():
        return f"query: {query_text}"
    return query_text


@dataclass(slots=True)
class DenseIndex:
    """Offline L2-normalised dense embeddings over RetrievalDocs."""

    graph_hash: str
    model_id: str
    model_sha: str
    licence: str
    docs: list[RetrievalDoc]
    embeddings: Any  # numpy.ndarray shape (N, D), float32, L2-normalised
    _encoder: Any = None

    @classmethod
    def load_or_build(
        cls,
        graph_hash: str,
        docs: list[RetrievalDoc],
        *,
        cache_dir: Path | None = None,
        model_id: str = DEFAULT_DENSE_MODEL,
        local_files_only: bool = True,
        batch_size: int = 64,
    ) -> tuple[DenseIndex, bool]:
        """Load cached `.emb.npy` matching `(graph_hash, model_id)` or encode offline."""
        ok, msg = detect_dense_availability()
        if not ok:
            raise RuntimeError(msg)

        import numpy as np

        slug = _model_slug(model_id)
        if cache_dir is not None:
            npy_path = cache_dir / f"{graph_hash}-{slug}.emb.npy"
            meta_path = cache_dir / f"{graph_hash}-{slug}.meta.json"
            if npy_path.is_file() and meta_path.is_file():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                if meta.get("graph_hash") == graph_hash and meta.get("doc_count") == len(docs):
                    emb = np.load(npy_path, mmap_mode="r")
                    return (
                        cls(
                            graph_hash=graph_hash,
                            model_id=model_id,
                            model_sha=str(meta.get("model_sha", "local")),
                            licence=str(meta.get("licence", "unknown")),
                            docs=docs,
                            embeddings=emb,
                        ),
                        True,
                    )

        encoder, msha, lic = _load_local_encoder(model_id, local_files_only=local_files_only)
        texts = [_doc_text_for_dense(d, model_id=model_id) for d in docs]
        if texts:
            mat = encoder.encode(
                texts,
                batch_size=batch_size,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            emb = np.asarray(mat, dtype=np.float32)
        else:
            emb = np.zeros((0, 384), dtype=np.float32)

        idx = cls(
            graph_hash=graph_hash,
            model_id=model_id,
            model_sha=msha,
            licence=lic,
            docs=docs,
            embeddings=emb,
            _encoder=encoder,
        )
        if cache_dir is not None:
            cache_dir.mkdir(parents=True, exist_ok=True)
            npy_path = cache_dir / f"{graph_hash}-{slug}.emb.npy"
            meta_path = cache_dir / f"{graph_hash}-{slug}.meta.json"
            tmp_npy = npy_path.with_name(f".{npy_path.name}.{os.getpid()}.tmp.npy")
            np.save(tmp_npy, emb)
            tmp_npy.replace(npy_path)
            meta_path.write_text(
                json.dumps(
                    {
                        "graph_hash": graph_hash,
                        "model_id": model_id,
                        "model_sha": msha,
                        "licence": lic,
                        "doc_count": len(docs),
                        "dim": int(emb.shape[1]) if emb.ndim == 2 else 0,
                    },
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )
        return idx, False

    def score_query(self, query_text: str, *, local_files_only: bool = True) -> dict[int, float]:
        """Compute cosine similarity against cached L2-normalised document vectors."""
        if not len(self.docs):
            return {}
        import numpy as np

        if self._encoder is None:
            self._encoder, _, _ = _load_local_encoder(
                self.model_id, local_files_only=local_files_only
            )
        q_fmt = _format_dense_query(query_text, model_id=self.model_id)
        q_vec = self._encoder.encode(
            [q_fmt],
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        q = np.asarray(q_vec[0], dtype=np.float32)
        sims = self.embeddings @ q
        # Keep strictly non-negative cosine scores so top-k ranking respects standard thresholds
        return {i: float(sims[i]) for i in range(len(self.docs)) if float(sims[i]) > 0.0}


def score_pool_dense(
    query_text: str,
    pool_docs: list[RetrievalDoc],
    *,
    model_id: str = DEFAULT_DENSE_MODEL,
    local_files_only: bool = True,
) -> tuple[dict[str, float], dict[str, float]]:
    """O9 helper: compute dense cosine & normalized rank within pool for B6d/B8 strictly on pool."""
    if not pool_docs:
        return {}, {}
    ok, msg = detect_dense_availability()
    if not ok:
        raise RuntimeError(msg)
    import numpy as np

    encoder, _, _ = _load_local_encoder(model_id, local_files_only=local_files_only)
    q_vec = encoder.encode(
        [_format_dense_query(query_text, model_id=model_id)],
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    p_vecs = encoder.encode(
        [_doc_text_for_dense(d, model_id=model_id) for d in pool_docs],
        batch_size=64,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    q = np.asarray(q_vec[0], dtype=np.float32)
    mat = np.asarray(p_vecs, dtype=np.float32)
    sims = mat @ q
    cos_by_doc: dict[str, float] = {d.doc_id: float(sims[i]) for i, d in enumerate(pool_docs)}
    ordered = sorted(
        pool_docs,
        key=lambda d: (-round(cos_by_doc[d.doc_id], 12), d.node_id),
    )
    rank_recip: dict[str, float] = {
        d.doc_id: 1.0 / (rk + 1) for rk, d in enumerate(ordered, start=1)
    }
    return cos_by_doc, rank_recip


@lru_cache(maxsize=4)
def _load_local_encoder(model_id: str, *, local_files_only: bool = True) -> tuple[Any, str, str]:
    from sentence_transformers import SentenceTransformer

    os.environ.setdefault("HF_HUB_OFFLINE", "1" if local_files_only else "0")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1" if local_files_only else "0")
    model = SentenceTransformer(model_id, device="cpu", local_files_only=local_files_only)
    model.max_seq_length = 256
    lic = next(
        (m["licence"] for m in CANDIDATE_DENSE_MODELS if m["model_id"] == model_id),
        "unknown",
    )
    sha = _resolve_hf_snapshot_sha(model_id)
    return model, sha, lic


def _resolve_hf_snapshot_sha(model_id: str) -> str:
    """Inspect local HF hub cache for resolved commit SHA of `model_id`."""
    hf_home = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface"))
    hub_dir = hf_home / "hub" / f"models--{model_id.replace('/', '--')}" / "refs" / "main"
    if hub_dir.is_file():
        return hub_dir.read_text(encoding="utf-8").strip()
    return "local-unknown"


def extract_proxy_queries(
    docs: list[RetrievalDoc], *, max_per_repo: int = 80
) -> list[tuple[str, int]]:
    """Build O7 proxy pairs `(query_text, gold_doc_idx)` from docstring first sentences.

    Removes all identifier subtokens belonging to the gold function's own name so lexical
    copying of the function name cannot inflate proxy MRR.
    """
    out: list[tuple[str, int]] = []
    for idx, doc in enumerate(docs):
        if doc.is_test or not doc.docstring:
            continue
        first_line = doc.docstring.strip().splitlines()[0].strip()
        first_sent = re.split(r"(?<=[.!?])\s+", first_line)[0].strip()
        if len(first_sent.split()) < 5:
            continue
        name_toks = {t.lower() for t in split_code_identifier(doc.name)} | {doc.name.lower()}
        cleaned_words = [
            w for w in first_sent.split() if w.lower().strip(".,:;()[]`\"'") not in name_toks
        ]
        if len(cleaned_words) < 4:
            continue
        out.append((" ".join(cleaned_words), idx))
        if len(out) >= max_per_repo:
            break
    return out


def benchmark_dense_proxy(
    graphs: list[tuple[str, str, list[RetrievalDoc]]],
    *,
    models: list[dict[str, str]] | None = None,
    cache_dir: Path | None = None,
    allow_download: bool = False,
) -> dict[str, Any]:
    """Run O7 docstring-first-sentence proxy MRR selection across `eval_role=dev` repos."""
    ok, msg = detect_dense_availability()
    if not ok:
        return {"available": False, "reason": msg, "candidates": []}

    cands = models or list(CANDIDATE_DENSE_MODELS)
    results: list[dict[str, Any]] = []
    for m in cands:
        mid = m["model_id"]
        t0 = time.perf_counter()
        rr_vals: list[float] = []
        total_docs = 0
        try:
            for _repo_name, ghash, docs in graphs:
                pairs = extract_proxy_queries(docs, max_per_repo=80)
                if not pairs:
                    continue
                didx, _ = DenseIndex.load_or_build(
                    ghash,
                    docs,
                    cache_dir=cache_dir,
                    model_id=mid,
                    local_files_only=not allow_download,
                )
                total_docs += len(docs)
                for q_text, gold_idx in pairs:
                    sc = didx.score_query(q_text, local_files_only=True)
                    ranked = sorted(
                        sc.items(),
                        key=lambda kv: (-round(kv[1], 12), docs[kv[0]].node_id),
                    )[:10]
                    rr = 0.0
                    for rk, (doc_i, _) in enumerate(ranked, start=1):
                        if doc_i == gold_idx:
                            rr = 1.0 / rk
                            break
                    rr_vals.append(rr)
            elapsed = max(0.001, time.perf_counter() - t0)
            mrr10 = sum(rr_vals) / max(1, len(rr_vals))
            results.append(
                {
                    "model_id": mid,
                    "params": m["params"],
                    "licence": m["licence"],
                    "model_sha": _resolve_hf_snapshot_sha(mid),
                    "proxy_queries": len(rr_vals),
                    "mrr10": round(mrr10, 4),
                    "docs_per_sec": round(total_docs / elapsed, 1),
                    "elapsed_sec": round(elapsed, 2),
                }
            )
        except Exception as exc:
            results.append(
                {
                    "model_id": mid,
                    "params": m["params"],
                    "licence": m["licence"],
                    "error": str(exc),
                }
            )

    valid = [r for r in results if "mrr10" in r]
    chosen: dict[str, Any] | None = None
    if valid:
        best_mrr = max(r["mrr10"] for r in valid)
        # O7 rule: smallest model within 2 MRR points (0.020) of best
        near_best = [r for r in valid if (best_mrr - r["mrr10"]) <= 0.020]
        near_best.sort(
            key=lambda r: (float(str(r["params"]).rstrip("M")), -r["mrr10"], r["model_id"])
        )
        chosen = near_best[0]

    return {
        "available": True,
        "candidates": results,
        "chosen": chosen,
    }
