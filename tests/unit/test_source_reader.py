"""Unit tests for SourceReader byte-range slicing and content_hash verification."""

from pathlib import Path

import pytest

from repolens.config import IndexConfig
from repolens.ingest import (
    SourceIntegrityError,
    SourceReader,
    build_snapshot_record,
    discover_codebase,
)


def test_source_reader_byte_slice_and_integrity_check(tmp_path: Path) -> None:
    src_file = tmp_path / "unicode_fn.py"
    # Multi-byte UTF-8 comment before function to verify byte offsets != char offsets.
    content = "# café 🚀\ndef greet():\n    return 'hi'\n"
    raw = content.encode("utf-8")
    src_file.write_bytes(raw)

    discovery = discover_codebase(IndexConfig(target_path=tmp_path))
    snap = build_snapshot_record(discovery, "0" * 64)
    file_rec = discovery.files[0]

    start_byte = raw.index(b"def greet")
    end_byte = len(raw)

    reader = SourceReader()
    sliced = reader.read_text(snap, file_rec, start_byte, end_byte)
    assert sliced == "def greet():\n    return 'hi'\n"

    # Mutate file on disk and confirm integrity verification catches it.
    src_file.write_text("# modified\n", encoding="utf-8")
    with pytest.raises(SourceIntegrityError):
        reader.read_text(snap, file_rec, start_byte, end_byte, verify_hash=True)
