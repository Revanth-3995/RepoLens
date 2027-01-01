"""Strictly opt-in localhost Ollama client for LocalLLM model discovery, config & grounded synthesis.

Adapted from LocalLLM (`config.py`, `query.py`), LocalRAG-Pro (`main.rs`), and
local-ai-generate-docs (`ollama.ts`). Zero external runtime dependencies: uses
Python stdlib `urllib.request` only. Never invoked unless explicitly configured
or enabled by the user, and strictly blocked when RepoLens runs in `--offline` mode.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator
from typing import Any

DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"

PROMPT_PRESETS: dict[str, dict[str, str]] = {
    "architect": {
        "name": "Senior Architect",
        "system": (
            "You are a Principal Software Architect inside RepoLens. Answer strictly from the supplied "
            "deterministic AST facts and verified code excerpts. Cite exact `file:line` references."
        ),
    },
    "onboarding": {
        "name": "Onboarding Mentor",
        "system": (
            "Explain code clearly for a developer joining this repository for the first time. Describe what "
            "happens step-by-step, cite exact `file:line` references, and never invent unverified symbols."
        ),
    },
    "security": {
        "name": "Impact & Safety Reviewer",
        "system": (
            "Review dependencies, side effects, inputs, error paths, and caller blast radius strictly from "
            "verified static analysis context. Highlight risky assumptions clearly with `file:line` links."
        ),
    },
    "concise": {
        "name": "Concise Direct",
        "system": (
            "Provide 3-5 tight bullet points summarizing only verified AST facts and snippets with `file:line` refs."
        ),
    },
}


def validate_ollama_url(base_url: str) -> str:
    """Validate and normalize a local HTTP(S) Ollama endpoint URL."""
    raw = (base_url or DEFAULT_OLLAMA_URL).strip()
    if raw and "://" not in raw:
        raw = f"http://{raw}"
    parsed = urllib.parse.urlparse(raw)
    if (
        parsed.scheme not in ("http", "https")
        or parsed.hostname not in ("localhost", "127.0.0.1", "::1")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise ValueError(f"Invalid Ollama base URL: {base_url!r}")
    _ = parsed.port  # Reject malformed or out-of-range ports.
    return f"{parsed.scheme}://{parsed.netloc}"



class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _open_local_request(req: urllib.request.Request, *, timeout: float):
    validate_ollama_url(req.full_url.rsplit("/api/", 1)[0])
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    return opener.open(req, timeout=timeout)

def check_ollama_health(
    *,
    base_url: str = DEFAULT_OLLAMA_URL,
    timeout_s: float = 1.8,
) -> dict[str, Any]:
    """Probe Ollama `/api/tags` and extract model catalog with size, family & quantization details."""
    try:
        clean_base = validate_ollama_url(base_url)
    except ValueError as exc:
        return {
            "available": False,
            "base_url": base_url,
            "models": [],
            "models_detail": [],
            "error": str(exc),
        }

    req = urllib.request.Request(f"{clean_base}/api/tags", method="GET")
    try:
        with _open_local_request(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
        details: list[dict[str, Any]] = []
        names: list[str] = []
        for m in data.get("models") or []:
            if not isinstance(m, dict) or not m.get("name"):
                continue
            nm = str(m["name"])
            names.append(nm)
            raw_det = m.get("details")
            det: dict[str, Any] = raw_det if isinstance(raw_det, dict) else {}
            size_bytes = int(m.get("size") or 0)
            details.append(
                {
                    "name": nm,
                    "size_mb": round(size_bytes / (1024 * 1024), 1) if size_bytes else 0.0,
                    "family": str(det.get("family") or ""),
                    "parameter_size": str(det.get("parameter_size") or ""),
                    "quantization": str(det.get("quantization_level") or ""),
                    "modified_at": str(m.get("modified_at") or "")[:19],
                }
            )
        details.sort(key=lambda x: str(x["name"]))
        return {
            "available": True,
            "base_url": clean_base,
            "models": sorted(names),
            "models_detail": details,
            "error": None,
        }
    except Exception as exc:
        return {
            "available": False,
            "base_url": clean_base,
            "models": [],
            "models_detail": [],
            "error": str(exc),
        }


def run_ollama_completion(
    *,
    prompt: str,
    model: str,
    base_url: str = DEFAULT_OLLAMA_URL,
    system_prompt: str = "",
    temperature: float = 0.2,
    num_ctx: int = 4096,
    max_tokens: int = 512,
    timeout_s: float = 35.0,
) -> dict[str, Any]:
    """Execute one local Ollama `/api/generate` completion with resource & token metrics."""
    clean_base = validate_ollama_url(base_url)
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": max(0.0, min(1.5, float(temperature))),
            "num_ctx": max(512, min(65536, int(num_ctx))),
            "num_predict": max(32, min(4096, int(max_tokens))),
        },
    }
    if system_prompt.strip():
        payload["system"] = system_prompt.strip()

    t0 = time.perf_counter()
    req = urllib.request.Request(
        f"{clean_base}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _open_local_request(req, timeout=timeout_s) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    eval_count = int(data.get("eval_count") or 0)
    eval_ns = int(data.get("eval_duration") or 0)
    tok_s = round(eval_count / (eval_ns / 1e9), 1) if eval_count > 0 and eval_ns > 0 else None
    return {
        "model": model,
        "base_url": clean_base,
        "text": str(data.get("response", "")).strip(),
        "prompt_eval_count": int(data.get("prompt_eval_count") or 0),
        "eval_count": eval_count,
        "tokens_per_sec": tok_s,
        "duration_ms": elapsed_ms,
        "label": "LOCAL_LLM_DRAFT",
    }


def stream_ollama_completion(
    *,
    prompt: str,
    model: str,
    base_url: str = DEFAULT_OLLAMA_URL,
    system_prompt: str = "",
    temperature: float = 0.2,
    num_ctx: int = 4096,
    max_tokens: int = 512,
    timeout_s: float = 45.0,
) -> Iterator[dict[str, Any]]:
    """Yield streaming NDJSON token dicts from localhost Ollama `/api/generate`."""
    clean_base = validate_ollama_url(base_url)
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": True,
        "options": {
            "temperature": max(0.0, min(1.5, float(temperature))),
            "num_ctx": max(512, min(65536, int(num_ctx))),
            "num_predict": max(32, min(4096, int(max_tokens))),
        },
    }
    if system_prompt.strip():
        payload["system"] = system_prompt.strip()

    req = urllib.request.Request(
        f"{clean_base}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _open_local_request(req, timeout=timeout_s) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                chunk = json.loads(line)
            except Exception:
                continue
            eval_count = int(chunk.get("eval_count") or 0)
            eval_ns = int(chunk.get("eval_duration") or 0)
            yield {
                "token": str(chunk.get("response") or ""),
                "done": bool(chunk.get("done", False)),
                "eval_count": eval_count,
                "tokens_per_sec": round(eval_count / (eval_ns / 1e9), 1)
                if eval_count > 0 and eval_ns > 0
                else None,
            }


def build_grounded_ask_prompt(
    *,
    question: str,
    answer_payload: dict[str, Any],
    history: list[dict[str, Any]] | None = None,
) -> str:
    """Assemble strict grounded prompt from deterministic AST answer, snippets, and prior turns."""
    snippets: list[str] = []
    for hit in (answer_payload.get("results") or [])[:5]:
        qname = hit.get("qualified_name") or hit.get("name") or ""
        loc = f"{hit.get('file', '')}:{hit.get('start_line', 1)}-{hit.get('end_line', 1)}"
        excerpt = str(hit.get("body_excerpt") or "")[:600]
        snippets.append(f"[{qname} @ {loc}]\n{excerpt}")

    hist_lines: list[str] = []
    for turn in (history or [])[-4:]:
        if isinstance(turn, dict) and turn.get("question"):
            hist_lines.append(f"- User asked: {turn.get('question')}")
            if turn.get("summary"):
                hist_lines.append(f"  Answer: {str(turn.get('summary'))[:200]}")

    hist_block = ("\nConversation context:\n" + "\n".join(hist_lines) + "\n") if hist_lines else ""
    return (
        "You are assisting a developer inside RepoLens. Summarize ONLY the facts present in the "
        "deterministic static-analysis output and code excerpts below. Do not invent symbols or files.\n\n"
        f"Question: {question}\n"
        f"Deterministic Summary: {answer_payload.get('answer_summary', '')}\n"
        f"{hist_block}\n"
        "Verified Excerpts:\n"
        + ("\n---\n".join(snippets) if snippets else "(no code excerpts)")
        + "\n\nProvide a clear, structured explanation citing exact `file:line` references:"
    )


def synthesize_evidence_answer(
    *,
    question: str,
    answer_payload: dict[str, Any],
    base_url: str = DEFAULT_OLLAMA_URL,
    model: str = "llama3.2",
    temperature: float = 0.2,
    num_ctx: int = 4096,
    max_tokens: int = 512,
    timeout_s: float = 35.0,
    system_preset: str = "architect",
    custom_system_prompt: str = "",
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate a concise local LLM summary strictly grounded in RepoLens AST & retrieval evidence."""
    prompt = build_grounded_ask_prompt(
        question=question,
        answer_payload=answer_payload,
        history=history,
    )
    sys_p = custom_system_prompt.strip() or PROMPT_PRESETS.get(system_preset, PROMPT_PRESETS["architect"])["system"]
    res = run_ollama_completion(
        prompt=prompt,
        model=model,
        base_url=base_url,
        system_prompt=sys_p,
        temperature=temperature,
        num_ctx=num_ctx,
        max_tokens=max_tokens,
        timeout_s=timeout_s,
    )
    return {
        **res,
        "disclaimer": "Optional local Ollama synthesis grounded in RepoLens deterministic evidence; verify against cited lines.",
    }


def synthesize_document_draft(
    *,
    title: str,
    deterministic_markdown: str,
    base_url: str = DEFAULT_OLLAMA_URL,
    model: str = "llama3.2",
    temperature: float = 0.2,
    num_ctx: int = 8192,
    max_tokens: int = 900,
    timeout_s: float = 45.0,
) -> dict[str, Any]:
    """Refine deterministic documentation prose using LocalLLM while preserving all facts & links."""
    excerpt = deterministic_markdown[:6000]
    prompt = (
        f"Document Title: {title}\n\n"
        "Improve readability and architectural flow of the deterministic Markdown below. "
        "STRICT RULES: Preserve every file path, line number, symbol name, table number, and Mermaid diagram verbatim. "
        "Do NOT invent any external libraries, files, or behavior.\n\n"
        f"{excerpt}\n\nRefined Markdown:"
    )
    res = run_ollama_completion(
        prompt=prompt,
        model=model,
        base_url=base_url,
        system_prompt=PROMPT_PRESETS["architect"]["system"],
        temperature=temperature,
        num_ctx=num_ctx,
        max_tokens=max_tokens,
        timeout_s=timeout_s,
    )
    return {
        **res,
        "disclaimer": "Optional local Ollama documentation polish grounded in RepoLens AST facts.",
    }
