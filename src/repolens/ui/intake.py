"""Three source intake pipelines: Upload (2A), Local Folder/File (2B), GitHub (2C)."""

from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from repolens.config import (
    BUILTIN_IGNORE_DIRS,
    BUILTIN_IGNORE_FILENAMES,
    BUILTIN_IGNORE_SUFFIXES,
)
from repolens.ingest.ignore import IgnoreMatcher
from repolens.ingest.language import detect_language
from repolens.ui.security import SecretRedactor, validate_rel_archive_path

DEFAULT_UPLOAD_MAX_FILES = 20_000
DEFAULT_UPLOAD_MAX_BYTES = 200 * 1024 * 1024
DEFAULT_ZIP_MAX_EXTRACTED_BYTES = 500 * 1024 * 1024
DEFAULT_ZIP_MAX_FILE_BYTES = 50 * 1024 * 1024
DEFAULT_ZIP_MAX_RATIO = 25.0

DEFAULT_LOCAL_WARN_FILES = 50_000
DEFAULT_LOCAL_WARN_BYTES = 1_000_000_000

DEFAULT_GITHUB_MAX_REPO_BYTES = 500 * 1024 * 1024
DEFAULT_GITHUB_MAX_FILES = 50_000
DEFAULT_GITHUB_TIMEOUT_S = 300

_ARCHIVE_EXTS = frozenset({".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar"})
_SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_OWNER_REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_GIT_VER_RE = re.compile(r"git\s+version\s+(\d+)\.(\d+)")


class IntakeError(Exception):
    """Actionable error raised by upload, local, or GitHub intake flows."""

    def __init__(self, code: str, message: str, *, status_code: int = 400, detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.detail = detail or {}


def client_filter_config() -> dict[str, Any]:
    """Return shared client-side skip lists and default upload/local/GitHub limits."""
    return {
        "skip_dirs": sorted(BUILTIN_IGNORE_DIRS),
        "skip_filenames": sorted(BUILTIN_IGNORE_FILENAMES),
        "skip_suffixes": sorted(BUILTIN_IGNORE_SUFFIXES),
        "archive_extensions": sorted(_ARCHIVE_EXTS),
        "limits": {
            "upload_max_files": DEFAULT_UPLOAD_MAX_FILES,
            "upload_max_bytes": DEFAULT_UPLOAD_MAX_BYTES,
            "zip_max_extracted_bytes": DEFAULT_ZIP_MAX_EXTRACTED_BYTES,
            "zip_max_file_bytes": DEFAULT_ZIP_MAX_FILE_BYTES,
            "zip_max_ratio": DEFAULT_ZIP_MAX_RATIO,
            "local_warn_files": DEFAULT_LOCAL_WARN_FILES,
            "local_warn_bytes": DEFAULT_LOCAL_WARN_BYTES,
            "github_max_repo_bytes": DEFAULT_GITHUB_MAX_REPO_BYTES,
            "github_max_files": DEFAULT_GITHUB_MAX_FILES,
            "github_timeout_seconds": DEFAULT_GITHUB_TIMEOUT_S,
        },
    }


def _strip_single_common_root(paths: list[str]) -> str | None:
    """If every relative POSIX path lives inside one common top-level directory, return it."""
    if not paths:
        return None
    top_dirs: set[str] = set()
    for p in paths:
        if "/" not in p:
            return None
        top_dirs.add(p.split("/", 1)[0])
        if len(top_dirs) > 1:
            return None
    return next(iter(top_dirs)) if len(top_dirs) == 1 else None


# ---------------------------------------------------------------------------
# 2A. Safe Zip & Batched Folder Upload
# ---------------------------------------------------------------------------


def extract_zip_safely(
    zip_bytes: bytes,
    dest_dir: Path,
    *,
    max_files: int = DEFAULT_UPLOAD_MAX_FILES,
    max_extracted_bytes: int = DEFAULT_ZIP_MAX_EXTRACTED_BYTES,
    max_file_bytes: int = DEFAULT_ZIP_MAX_FILE_BYTES,
    max_ratio: float = DEFAULT_ZIP_MAX_RATIO,
) -> dict[str, Any]:
    """Safely extract zip bytes to `dest_dir` with strict zip-slip/zip-bomb/symlink guards."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    canon_dest = dest_dir.resolve()

    try:
        zf_ctx = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
    except (zipfile.BadZipFile, OSError) as exc:
        raise IntakeError("INVALID_ZIP", f"Archive is invalid or corrupted: {exc}", status_code=400) from exc

    extracted_paths: list[str] = []
    skipped_meta = 0
    skipped_nested_archives = 0
    total_extracted_bytes = 0

    with zf_ctx as zf:
        valid_members: list[tuple[str, zipfile.ZipInfo]] = []
        for info in zf.infolist():
            if info.is_dir():
                continue
            raw_name = info.filename
            # Reject symlinks / special UNIX mode bits in zip external attributes
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise IntakeError(
                    "ZIP_SYMLINK_REJECTED",
                    f"Symlink entry rejected in archive: '{raw_name}'.",
                    status_code=400,
                )
            if mode in (0o060000, 0o020000, 0o010000, 0o140000):
                raise IntakeError(
                    "ZIP_SPECIAL_FILE_REJECTED",
                    f"Special device/pipe/socket entry rejected in archive: '{raw_name}'.",
                    status_code=400,
                )

            norm_probe = raw_name.replace("\\", "/")
            if (
                norm_probe.startswith("__MACOSX/")
                or "/__MACOSX/" in norm_probe
                or norm_probe.endswith("/.DS_Store")
                or norm_probe == ".DS_Store"
            ):
                skipped_meta += 1
                continue

            try:
                rel_posix = validate_rel_archive_path(raw_name)
            except PermissionError as exc:
                raise IntakeError("ZIP_UNSAFE_PATH", str(exc), status_code=400) from exc

            low_name = rel_posix.rsplit("/", 1)[-1].lower()
            if any(low_name.endswith(ext) for ext in _ARCHIVE_EXTS):
                skipped_nested_archives += 1
                continue

            if info.file_size > max_file_bytes:
                raise IntakeError(
                    "ZIP_FILE_TOO_LARGE",
                    f"Archive member '{rel_posix}' exceeds per-file limit ({max_file_bytes} bytes).",
                    status_code=400,
                )
            if info.file_size > 1_000_000 and info.compress_size > 0:
                ratio = info.file_size / max(1, info.compress_size)
                if ratio > max_ratio:
                    raise IntakeError(
                        "ZIP_BOMB_RATIO",
                        f"Archive member '{rel_posix}' exceeds compression ratio limit ({ratio:.1f}x > {max_ratio}x).",
                        status_code=400,
                    )
            elif info.file_size > 1_000_000 and info.compress_size == 0:
                raise IntakeError(
                    "ZIP_BOMB_RATIO",
                    f"Suspicious zero-compressed-size entry '{rel_posix}' rejected.",
                    status_code=400,
                )

            valid_members.append((rel_posix, info))
            if len(valid_members) > max_files:
                raise IntakeError(
                    "ZIP_TOO_MANY_FILES",
                    f"Archive exceeds maximum file limit ({max_files}).",
                    status_code=400,
                )

        common_root = _strip_single_common_root([p for p, _ in valid_members])
        for rel_posix, info in valid_members:
            final_rel = rel_posix[len(common_root) + 1 :] if common_root else rel_posix
            if not final_rel:
                continue
            target_path = (canon_dest / Path(*final_rel.split("/"))).resolve(strict=False)
            try:
                target_path.relative_to(canon_dest)
            except ValueError as exc:
                raise IntakeError("ZIP_SLIP_REJECTED", f"Zip-slip escape rejected: '{rel_posix}'.", status_code=400) from exc

            target_path.parent.mkdir(parents=True, exist_ok=True)
            written_this = 0
            comp_sz = max(1, int(info.compress_size))
            try:
                with zf.open(info, "r") as src, target_path.open("wb") as dst:
                    while True:
                        chunk = src.read(65536)
                        if not chunk:
                            break
                        written_this += len(chunk)
                        total_extracted_bytes += len(chunk)
                        if written_this > max_file_bytes:
                            raise IntakeError(
                                "ZIP_FILE_TOO_LARGE",
                                f"Archive member '{rel_posix}' streamed beyond {max_file_bytes} bytes.",
                                status_code=400,
                            )
                        if total_extracted_bytes > max_extracted_bytes:
                            raise IntakeError(
                                "ZIP_EXTRACTED_TOO_LARGE",
                                f"Archive exceeds total extracted byte limit ({max_extracted_bytes} bytes).",
                                status_code=400,
                            )
                        if written_this > 1_000_000 and (written_this / comp_sz) > max_ratio:
                            raise IntakeError(
                                "ZIP_BOMB_RATIO",
                                f"Archive member '{rel_posix}' expanded beyond ratio limit ({max_ratio}x).",
                                status_code=400,
                            )
                        dst.write(chunk)
            except IntakeError:
                target_path.unlink(missing_ok=True)
                raise
            except (RuntimeError, zipfile.BadZipFile, OSError) as exc:
                target_path.unlink(missing_ok=True)
                raise IntakeError(
                    "ZIP_READ_ERROR",
                    f"Failed reading archive member '{rel_posix}': {exc}",
                    status_code=400,
                ) from exc

            extracted_paths.append(final_rel)

    return {
        "files_extracted": len(extracted_paths),
        "bytes_extracted": total_extracted_bytes,
        "stripped_root": common_root,
        "skipped_metadata": skipped_meta,
        "skipped_nested_archives": skipped_nested_archives,
    }


@dataclass
class _UploadSession:
    upload_id: str
    project_name: str
    staging_dir: Path
    max_files: int
    max_bytes: int
    files_written: dict[str, int] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    cancelled: bool = False


class UploadManager:
    """Resumable batched multipart upload coordinator staged under `data_dir/staging`."""

    def __init__(self, staging_dir: Path) -> None:
        self.staging_dir = staging_dir
        self.staging_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._sessions: dict[str, _UploadSession] = {}

    def begin(
        self,
        *,
        project_name: str,
        max_files: int = DEFAULT_UPLOAD_MAX_FILES,
        max_bytes: int = DEFAULT_UPLOAD_MAX_BYTES,
    ) -> dict[str, Any]:
        clean_name = " ".join((project_name or "uploaded-project").split()).strip()[:120] or "uploaded-project"
        uid = f"upl-{uuid.uuid4().hex[:12]}"
        sdir = self.staging_dir / uid
        sdir.mkdir(parents=True, exist_ok=True)
        sess = _UploadSession(
            upload_id=uid,
            project_name=clean_name,
            staging_dir=sdir,
            max_files=max(1, int(max_files)),
            max_bytes=max(1024, int(max_bytes)),
        )
        with self._lock:
            self._sessions[uid] = sess
        return {
            "upload_id": uid,
            "project_name": clean_name,
            "max_files": sess.max_files,
            "max_bytes": sess.max_bytes,
        }

    def add_batch(self, upload_id: str, files: list[tuple[str, bytes]]) -> dict[str, Any]:
        with self._lock:
            sess = self._sessions.get(upload_id)
            if sess is None or sess.cancelled:
                raise IntakeError("UPLOAD_NOT_FOUND", f"Unknown or cancelled upload session: {upload_id}", status_code=404)

            canon_stage = sess.staging_dir.resolve()
            accepted = 0
            for raw_rel, payload in files:
                try:
                    rel_posix = validate_rel_archive_path(raw_rel)
                except PermissionError as exc:
                    raise IntakeError("UNSAFE_UPLOAD_PATH", str(exc), status_code=400) from exc

                prev_sz = sess.files_written.get(rel_posix)
                projected_files = len(sess.files_written) + (0 if prev_sz is not None else 1)
                if projected_files > sess.max_files:
                    raise IntakeError(
                        "UPLOAD_TOO_MANY_FILES",
                        f"Upload exceeds limit of {sess.max_files} files.",
                        status_code=400,
                    )
                cur_bytes = sum(sess.files_written.values()) - (prev_sz or 0) + len(payload)
                if cur_bytes > sess.max_bytes:
                    raise IntakeError(
                        "UPLOAD_TOO_LARGE",
                        f"Upload exceeds size limit of {sess.max_bytes} bytes.",
                        status_code=400,
                    )

                dst = (canon_stage / Path(*rel_posix.split("/"))).resolve(strict=False)
                try:
                    dst.relative_to(canon_stage)
                except ValueError as exc:
                    raise IntakeError("UNSAFE_UPLOAD_PATH", f"Escape attempt rejected: {raw_rel}", status_code=400) from exc

                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(payload)
                sess.files_written[rel_posix] = len(payload)
                accepted += 1

            return {
                "upload_id": upload_id,
                "batch_accepted": accepted,
                "total_files": len(sess.files_written),
                "total_bytes": sum(sess.files_written.values()),
            }

    def finalize(self, upload_id: str, dest_workspace: Path) -> dict[str, Any]:
        with self._lock:
            sess = self._sessions.pop(upload_id, None)
            if sess is None or sess.cancelled:
                raise IntakeError("UPLOAD_NOT_FOUND", f"Unknown or cancelled upload session: {upload_id}", status_code=404)
            if not sess.files_written:
                shutil.rmtree(sess.staging_dir, ignore_errors=True)
                raise IntakeError("EMPTY_UPLOAD", "Upload contained zero files.", status_code=400)

        rel_list = sorted(sess.files_written.keys())
        common_root = _strip_single_common_root(rel_list)
        if dest_workspace.exists():
            shutil.rmtree(dest_workspace, ignore_errors=True)
        dest_workspace.mkdir(parents=True, exist_ok=True)

        src_base = sess.staging_dir / common_root if common_root else sess.staging_dir
        for item in src_base.iterdir():
            shutil.move(str(item), str(dest_workspace / item.name))
        shutil.rmtree(sess.staging_dir, ignore_errors=True)

        display_name = common_root or sess.project_name
        return {
            "project_name": display_name,
            "files_count": len(rel_list),
            "bytes_count": sum(sess.files_written.values()),
            "stripped_root": common_root,
            "workspace_path": str(dest_workspace),
        }

    def cancel(self, upload_id: str) -> bool:
        with self._lock:
            sess = self._sessions.pop(upload_id, None)
            if sess is None:
                return False
            sess.cancelled = True
        shutil.rmtree(sess.staging_dir, ignore_errors=True)
        return True


# ---------------------------------------------------------------------------
# 2B. Local Folder / Single-File Pre-Scan & Native OS Folder Picker
# ---------------------------------------------------------------------------


def scan_local_path(
    raw_path: str,
    *,
    warn_files: int = DEFAULT_LOCAL_WARN_FILES,
    warn_bytes: int = DEFAULT_LOCAL_WARN_BYTES,
) -> dict[str, Any]:
    """Validate and pre-scan a local folder or file without copying it."""
    txt = (raw_path or "").strip()
    if not txt:
        raise IntakeError("EMPTY_PATH", "Please provide a local folder or file path.", status_code=400)
    try:
        expanded = Path(txt).expanduser()
        resolved = expanded.resolve()
    except OSError as exc:
        raise IntakeError("INVALID_PATH", f"Path could not be resolved: {exc}", status_code=400) from exc

    if not resolved.exists():
        raise IntakeError("PATH_NOT_FOUND", f"Path does not exist: {resolved}", status_code=404)
    if not os.access(resolved, os.R_OK):
        raise IntakeError("PATH_UNREADABLE", f"Path is not readable: {resolved}", status_code=403)

    if resolved.is_file():
        sz = resolved.stat().st_size
        lang = detect_language(resolved.name)
        return {
            "path": str(resolved),
            "name": resolved.name,
            "input_kind": "single_file",
            "total_files": 1,
            "total_bytes": sz,
            "skipped_count": 0,
            "will_skip_dirs": [],
            "languages": {lang: 1},
            "requires_confirmation": False,
            "warnings": [],
        }

    if not resolved.is_dir():
        raise IntakeError("INVALID_PATH", f"Path is neither a directory nor a regular file: {resolved}", status_code=400)

    matcher = IgnoreMatcher(resolved, respect_gitignore=True)
    lang_counts: dict[str, int] = {}
    will_skip: set[str] = set()
    total_files = 0
    total_bytes = 0
    skipped = 0
    visited_real_dirs: set[tuple[int, int]] = set()

    for root_str, dirnames, filenames in os.walk(resolved, followlinks=False):
        root_p = Path(root_str)
        try:
            st = root_p.stat()
            dkey = (st.st_dev, st.st_ino)
            if dkey in visited_real_dirs:
                dirnames[:] = []
                continue
            visited_real_dirs.add(dkey)
        except OSError:
            dirnames[:] = []
            continue

        rel_dir = root_p.relative_to(resolved).as_posix()
        rel_dir = "" if rel_dir == "." else rel_dir
        if rel_dir:
            matcher.load_gitignore(root_p, rel_dir)

        kept_dirs: list[str] = []
        for dn in sorted(dirnames):
            cand = root_p / dn
            if cand.is_symlink():
                skipped += 1
                continue
            rposix = f"{rel_dir}/{dn}" if rel_dir else dn
            if matcher.is_dir_ignored(rposix, dn):
                will_skip.add(dn)
                skipped += 1
                continue
            kept_dirs.append(dn)
        dirnames[:] = kept_dirs

        for fn in sorted(filenames):
            fp = root_p / fn
            if fp.is_symlink():
                skipped += 1
                continue
            rposix = f"{rel_dir}/{fn}" if rel_dir else fn
            if matcher.is_file_ignored(rposix, fn) is not None:
                skipped += 1
                continue
            try:
                fstat = fp.stat()
            except OSError:
                skipped += 1
                continue
            if not stat.S_ISREG(fstat.st_mode):
                skipped += 1
                continue
            total_files += 1
            total_bytes += int(fstat.st_size)
            lg = detect_language(rposix)
            lang_counts[lg] = lang_counts.get(lg, 0) + 1

    requires_conf = total_files > warn_files or total_bytes > warn_bytes
    warnings: list[str] = []
    if total_files == 0:
        warnings.append("No indexable files remained after ignore rules.")
    if requires_conf:
        warnings.append(
            f"Large folder ({total_files:,} files, {total_bytes / (1024 * 1024):.1f} MB) exceeds threshold; confirm before indexing."
        )

    return {
        "path": str(resolved),
        "name": resolved.name or str(resolved),
        "input_kind": "directory",
        "total_files": total_files,
        "total_bytes": total_bytes,
        "skipped_count": skipped,
        "will_skip_dirs": sorted(will_skip)[:20],
        "languages": dict(sorted(lang_counts.items())),
        "requires_confirmation": requires_conf,
        "warnings": warnings,
    }


def pick_local_folder(*, timeout_seconds: int = 60) -> dict[str, Any]:
    """Open OS-native folder dialog cleanly in a separate subprocess with timeout."""
    script = (
        "import sys\n"
        "import tkinter as tk\n"
        "from tkinter import filedialog\n"
        "if sys.platform == 'win32':\n"
        "    try:\n"
        "        import ctypes\n"
        "        ctypes.windll.user32.AllowSetForegroundWindow(-1)\n"
        "    except Exception:\n"
        "        pass\n"
        "root = tk.Tk()\n"
        "root.withdraw()\n"
        "root.attributes('-topmost', True)\n"
        "root.update()\n"
        "root.lift()\n"
        "try:\n"
        "    root.focus_force()\n"
        "except Exception:\n"
        "    pass\n"
        "p = filedialog.askdirectory(\n"
        "    parent=root,\n"
        "    title='Select folder to open in RepoLens',\n"
        "    mustexist=True,\n"
        ")\n"
        "root.destroy()\n"
        "print(p or '')\n"
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"status": "unavailable", "reason": "Folder picker timed out; type the full path instead."}
    except OSError as exc:
        return {"status": "unavailable", "reason": f"Picker failed ({exc}); type the full path instead."}

    if proc.returncode != 0:
        return {
            "status": "unavailable",
            "reason": "Native OS folder picker is unavailable in this environment; type the full path instead.",
        }
    chosen = (proc.stdout or "").strip()
    if not chosen:
        return {"status": "cancelled", "path": None}
    return {"status": "ok", "path": chosen}


# ---------------------------------------------------------------------------
# 2C. GitHub Intake (Public URL, Private PAT, Shallow Hooks-Disabled Clone, Zipball Fallback)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ParsedGitHubTarget:
    owner: str
    repo: str
    ref: str | None = None
    subpath: str | None = None
    clone_url: str = ""


def parse_github_url(raw: str) -> ParsedGitHubTarget:
    """Parse `owner/repo` or GitHub web/git URL cleanly and safely."""
    txt = (raw or "").strip()
    if not txt:
        raise IntakeError("INVALID_GITHUB_URL", "GitHub URL or `owner/repo` is empty.", status_code=400)
    if txt.startswith("-"):
        raise IntakeError("INVALID_GITHUB_URL", "Invalid repository specifier.", status_code=400)

    # Support shorthand `owner/repo`
    if "://" not in txt and "/" in txt and not txt.startswith("git@"):
        parts = [p for p in txt.strip("/").split("/") if p]
        if len(parts) == 2 and _OWNER_REPO_RE.match(parts[0]) and _OWNER_REPO_RE.match(parts[1].removesuffix(".git")):
            owner = parts[0]
            repo = parts[1].removesuffix(".git")
            return ParsedGitHubTarget(
                owner=owner,
                repo=repo,
                clone_url=f"https://github.com/{owner}/{repo}.git",
            )

    parsed = urllib.parse.urlparse(txt)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() != "github.com":
        raise IntakeError(
            "INVALID_GITHUB_URL",
            "Only `https://github.com/owner/repo` links or `owner/repo` shorthand are accepted.",
            status_code=400,
        )
    if parsed.username or parsed.password:
        raise IntakeError(
            "CREDENTIALS_IN_URL",
            "Do not embed tokens or passwords in the repository URL; use Sign in with Token instead.",
            status_code=400,
        )

    segs = [s for s in parsed.path.split("/") if s]
    if len(segs) < 2:
        raise IntakeError("INVALID_GITHUB_URL", "URL must include owner and repository name.", status_code=400)
    owner = segs[0]
    repo = segs[1].removesuffix(".git")
    if not _OWNER_REPO_RE.match(owner) or not _OWNER_REPO_RE.match(repo):
        raise IntakeError("INVALID_GITHUB_URL", "Invalid GitHub owner or repository name.", status_code=400)

    ref: str | None = None
    subpath: str | None = None
    if len(segs) >= 4 and segs[2] in ("tree", "commit"):
        ref_candidate = segs[3]
        if ref_candidate.startswith("-") or ".." in ref_candidate:
            raise IntakeError("INVALID_GITHUB_REF", "Unsafe git ref rejected.", status_code=400)
        ref = ref_candidate
        if len(segs) > 4:
            sub_raw = "/".join(segs[4:])
            try:
                subpath = validate_rel_archive_path(sub_raw)
            except PermissionError as exc:
                raise IntakeError("INVALID_GITHUB_SUBPATH", str(exc), status_code=400) from exc

    return ParsedGitHubTarget(
        owner=owner,
        repo=repo,
        ref=ref,
        subpath=subpath,
        clone_url=f"https://github.com/{owner}/{repo}.git",
    )


class GitHubClient:
    """Offline-clean GitHub API + shallow-clone client (network invoked ONLY inside methods)."""

    def __init__(
        self,
        *,
        api_base: str = "https://api.github.com",
        web_base: str = "https://github.com",
        timeout_seconds: int = DEFAULT_GITHUB_TIMEOUT_S,
        max_repo_bytes: int = DEFAULT_GITHUB_MAX_REPO_BYTES,
        max_files: int = DEFAULT_GITHUB_MAX_FILES,
        git_executable: str | None = None,
        redactor: SecretRedactor | None = None,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        self.web_base = web_base.rstrip("/")
        self.timeout_seconds = max(1, int(timeout_seconds))
        self.max_repo_bytes = max(1024, int(max_repo_bytes))
        self.max_files = max(1, int(max_files))
        self._git_override = git_executable
        self.redactor = redactor or SecretRedactor()

    def _resolve_git(self) -> str | None:
        if self._git_override is not None:
            return self._git_override or None
        return shutil.which("git")

    def _api_request(
        self,
        path_or_url: str,
        *,
        token: str | None = None,
        accept: str = "application/vnd.github+json",
    ) -> tuple[Any, dict[str, str]]:
        url = path_or_url if path_or_url.startswith("http") else f"{self.api_base}{path_or_url}"
        headers = {
            "Accept": accept,
            "User-Agent": "RepoLens-LocalUI/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=min(30, self.timeout_seconds)) as resp:
                raw = resp.read()
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                if accept == "application/vnd.github+json":
                    return json.loads(raw.decode("utf-8", errors="replace")), resp_headers
                return raw, resp_headers
        except urllib.error.HTTPError as exc:
            err_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
            if exc.code == 401:
                raise IntakeError(
                    "GITHUB_BAD_TOKEN",
                    "GitHub token is invalid or expired. Sign in again with a valid read-only token.",
                    status_code=401,
                ) from exc
            if exc.code == 403:
                rem = err_headers.get("x-ratelimit-remaining", "")
                reset = err_headers.get("x-ratelimit-reset", "")
                if rem == "0":
                    raise IntakeError(
                        "GITHUB_RATE_LIMITED",
                        f"GitHub API rate limit exceeded (reset epoch: {reset or 'unknown'}).",
                        status_code=429,
                        detail={"reset": reset},
                    ) from exc
                raise IntakeError(
                    "GITHUB_INSUFFICIENT_SCOPE",
                    "Token lacks required read-only permissions (needs Contents: read and Metadata: read).",
                    status_code=403,
                ) from exc
            if exc.code == 404:
                raise IntakeError(
                    "GITHUB_NOT_FOUND_OR_PRIVATE",
                    "Repository or ref not found (GitHub returns 404 both when a repo does not exist and when a private repo is accessed without a valid token).",
                    status_code=404,
                ) from exc
            raise IntakeError(
                "GITHUB_HTTP_ERROR",
                self.redactor.redact(f"GitHub API returned HTTP {exc.code}: {exc.reason}"),
                status_code=502,
            ) from exc
        except urllib.error.URLError as exc:
            raise IntakeError(
                "GITHUB_NETWORK_UNREACHABLE",
                "Network unreachable while contacting GitHub. Use 'Open a folder' or 'Upload' to work fully offline.",
                status_code=503,
            ) from exc
        except OSError as exc:
            raise IntakeError(
                "GITHUB_REQUEST_FAILED",
                self.redactor.redact(f"GitHub request failed: {exc}"),
                status_code=502,
            ) from exc

    def exchange_oauth_code(
        self,
        *,
        client_id: str,
        client_secret: str,
        code: str,
        redirect_uri: str,
    ) -> str:
        """Exchange a GitHub OAuth authorization code for an access token."""
        self.redactor.register(client_secret)
        payload = urllib.parse.urlencode(
            {
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.web_base}/login/oauth/access_token",
            data=payload,
            method="POST",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "RepoLens-UI/1.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                data = json.loads(raw) if raw else {}
        except urllib.error.URLError as exc:
            raise IntakeError(
                "GITHUB_NETWORK_UNREACHABLE",
                "Network unreachable while completing GitHub OAuth sign-in.",
                status_code=503,
            ) from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise IntakeError(
                "GITHUB_OAUTH_FAILED",
                self.redactor.redact(f"GitHub OAuth token exchange failed: {exc}"),
                status_code=502,
            ) from exc
        if not isinstance(data, dict) or data.get("error"):
            err_msg = str(
                (data or {}).get("error_description")
                or (data or {}).get("error")
                or "GitHub OAuth authorization failed."
            )
            raise IntakeError("GITHUB_OAUTH_FAILED", self.redactor.redact(err_msg), status_code=401)
        tok = str(data.get("access_token", "")).strip()
        if not tok:
            raise IntakeError("GITHUB_OAUTH_FAILED", "GitHub OAuth did not return an access token.", status_code=401)
        self.redactor.register(tok)
        return tok

    def verify_token(self, token: str) -> dict[str, Any]:
        data, _ = self._api_request("/user", token=token)
        login = str(data.get("login", ""))
        if not login:
            raise IntakeError("GITHUB_BAD_TOKEN", "Could not verify GitHub user for token.", status_code=401)
        return {"login": login, "name": data.get("name") or login}

    def list_user_repos(
        self,
        token: str,
        *,
        query: str = "",
        visibility: str = "all",
        page: int = 1,
        per_page: int = 50,
    ) -> dict[str, Any]:
        q_clean = query.strip().lower()
        vis_clean = visibility.strip().lower()
        per_p = max(1, min(100, int(per_page)))
        pg = max(1, int(page))
        path = (
            f"/user/repos?affiliation=owner,collaborator,organization_member"
            f"&sort=updated&per_page={per_p}&page={pg}"
        )
        data, _ = self._api_request(path, token=token)
        raw_list = data if isinstance(data, list) else []
        repos: list[dict[str, Any]] = []
        for item in raw_list:
            is_priv = bool(item.get("private", False))
            if vis_clean == "public" and is_priv:
                continue
            if vis_clean == "private" and not is_priv:
                continue
            full_name = str(item.get("full_name", ""))
            desc = str(item.get("description") or "")
            if q_clean and q_clean not in full_name.lower() and q_clean not in desc.lower():
                continue
            repos.append(
                {
                    "full_name": full_name,
                    "owner": str((item.get("owner") or {}).get("login", "")),
                    "name": str(item.get("name", "")),
                    "description": desc,
                    "private": is_priv,
                    "default_branch": str(item.get("default_branch", "main")),
                    "size_kb": int(item.get("size", 0)),
                    "updated_at": str(item.get("updated_at", "")),
                    "language": item.get("language"),
                }
            )
        return {"page": pg, "per_page": per_p, "has_more": len(raw_list) >= per_p, "repos": repos}

    def inspect_repo_refs(
        self,
        owner: str,
        repo: str,
        *,
        token: str | None = None,
    ) -> dict[str, Any]:
        meta, _ = self._api_request(f"/repos/{owner}/{repo}", token=token)
        size_kb = int(meta.get("size", 0))
        if size_kb * 1024 > self.max_repo_bytes:
            raise IntakeError(
                "GITHUB_REPO_TOO_LARGE",
                f"Repository size ({size_kb / 1024:.1f} MB) exceeds configured limit ({self.max_repo_bytes / (1024 * 1024):.0f} MB). Pass a subdirectory path or open locally instead.",
                status_code=400,
                detail={"size_kb": size_kb},
            )
        default_branch = str(meta.get("default_branch", "main"))
        branches_raw, _ = self._api_request(f"/repos/{owner}/{repo}/branches?per_page=100", token=token)
        tags_raw, _ = self._api_request(f"/repos/{owner}/{repo}/tags?per_page=50", token=token)
        return {
            "full_name": str(meta.get("full_name", f"{owner}/{repo}")),
            "private": bool(meta.get("private", False)),
            "default_branch": default_branch,
            "size_kb": size_kb,
            "branches": [str(b.get("name")) for b in branches_raw if isinstance(b, dict) and b.get("name")],
            "tags": [str(t.get("name")) for t in tags_raw if isinstance(t, dict) and t.get("name")],
        }

    def preview_tree(
        self,
        owner: str,
        repo: str,
        *,
        ref: str = "HEAD",
        token: str | None = None,
    ) -> dict[str, Any]:
        safe_ref = urllib.parse.quote(ref or "HEAD", safe="/._-")
        data, _ = self._api_request(
            f"/repos/{owner}/{repo}/git/trees/{safe_ref}?recursive=1",
            token=token,
        )
        raw_tree = data.get("tree", []) if isinstance(data, dict) else []
        truncated = bool(data.get("truncated", False)) if isinstance(data, dict) else False
        entries = [
            {
                "path": str(item.get("path", "")),
                "type": str(item.get("type", "blob")),
                "size": int(item.get("size", 0)) if item.get("size") is not None else 0,
            }
            for item in raw_tree[:1500]
            if isinstance(item, dict)
        ]
        return {
            "ref": ref,
            "truncated": truncated or len(raw_tree) > 1500,
            "total_entries": len(raw_tree),
            "entries": entries,
        }

    def _git_version_tuple(self, git_exe: str) -> tuple[int, int]:
        try:
            proc = subprocess.run(
                [git_exe, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            m = _GIT_VER_RE.search(proc.stdout or "")
            if m:
                return int(m.group(1)), int(m.group(2))
        except OSError:
            pass
        return (2, 0)

    def _clean_git_config_credentials(self, clone_dir: Path, clone_url: str, token: str | None) -> None:
        cfg_file = clone_dir / ".git" / "config"
        if not cfg_file.is_file():
            return
        raw = cfg_file.read_text(encoding="utf-8", errors="replace")
        # Strip any accidental url-embedded credentials and replace with bare clone URL
        cleaned = re.sub(r"(https?://)[^@\s]+@", r"\1", raw)
        cleaned = re.sub(r"(?im)^\s*extraheader\s*=.*$", "", cleaned)
        if token and token in cleaned:
            raise RuntimeError("Credential leakage detected in cloned .git/config")
        if cleaned != raw:
            cfg_file.write_text(cleaned, encoding="utf-8")

    def import_repository(
        self,
        *,
        owner: str,
        repo: str,
        dest_workspace: Path,
        ref: str | None = None,
        subpath: str | None = None,
        token: str | None = None,
        use_system_credentials: bool = False,
        clone_url_override: str | None = None,
        allow_file_scheme: bool = False,
        cancel_event: threading.Event | None = None,
    ) -> dict[str, Any]:
        """Fetch repository into `dest_workspace` safely via shallow git clone or zipball fallback."""
        if dest_workspace.exists():
            shutil.rmtree(dest_workspace, ignore_errors=True)
        dest_workspace.mkdir(parents=True, exist_ok=True)

        clone_url = clone_url_override or f"{self.web_base}/{owner}/{repo}.git"
        parsed_c = urllib.parse.urlparse(clone_url)
        if parsed_c.scheme == "file" and not allow_file_scheme:
            raise IntakeError("INVALID_CLONE_SCHEME", "file:// clone scheme disallowed.", status_code=400)

        git_exe = self._resolve_git()
        method_used = "git_shallow"
        git_commit: str | None = None

        if git_exe is not None:
            tmp_dir = Path(tempfile.mkdtemp(prefix="repolens-git-"))
            empty_hooks = tmp_dir / "empty_hooks"
            empty_hooks.mkdir(parents=True, exist_ok=True)
            stage_clone = tmp_dir / "repo"
            askpass_script: Path | None = None
            try:
                env = os.environ.copy()
                env["GIT_TERMINAL_PROMPT"] = "0"
                if not use_system_credentials:
                    env["GIT_CONFIG_NOSYSTEM"] = "1"
                    env["GIT_CONFIG_GLOBAL"] = str(tmp_dir / "empty_gitconfig")
                    (tmp_dir / "empty_gitconfig").write_text("", encoding="utf-8")

                git_ver = self._git_version_tuple(git_exe)
                if token:
                    self.redactor.register(token)
                    origin_prefix = f"{parsed_c.scheme}://{parsed_c.netloc}/"
                    if git_ver >= (2, 31):
                        b64 = base64.b64encode(f"x-access-token:{token}".encode()).decode("ascii")
                        env["GIT_CONFIG_COUNT"] = "1"
                        env["GIT_CONFIG_KEY_0"] = f"http.{origin_prefix}.extraheader"
                        env["GIT_CONFIG_VALUE_0"] = f"Authorization: Basic {b64}"
                    else:
                        if os.name == "nt":
                            askpass_script = tmp_dir / "askpass.cmd"
                            askpass_script.write_text(
                                f"@echo off\r\necho {token}\r\n", encoding="utf-8"
                            )
                        else:
                            askpass_script = tmp_dir / "askpass.sh"
                            askpass_script.write_text(
                                f"#!/bin/sh\nprintf '%s\\n' '{token}'\n", encoding="utf-8"
                            )
                            os.chmod(askpass_script, 0o700)
                        env["GIT_ASKPASS"] = str(askpass_script)

                cmd = [
                    git_exe,
                    "clone",
                    "--depth",
                    "1",
                    "--no-recurse-submodules",
                    "-c",
                    f"core.hooksPath={empty_hooks}",
                    "-c",
                    "submodule.recurse=false",
                    "-c",
                    "filter.lfs.smudge=",
                    "-c",
                    "filter.lfs.required=false",
                ]
                if not use_system_credentials:
                    cmd.extend(["-c", "credential.helper="])
                if ref and not _SHA_RE.fullmatch(ref):
                    cmd.extend(["--branch", ref])
                cmd.extend(["--", clone_url, str(stage_clone)])

                def _run_git(argv: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
                    proc = subprocess.Popen(
                        argv,
                        cwd=str(cwd) if cwd else None,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        env=env,
                    )
                    deadline = time.monotonic() + self.timeout_seconds
                    while proc.poll() is None:
                        if cancel_event is not None and cancel_event.is_set():
                            proc.terminate()
                            raise IntakeError("CANCELLED", "GitHub import cancelled by user.", status_code=499)
                        if time.monotonic() > deadline:
                            proc.kill()
                            raise IntakeError(
                                "GITHUB_CLONE_TIMEOUT",
                                f"Git clone timed out after {self.timeout_seconds} seconds.",
                                status_code=504,
                            )
                        time.sleep(0.1)
                    out_s, err_s = proc.communicate()
                    return proc.returncode, out_s or "", err_s or ""

                if ref and _SHA_RE.fullmatch(ref):
                    stage_clone.mkdir(parents=True, exist_ok=True)
                    rc, out_s, err_s = _run_git([git_exe, "-C", str(stage_clone), "init"])
                    if rc == 0:
                        rc, out_s, err_s = _run_git([git_exe, "-C", str(stage_clone), "remote", "add", "origin", clone_url])
                    if rc == 0:
                        fetch_cmd = [
                            git_exe,
                            "-C",
                            str(stage_clone),
                            "-c",
                            f"core.hooksPath={empty_hooks}",
                            "-c",
                            "submodule.recurse=false",
                            "fetch",
                            "--depth",
                            "1",
                            "origin",
                            ref,
                        ]
                        rc, out_s, err_s = _run_git(fetch_cmd)
                    if rc == 0:
                        rc, out_s, err_s = _run_git(
                            [git_exe, "-C", str(stage_clone), "-c", f"core.hooksPath={empty_hooks}", "checkout", "--detach", "FETCH_HEAD"]
                        )
                    returncode, stdout_s, stderr_s = rc, out_s, err_s
                else:
                    returncode, stdout_s, stderr_s = _run_git(cmd)

                if returncode != 0:
                    clean_err = self.redactor.redact((stderr_s or stdout_s or "").strip())
                    low_err = clean_err.lower()
                    if "authentication failed" in low_err or "could not read username" in low_err or "401" in low_err:
                        raise IntakeError(
                            "GITHUB_AUTH_FAILED",
                            "Authentication failed. Provide a valid token or configure local Git credentials.",
                            status_code=401,
                        )
                    if "not found" in low_err or "repository" in low_err and "not found" in low_err:
                        raise IntakeError(
                            "GITHUB_NOT_FOUND_OR_PRIVATE",
                            "Repository not found or private without token.",
                            status_code=404,
                        )
                    raise IntakeError(
                        "GITHUB_CLONE_FAILED",
                        f"Git clone failed: {clean_err[:400]}",
                        status_code=502,
                    )

                self._clean_git_config_credentials(stage_clone, clone_url, token)

                rev_proc = subprocess.run(
                    [git_exe, "-C", str(stage_clone), "rev-parse", "HEAD"],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                    env=env,
                )
                if rev_proc.returncode == 0:
                    git_commit = rev_proc.stdout.strip() or None

                src_root = stage_clone
                if subpath:
                    sub_target = (stage_clone / Path(*subpath.split("/"))).resolve(strict=False)
                    try:
                        sub_target.relative_to(stage_clone.resolve())
                    except ValueError as exc:
                        raise IntakeError("INVALID_GITHUB_SUBPATH", "Subpath escapes repository.", status_code=400) from exc
                    if not sub_target.exists():
                        raise IntakeError("GITHUB_SUBPATH_NOT_FOUND", f"Subpath '{subpath}' does not exist in repository.", status_code=404)
                    src_root = sub_target

                file_count = 0
                for cur, dirs, files in os.walk(src_root, followlinks=False):
                    dirs[:] = [d for d in dirs if d != ".git"]
                    rel_d = Path(cur).relative_to(src_root)
                    (dest_workspace / rel_d).mkdir(parents=True, exist_ok=True)
                    for fn in files:
                        fp = Path(cur) / fn
                        if fp.is_symlink():
                            continue
                        file_count += 1
                        if file_count > self.max_files:
                            raise IntakeError(
                                "GITHUB_TOO_MANY_FILES",
                                f"Repository exceeds limit of {self.max_files} files.",
                                status_code=400,
                            )
                        shutil.copy2(fp, dest_workspace / rel_d / fn)
                if file_count == 0:
                    raise IntakeError("GITHUB_EMPTY_REPO", "Cloned repository contains zero indexable files.", status_code=400)

                return {
                    "owner": owner,
                    "repo": repo,
                    "ref": ref,
                    "subpath": subpath,
                    "git_commit": git_commit,
                    "method": method_used,
                    "files_count": file_count,
                    "workspace_path": str(dest_workspace),
                }
            finally:
                if askpass_script is not None and askpass_script.exists():
                    askpass_script.unlink(missing_ok=True)
                shutil.rmtree(tmp_dir, ignore_errors=True)

        # Fallback: zipball download via stdlib urllib (offline if tests pass stub api_base)
        method_used = "zipball"
        zip_ref = ref or "HEAD"
        zbytes, _ = self._api_request(
            f"/repos/{owner}/{repo}/zipball/{urllib.parse.quote(zip_ref, safe='._-/')}",
            token=token,
            accept="*/*",
        )
        if not isinstance(zbytes, (bytes, bytearray)):
            raise IntakeError("GITHUB_ZIPBALL_FAILED", "GitHub zipball endpoint did not return binary archive.", status_code=502)

        extract_res = extract_zip_safely(
            bytes(zbytes),
            dest_workspace,
            max_files=self.max_files,
            max_extracted_bytes=self.max_repo_bytes,
        )
        if subpath:
            sub_dir = (dest_workspace / Path(*subpath.split("/"))).resolve(strict=False)
            try:
                sub_dir.relative_to(dest_workspace.resolve())
            except ValueError as exc:
                raise IntakeError("INVALID_GITHUB_SUBPATH", "Subpath escapes repository.", status_code=400) from exc
            if not sub_dir.exists():
                raise IntakeError("GITHUB_SUBPATH_NOT_FOUND", f"Subpath '{subpath}' not found.", status_code=404)
            tmp_sub = dest_workspace.parent / (dest_workspace.name + "_sub")
            shutil.move(str(sub_dir), str(tmp_sub))
            shutil.rmtree(dest_workspace, ignore_errors=True)
            shutil.move(str(tmp_sub), str(dest_workspace))

        return {
            "owner": owner,
            "repo": repo,
            "ref": ref,
            "subpath": subpath,
            "git_commit": git_commit,
            "method": method_used,
            "files_count": extract_res["files_extracted"],
            "workspace_path": str(dest_workspace),
        }
