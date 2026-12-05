"""Deterministic filesystem discovery with symlink-loop, ignore, and permission guards."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

from repolens.config import IndexConfig
from repolens.graph.enums import ParseStatus, Tier
from repolens.graph.ids import hash_bytes, make_diagnostic_id, make_file_id
from repolens.graph.ir import DiagnosticRecord, FileRecord
from repolens.ingest.decoding import decode_bytes, is_binary_bytes
from repolens.ingest.ignore import IgnoreMatcher, is_test_path
from repolens.ingest.language import detect_language
from repolens.metrics.loc import count_loc


@dataclass(frozen=True, slots=True)
class DiscoveredSource:
    """An ingested source file ready for adapter extraction."""

    file_record: FileRecord
    content: str
    raw_bytes: bytes


@dataclass(slots=True)
class DiscoveryResult:
    """Outputs from the ingestion stage."""

    input_kind: str
    root_name: str
    root_path: str
    git_commit: str | None
    files: list[FileRecord]
    sources: list[DiscoveredSource]
    diagnostics: list[DiagnosticRecord]


def read_git_commit_offline(root_dir: Path) -> str | None:
    """Read HEAD commit hash from .git directory offline without executing git."""
    git_entry = root_dir / ".git"
    if not git_entry.exists():
        return None

    git_dir = git_entry
    if git_entry.is_file():
        try:
            text = git_entry.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return None
        if text.startswith("gitdir:"):
            raw_target = text[len("gitdir:") :].strip()
            candidate = Path(raw_target)
            git_dir = candidate if candidate.is_absolute() else (root_dir / candidate).resolve()
        else:
            return None

    head_path = git_dir / "HEAD"
    if not head_path.is_file():
        return None
    try:
        head = head_path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None

    if not head.startswith("ref: "):
        return head if len(head) >= 7 else None

    ref_rel = head[5:].strip()
    ref_file = git_dir / ref_rel
    if ref_file.is_file():
        try:
            return ref_file.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            return None

    packed_refs = git_dir / "packed-refs"
    if packed_refs.is_file():
        try:
            for line in packed_refs.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line or line.startswith("#") or line.startswith("^"):
                    continue
                parts = line.split(" ", 1)
                if len(parts) == 2 and parts[1].strip() == ref_rel:
                    return parts[0].strip()
        except OSError:
            return None
    return None


def discover_codebase(
    config: IndexConfig,
    tier_lookup: dict[str, Tier] | None = None,
) -> DiscoveryResult:
    """Discover and ingest a git repo, directory, or single file deterministically."""
    target = config.target_path.resolve()
    if not target.exists():
        raise FileNotFoundError(f"Target path does not exist: {config.target_path}")

    tiers = tier_lookup or {}
    files: list[FileRecord] = []
    sources: list[DiscoveredSource] = []
    diagnostics: list[DiagnosticRecord] = []
    diag_ordinals: dict[tuple[str, str], int] = {}

    def add_diag(file_path: str, severity: str, reason_code: str, message: str) -> None:
        key = (file_path, reason_code)
        ordinal = diag_ordinals.get(key, 0)
        diag_ordinals[key] = ordinal + 1
        diagnostics.append(
            DiagnosticRecord(
                id=make_diagnostic_id(file_path, "ingest", reason_code, message, ordinal),
                file_path=file_path,
                stage="ingest",
                severity=severity,
                reason_code=reason_code,
                message=message,
            )
        )

    if target.is_file():
        input_kind = "single_file"
        root_name = target.name
        root_path = str(target)
        git_commit = None
        _ingest_single_file(
            file_path=target,
            repo_rel_path=target.name,
            config=config,
            tiers=tiers,
            files=files,
            sources=sources,
            add_diag=add_diag,
            ignore_reason=None,
        )
        return DiscoveryResult(
            input_kind=input_kind,
            root_name=root_name,
            root_path=root_path,
            git_commit=git_commit,
            files=files,
            sources=sources,
            diagnostics=diagnostics,
        )

    git_commit = read_git_commit_offline(target)
    input_kind = "git_repo" if (target / ".git").exists() else "directory"
    root_name = target.name
    root_path = str(target)
    matcher = IgnoreMatcher(
        target,
        respect_gitignore=config.respect_gitignore,
        extra_ignore_dirs=config.extra_ignore_dirs,
    )

    visited_dirs: set[tuple[int, int]] = set()
    try:
        root_stat = os.stat(target)
        if root_stat.st_ino != 0:
            visited_dirs.add((root_stat.st_dev, root_stat.st_ino))
    except OSError:
        pass

    def walk_dir(current_dir: Path, rel_prefix: str) -> None:
        try:
            with os.scandir(current_dir) as it:
                entries = sorted(it, key=lambda e: e.name)
        except PermissionError as exc:
            add_diag(rel_prefix or ".", "error", "PERMISSION_ERROR", str(exc))
            return
        except OSError as exc:
            add_diag(rel_prefix or ".", "error", "OS_ERROR", str(exc))
            return

        if rel_prefix:
            matcher.load_gitignore(current_dir, rel_prefix)

        for entry in entries:
            rel_posix = f"{rel_prefix}/{entry.name}" if rel_prefix else entry.name
            entry_path = Path(entry.path)

            try:
                is_link = entry.is_symlink()
                st = os.stat(entry_path, follow_symlinks=True)
            except OSError as exc:
                reason = "BROKEN_SYMLINK" if entry.is_symlink() else "PERMISSION_ERROR"
                add_diag(rel_posix, "warning", reason, str(exc))
                continue

            if stat.S_ISDIR(st.st_mode):
                if matcher.is_dir_ignored(rel_posix, entry.name):
                    continue
                dir_key = (st.st_dev, st.st_ino)
                if st.st_ino != 0 and dir_key in visited_dirs:
                    add_diag(
                        rel_posix,
                        "warning",
                        "SYMLINK_LOOP",
                        f"Skipping directory cycle at {rel_posix}",
                    )
                    continue
                if is_link:
                    # Also guard symlink loops via resolved realpath comparison on Windows
                    # where st_ino may be 0 on some filesystems.
                    try:
                        resolved_target = entry_path.resolve()
                        if target == resolved_target or resolved_target in target.parents:
                            add_diag(
                                rel_posix,
                                "warning",
                                "SYMLINK_LOOP",
                                f"Skipping symlink cycle to ancestor at {rel_posix}",
                            )
                            continue
                    except OSError:
                        pass
                if st.st_ino != 0:
                    visited_dirs.add(dir_key)
                walk_dir(entry_path, rel_posix)
            elif stat.S_ISREG(st.st_mode):
                ignore_reason = matcher.is_file_ignored(rel_posix, entry.name)
                _ingest_single_file(
                    file_path=entry_path,
                    repo_rel_path=rel_posix,
                    config=config,
                    tiers=tiers,
                    files=files,
                    sources=sources,
                    add_diag=add_diag,
                    ignore_reason=ignore_reason,
                    file_size=st.st_size,
                )

    walk_dir(target, "")

    files.sort(key=lambda f: f.repo_rel_path)
    sources.sort(key=lambda s: s.file_record.repo_rel_path)
    diagnostics.sort(key=lambda d: (d.file_path, d.reason_code, d.id))

    return DiscoveryResult(
        input_kind=input_kind,
        root_name=root_name,
        root_path=root_path,
        git_commit=git_commit,
        files=files,
        sources=sources,
        diagnostics=diagnostics,
    )


def _ingest_single_file(
    *,
    file_path: Path,
    repo_rel_path: str,
    config: IndexConfig,
    tiers: dict[str, Tier],
    files: list[FileRecord],
    sources: list[DiscoveredSource],
    add_diag: object,
    ignore_reason: str | None,
    file_size: int | None = None,
) -> None:
    from collections.abc import Callable

    emit_diag: Callable[[str, str, str, str], None] = add_diag  # type: ignore[assignment]
    file_id = make_file_id(repo_rel_path)
    test_flag = is_test_path(repo_rel_path)

    if file_size is None:
        try:
            file_size = file_path.stat().st_size
        except OSError as exc:
            emit_diag(repo_rel_path, "error", "PERMISSION_ERROR", str(exc))
            files.append(
                FileRecord(
                    id=file_id,
                    repo_rel_path=repo_rel_path,
                    language=detect_language(repo_rel_path),
                    tier=Tier.TIER_0,
                    size_bytes=0,
                    content_hash=hash_bytes(b""),
                    encoding="unknown",
                    loc_total=0,
                    loc_code=0,
                    loc_comment=0,
                    loc_blank=0,
                    parse_status=ParseStatus.ERROR,
                    is_test=test_flag,
                )
            )
            return

    if ignore_reason is not None:
        lang = detect_language(repo_rel_path)
        emit_diag(
            repo_rel_path,
            "info",
            ignore_reason,
            f"Skipped ignored file ({ignore_reason})",
        )
        files.append(
            FileRecord(
                id=file_id,
                repo_rel_path=repo_rel_path,
                language=lang,
                tier=tiers.get(lang, Tier.TIER_0),
                size_bytes=file_size,
                content_hash=hash_bytes(b""),
                encoding="skipped",
                loc_total=0,
                loc_code=0,
                loc_comment=0,
                loc_blank=0,
                parse_status=ParseStatus.SKIPPED,
                is_test=test_flag,
            )
        )
        return

    if file_size > config.max_file_size_bytes:
        lang = detect_language(repo_rel_path)
        emit_diag(
            repo_rel_path,
            "warning",
            "TOO_LARGE",
            f"File size {file_size} exceeds max_file_size_bytes={config.max_file_size_bytes}",
        )
        files.append(
            FileRecord(
                id=file_id,
                repo_rel_path=repo_rel_path,
                language=lang,
                tier=tiers.get(lang, Tier.TIER_0),
                size_bytes=file_size,
                content_hash=hash_bytes(b""),
                encoding="skipped",
                loc_total=0,
                loc_code=0,
                loc_comment=0,
                loc_blank=0,
                parse_status=ParseStatus.SKIPPED,
                is_test=test_flag,
            )
        )
        return

    try:
        raw_bytes = file_path.read_bytes()
    except PermissionError as exc:
        lang = detect_language(repo_rel_path)
        emit_diag(repo_rel_path, "error", "PERMISSION_ERROR", str(exc))
        files.append(
            FileRecord(
                id=file_id,
                repo_rel_path=repo_rel_path,
                language=lang,
                tier=Tier.TIER_0,
                size_bytes=file_size,
                content_hash=hash_bytes(b""),
                encoding="error",
                loc_total=0,
                loc_code=0,
                loc_comment=0,
                loc_blank=0,
                parse_status=ParseStatus.ERROR,
                is_test=test_flag,
            )
        )
        return
    except OSError as exc:
        lang = detect_language(repo_rel_path)
        emit_diag(repo_rel_path, "error", "OS_ERROR", str(exc))
        files.append(
            FileRecord(
                id=file_id,
                repo_rel_path=repo_rel_path,
                language=lang,
                tier=Tier.TIER_0,
                size_bytes=file_size,
                content_hash=hash_bytes(b""),
                encoding="error",
                loc_total=0,
                loc_code=0,
                loc_comment=0,
                loc_blank=0,
                parse_status=ParseStatus.ERROR,
                is_test=test_flag,
            )
        )
        return

    content_hash = hash_bytes(raw_bytes)
    lang = detect_language(repo_rel_path, raw_bytes)
    tier = tiers.get(lang, Tier.TIER_0)

    if is_binary_bytes(raw_bytes):
        emit_diag(repo_rel_path, "info", "BINARY_FILE", "Skipped binary file")
        files.append(
            FileRecord(
                id=file_id,
                repo_rel_path=repo_rel_path,
                language=lang,
                tier=Tier.TIER_0,
                size_bytes=len(raw_bytes),
                content_hash=content_hash,
                encoding="binary",
                loc_total=0,
                loc_code=0,
                loc_comment=0,
                loc_blank=0,
                parse_status=ParseStatus.SKIPPED,
                is_test=test_flag,
            )
        )
        return

    if config.languages is not None and lang not in config.languages:
        emit_diag(
            repo_rel_path,
            "info",
            "LANGUAGE_FILTERED",
            f"Skipped language '{lang}' outside filter",
        )
        files.append(
            FileRecord(
                id=file_id,
                repo_rel_path=repo_rel_path,
                language=lang,
                tier=tier,
                size_bytes=len(raw_bytes),
                content_hash=content_hash,
                encoding="filtered",
                loc_total=0,
                loc_code=0,
                loc_comment=0,
                loc_blank=0,
                parse_status=ParseStatus.SKIPPED,
                is_test=test_flag,
            )
        )
        return

    text, encoding, fallback_code = decode_bytes(raw_bytes)
    if fallback_code is not None:
        emit_diag(
            repo_rel_path,
            "warning",
            fallback_code,
            f"Decoded non-UTF8 file using fallback encoding '{encoding}'",
        )

    if len(raw_bytes) == 0:
        emit_diag(repo_rel_path, "info", "EMPTY_FILE", "File is empty (0 bytes)")

    loc_total, loc_code, loc_comment, loc_blank = count_loc(text, lang)
    file_rec = FileRecord(
        id=file_id,
        repo_rel_path=repo_rel_path,
        language=lang,
        tier=tier,
        size_bytes=len(raw_bytes),
        content_hash=content_hash,
        encoding=encoding,
        loc_total=loc_total,
        loc_code=loc_code,
        loc_comment=loc_comment,
        loc_blank=loc_blank,
        parse_status=ParseStatus.PARSED,
        is_test=test_flag,
    )
    files.append(file_rec)
    sources.append(DiscoveredSource(file_record=file_rec, content=text, raw_bytes=raw_bytes))
