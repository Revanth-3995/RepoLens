"""SourceReader: re-reads source slices by byte range with content_hash verification."""

from __future__ import annotations

from pathlib import Path

from repolens.graph.ids import hash_bytes
from repolens.graph.ir import FileRecord, SnapshotRecord


class SourceIntegrityError(ValueError):
    """Raised when an indexed file's on-disk hash does not match Snapshot metadata."""


class SourceReader:
    """Reads exact byte-offset source spans for Phase 3 body extraction."""

    def read_bytes(
        self,
        snapshot: SnapshotRecord,
        file_rec: FileRecord,
        start_byte: int,
        end_byte: int,
        *,
        verify_hash: bool = True,
    ) -> bytes:
        """Read raw bytes [start_byte:end_byte] and optionally verify file content_hash."""
        file_path = self.resolve_file_path(snapshot, file_rec)
        raw = file_path.read_bytes()

        if verify_hash:
            actual_hash = hash_bytes(raw)
            if actual_hash != file_rec.content_hash:
                raise SourceIntegrityError(
                    f"Content hash mismatch for {file_rec.repo_rel_path}: "
                    f"expected {file_rec.content_hash}, got {actual_hash}"
                )

        if start_byte < 0 or end_byte < start_byte or end_byte > len(raw):
            raise ValueError(
                f"Byte range [{start_byte}:{end_byte}] out of bounds for "
                f"{file_rec.repo_rel_path} (size {len(raw)})"
            )
        return raw[start_byte:end_byte]

    def read_text(
        self,
        snapshot: SnapshotRecord,
        file_rec: FileRecord,
        start_byte: int,
        end_byte: int,
        *,
        verify_hash: bool = True,
    ) -> str:
        """Read and decode a source slice using the recorded file encoding."""
        raw_slice = self.read_bytes(
            snapshot,
            file_rec,
            start_byte,
            end_byte,
            verify_hash=verify_hash,
        )
        encoding = "utf-8" if file_rec.encoding == "utf-8-replace" else file_rec.encoding
        return raw_slice.decode(encoding, errors="replace")

    @staticmethod
    def resolve_file_path(snapshot: SnapshotRecord, file_rec: FileRecord) -> Path:
        """Resolve the on-disk path for a FileRecord within a SnapshotRecord."""
        root = Path(snapshot.root_path)
        if snapshot.input_kind == "single_file":
            return root
        return root / Path(file_rec.repo_rel_path)
