"""Security utilities for RepoLens UI: redaction, token store, path/host/CSRF/rate guards."""

from __future__ import annotations

import atexit
import ntpath
import os
import re
import secrets
import threading
import time
import urllib.parse
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

_GITHUB_TOKEN_RE = re.compile(r"\b(?:ghp|github_pat|gho|ghu|ghs)_[A-Za-z0-9_]{8,}\b")
_BASIC_AUTH_RE = re.compile(r"\bBasic\s+[A-Za-z0-9+/=]{10,}\b")
_BEARER_AUTH_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._-]{10,}\b")
_URL_CREDS_RE = re.compile(r"(https?://)([^:/@\s]+):([^@/\s]+)@")

_WIN_SHORTNAME_RE = re.compile(r"^.{1,6}~\d+(\..*)?$")


@dataclass(frozen=True, slots=True)
class MultipartFile:
    """Single uploaded file extracted cleanly from multipart/form-data."""

    field_name: str
    filename: str
    rel_path: str
    content: bytes


class SecretRedactor:
    """Redacts known secret patterns and active session tokens from logs and errors."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._secrets: set[str] = set()

    def register(self, secret: str) -> None:
        val = secret.strip()
        if len(val) >= 4:
            with self._lock:
                self._secrets.add(val)

    def unregister(self, secret: str) -> None:
        val = secret.strip()
        if not val:
            return
        with self._lock:
            self._secrets.discard(val)

    def redact(self, text: str) -> str:
        if not text:
            return text
        out = _GITHUB_TOKEN_RE.sub("[REDACTED_TOKEN]", text)
        out = _BASIC_AUTH_RE.sub("Basic [REDACTED]", out)
        out = _BEARER_AUTH_RE.sub("Bearer [REDACTED]", out)
        out = _URL_CREDS_RE.sub(r"\1[REDACTED]@", out)
        with self._lock:
            active = sorted(self._secrets, key=len, reverse=True)
        for sec in active:
            if sec in out:
                out = out.replace(sec, "[REDACTED_SECRET]")
        return out


@dataclass
class _SessionTokenEntry:
    token: str
    user_login: str
    created_at: float
    last_used_at: float


class GitHubTokenStore:
    """In-memory, per-browser-session token store with idle expiry and redactor registration."""

    def __init__(self, redactor: SecretRedactor, *, idle_ttl_seconds: int = 1800) -> None:
        self._lock = threading.RLock()
        self._redactor = redactor
        self._idle_ttl_seconds = max(1, int(idle_ttl_seconds))
        self._entries: dict[str, _SessionTokenEntry] = {}
        atexit.register(self.clear_all)

    def _purge_expired_locked(self, now: float | None = None) -> None:
        ts = now if now is not None else time.monotonic()
        expired = [
            sid
            for sid, ent in self._entries.items()
            if (ts - ent.last_used_at) > self._idle_ttl_seconds
        ]
        for sid in expired:
            self._entries.pop(sid, None)

    def set_token(self, session_id: str | None, token: str, *, user_login: str = "") -> str:
        sid = (session_id or "").strip() or secrets.token_urlsafe(24)
        clean_tok = token.strip()
        if not clean_tok:
            raise ValueError("Token must not be empty.")
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            self._redactor.register(clean_tok)
            self._entries[sid] = _SessionTokenEntry(
                token=clean_tok,
                user_login=user_login,
                created_at=now,
                last_used_at=now,
            )
        return sid

    def get_token(self, session_id: str | None) -> tuple[str | None, str | None]:
        sid = (session_id or "").strip()
        if not sid:
            return None, None
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            ent = self._entries.get(sid)
            if ent is None:
                return None, None
            ent.last_used_at = now
            return ent.token, ent.user_login

    def clear_session(self, session_id: str | None) -> bool:
        sid = (session_id or "").strip()
        if not sid:
            return False
        with self._lock:
            return self._entries.pop(sid, None) is not None

    def clear_all(self) -> None:
        with self._lock:
            self._entries.clear()

    def status(self, session_id: str | None) -> dict[str, object]:
        tok, login = self.get_token(session_id)
        return {
            "signed_in": tok is not None,
            "user_login": login if tok is not None else None,
        }


@dataclass
class _OAuthStateEntry:
    session_id: str
    scope: str
    created_at: float


class OAuthStateStore:
    """Single-use, short-lived server-side OAuth state store for CSRF protection."""

    def __init__(self, *, ttl_seconds: int = 600) -> None:
        self._lock = threading.RLock()
        self._ttl_seconds = max(30, int(ttl_seconds))
        self._entries: dict[str, _OAuthStateEntry] = {}

    def _purge_expired_locked(self, now: float | None = None) -> None:
        ts = now if now is not None else time.monotonic()
        expired = [
            key
            for key, ent in self._entries.items()
            if (ts - ent.created_at) > self._ttl_seconds
        ]
        for key in expired:
            self._entries.pop(key, None)

    def create(self, *, session_id: str = "", scope: str = "") -> str:
        state_tok = secrets.token_urlsafe(24)
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            self._entries[state_tok] = _OAuthStateEntry(
                session_id=session_id.strip(),
                scope=scope.strip(),
                created_at=now,
            )
        return state_tok

    def consume(self, state_tok: str | None) -> tuple[bool, str, str]:
        """Atomically validate and consume an OAuth state token. Returns (valid, session_id, scope)."""
        clean = (state_tok or "").strip()
        if not clean:
            return False, "", ""
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            ent = self._entries.pop(clean, None)
            if ent is None:
                return False, "", ""
            return True, ent.session_id, ent.scope


def _check_segment_safety(seg: str) -> None:
    if not seg or seg in (".", ".."):
        raise PermissionError(f"Unsafe path segment rejected: '{seg}'.")
    if "\x00" in seg or ":" in seg:
        raise PermissionError(f"Unsafe path character rejected in segment: '{seg}'.")
    if seg.endswith(" ") or seg.endswith("."):
        raise PermissionError(f"Trailing dot or space rejected in path segment: '{seg}'.")
    if _WIN_SHORTNAME_RE.match(seg):
        raise PermissionError(f"Windows 8.3 short-name form rejected: '{seg}'.")


def validate_rel_archive_path(raw_path: str) -> str:
    """Validate and normalize a relative archive/upload path to POSIX form."""
    if not raw_path or "\x00" in raw_path:
        raise PermissionError("Empty or null-byte upload/archive path rejected.")
    decoded = urllib.parse.unquote(raw_path)
    for candidate in (raw_path, decoded):
        if "\x00" in candidate:
            raise PermissionError("Encoded null byte rejected in path.")
        if candidate.startswith(("/", "\\")):
            raise PermissionError(f"Absolute path rejected: '{raw_path}'.")
        drv, _ = ntpath.splitdrive(candidate)
        if drv or candidate.startswith("\\\\") or candidate.startswith("//"):
            raise PermissionError(f"Drive or UNC path rejected: '{raw_path}'.")
    norm = decoded.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm:
        raise PermissionError("Empty relative path rejected.")
    parts = norm.split("/")
    for seg in parts:
        _check_segment_safety(seg)
    return "/".join(parts)


def safe_canonical_file(root_dir: Path, raw_rel_path: str) -> Path:
    """Resolve `raw_rel_path` strictly inside `root_dir` or raise PermissionError."""
    if not raw_rel_path:
        raise PermissionError("Empty file path rejected.")
    decoded = raw_rel_path
    for _ in range(2):
        nxt = urllib.parse.unquote(decoded)
        if nxt == decoded:
            break
        decoded = nxt

    for cand in (raw_rel_path, decoded):
        if "\x00" in cand:
            raise PermissionError("Null byte in file path rejected.")
        drv, _ = ntpath.splitdrive(cand)
        if drv or cand.startswith(("/", "\\")):
            raise PermissionError(f"Absolute, drive, or UNC path rejected: '{raw_rel_path}'.")
        if ":" in cand:
            raise PermissionError(f"Alternate data stream or colon rejected: '{raw_rel_path}'.")

    norm_rel = decoded.replace("\\", "/")
    if norm_rel.startswith("./"):
        norm_rel = norm_rel[2:]
    parts = [p for p in norm_rel.split("/") if p]
    if not parts:
        raise PermissionError("Empty relative path rejected.")
    for seg in parts:
        _check_segment_safety(seg)

    canon_root = root_dir.resolve()
    cur = canon_root
    for seg in parts:
        cur = cur / seg
        if cur.is_symlink():
            target = cur.resolve(strict=False)
            try:
                target.relative_to(canon_root)
            except ValueError as exc:
                raise PermissionError(
                    f"Symlink escape outside project root rejected: '{raw_rel_path}'."
                ) from exc

    resolved = cur.resolve(strict=False)
    try:
        resolved.relative_to(canon_root)
    except ValueError as exc:
        raise PermissionError(f"Path traversal outside project root rejected: '{raw_rel_path}'.") from exc
    return resolved


def is_valid_host_header(
    host_header: str | None,
    *,
    bound_host: str = "127.0.0.1",
    allow_remote: bool = False,
) -> bool:
    """Validate incoming HTTP Host header against permitted local/bound hosts."""
    if not host_header:
        return True
    raw = host_header.strip().lower()
    # Strip optional :port (careful with [::1]:port)
    if raw.startswith("["):
        end = raw.find("]")
        hostname = raw[1:end] if end != -1 else raw
    else:
        hostname = raw.split(":", 1)[0]

    allowed = {"127.0.0.1", "localhost", "::1"}
    if bound_host and bound_host not in ("0.0.0.0", "::"):
        allowed.add(bound_host.lower())
    if allow_remote:
        # Even in remote mode, reject empty/whitespace host headers
        return bool(hostname) and not any(ch.isspace() for ch in hostname)
    return hostname in allowed


def is_valid_origin(
    origin_or_referer: str | None,
    *,
    bound_host: str = "127.0.0.1",
    allow_remote: bool = False,
) -> bool:
    """Block cross-origin requests from unrelated browser origins."""
    if not origin_or_referer:
        return True
    parsed = urllib.parse.urlparse(origin_or_referer.strip())
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if allow_remote:
        return bool(host)
    allowed = {"127.0.0.1", "localhost", "::1"}
    if bound_host and bound_host not in ("0.0.0.0", "::"):
        allowed.add(bound_host.lower())
    return host in allowed


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window rate limiter."""

    def __init__(self, *, max_requests: int = 120, window_seconds: float = 60.0) -> None:
        self._lock = threading.RLock()
        self._max_requests = max(1, int(max_requests))
        self._window_seconds = max(0.1, float(window_seconds))
        self._events: dict[str, deque[float]] = {}

    def check(self, key: str) -> tuple[bool, float]:
        """Record request if allowed; returns `(allowed, retry_after_seconds)`."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            q = self._events.setdefault(key, deque())
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self._max_requests:
                retry = max(0.1, q[0] + self._window_seconds - now)
                return False, round(retry, 2)
            q.append(now)
            return True, 0.0


def parse_multipart_form_data(
    content_type: str,
    body: bytes,
    *,
    max_parts: int = 6000,
    max_total_bytes: int = 210 * 1024 * 1024,
) -> tuple[dict[str, list[str]], list[MultipartFile]]:
    """Bounded pure-Python parser for `multipart/form-data` payloads (no external dep)."""
    if len(body) > max_total_bytes:
        raise ValueError(f"Multipart payload exceeds limit ({max_total_bytes} bytes).")
    m = re.search(r'boundary=(?:"([^"]+)"|([^;\s]+))', content_type or "", flags=re.IGNORECASE)
    if not m:
        raise ValueError("Missing multipart boundary in Content-Type header.")
    boundary_str = (m.group(1) or m.group(2)).strip()
    boundary = b"--" + boundary_str.encode("latin-1")

    chunks = body.split(boundary)
    if len(chunks) < 2:
        raise ValueError("Malformed multipart body.")

    fields: dict[str, list[str]] = {}
    files: list[MultipartFile] = []
    part_count = 0

    for chunk in chunks[1:]:
        if chunk.startswith(b"--"):
            break
        if chunk.startswith(b"\r\n"):
            chunk = chunk[2:]
        elif chunk.startswith(b"\n"):
            chunk = chunk[1:]
        if chunk.endswith(b"\r\n"):
            chunk = chunk[:-2]
        elif chunk.endswith(b"\n"):
            chunk = chunk[:-1]

        sep_idx = chunk.find(b"\r\n\r\n")
        sep_len = 4
        if sep_idx == -1:
            sep_idx = chunk.find(b"\n\n")
            sep_len = 2
        if sep_idx == -1:
            continue

        part_count += 1
        if part_count > max_parts:
            raise ValueError(f"Multipart part count exceeds limit ({max_parts}).")

        hdr_bytes = chunk[:sep_idx].decode("utf-8", errors="replace")
        payload = chunk[sep_idx + sep_len :]
        disp_line = ""
        for line in hdr_bytes.splitlines():
            if line.lower().startswith("content-disposition:"):
                disp_line = line
                break
        if not disp_line:
            continue

        name_m = re.search(r'name="([^"]*)"', disp_line)
        field_name = name_m.group(1) if name_m else ""
        fn_m = re.search(r'filename="([^"]*)"', disp_line)
        if fn_m is None:
            fields.setdefault(field_name, []).append(payload.decode("utf-8", errors="replace"))
        else:
            raw_fn = fn_m.group(1)
            rel = raw_fn
            files.append(
                MultipartFile(
                    field_name=field_name,
                    filename=os.path.basename(raw_fn.replace("\\", "/")),
                    rel_path=rel,
                    content=payload,
                )
            )
    return fields, files


def unique_clean_lines(items: Iterable[str], redactor: SecretRedactor) -> list[str]:
    """Redact and preserve order without empty lines."""
    return [redactor.redact(x) for x in items if x]
