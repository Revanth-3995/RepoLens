"""Binary detection and UTF-8 / fallback text decoding."""

from __future__ import annotations

_BINARY_SAMPLE_SIZE = 8192
_FALLBACK_ENCODINGS: tuple[str, ...] = ("cp1252", "latin-1")


def is_binary_bytes(raw_bytes: bytes) -> bool:
    """Heuristic binary check: NUL byte or high ratio of non-text control bytes."""
    if not raw_bytes:
        return False
    sample = raw_bytes[:_BINARY_SAMPLE_SIZE]
    if b"\x00" in sample:
        return True
    # Allow standard whitespace control chars (\t=9, \n=10, \r=13, \f=12, \b=8)
    control_count = sum(1 for b in sample if b < 32 and b not in (8, 9, 10, 12, 13))
    return (control_count / len(sample)) > 0.30


def decode_bytes(raw_bytes: bytes) -> tuple[str, str, str | None]:
    """Decode raw bytes to str, returning (text, encoding_used, fallback_reason_code)."""
    try:
        return (raw_bytes.decode("utf-8"), "utf-8", None)
    except UnicodeDecodeError:
        pass

    for enc in _FALLBACK_ENCODINGS:
        try:
            return (raw_bytes.decode(enc), enc, "NON_UTF8_FALLBACK")
        except UnicodeDecodeError:
            continue

    return (raw_bytes.decode("utf-8", errors="replace"), "utf-8-replace", "NON_UTF8_FALLBACK")
