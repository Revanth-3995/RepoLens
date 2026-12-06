"""Deterministic code-aware tokenizer, Porter-style stemmer, and stop-lists (Task A2)."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_STOPLISTS_PATH = Path(__file__).resolve().with_name("stoplists.json")

_WORD_CHUNK_RE = re.compile(r"[A-Za-z0-9_]+")
# Split snake/kebab done prior; handle acronyms + camelCase + digits inside identifiers
_SUBTOKEN_RE = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[0-9]+")
_EXACT_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

_TOKENIZER_VERSION = "1.0.0"


@dataclass(frozen=True, slots=True)
class StopLists:
    english: frozenset[str]
    query_stop: frozenset[str]
    by_language: dict[str, frozenset[str]]
    all_lang_union: frozenset[str]
    raw_sha256: str


@lru_cache(maxsize=1)
def load_stoplists() -> StopLists:
    raw = _STOPLISTS_PATH.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    english = frozenset(str(x).lower() for x in data.get("english", []))
    query_stop = frozenset(str(x).lower() for x in data.get("query_stop", []))
    by_lang: dict[str, frozenset[str]] = {}
    union_set: set[str] = set()
    for lang, words in data.get("languages", {}).items():
        fs = frozenset(str(w).lower() for w in words)
        by_lang[str(lang).lower()] = fs
        union_set |= fs
    return StopLists(
        english=english,
        query_stop=query_stop,
        by_language=by_lang,
        all_lang_union=frozenset(union_set),
        raw_sha256=hashlib.sha256(raw).hexdigest(),
    )


@lru_cache(maxsize=1)
def get_tokenizer_hash() -> str:
    """Stable hash identifying tokenizer rules + stoplists for BM25 cache invalidation."""
    sl = load_stoplists()
    payload = f"{_TOKENIZER_VERSION}:{sl.raw_sha256}".encode()
    return hashlib.sha256(payload).hexdigest()[:16]


@lru_cache(maxsize=32768)
def porter_stem(word: str) -> str:
    """Deterministic pure-Python Porter stemmer (steps 1a–5b) for English/code stems."""
    w = word.lower()
    if len(w) <= 2 or not w.isalpha():
        return w

    def _is_c(i: int) -> bool:
        c = w[i]
        if c in "aeiou":
            return False
        if c == "y":
            return i == 0 or not _is_c(i - 1)
        return True

    def _m(end: int) -> int:
        # Measure number of VC sequences in w[:end]
        n = 0
        i = 0
        while i < end and _is_c(i):
            i += 1
        while i < end:
            while i < end and not _is_c(i):
                i += 1
            if i >= end:
                break
            n += 1
            while i < end and _is_c(i):
                i += 1
        return n

    def _has_vowel(end: int) -> bool:
        return any(not _is_c(i) for i in range(end))

    def _double_c(end: int) -> bool:
        return end >= 2 and w[end - 1] == w[end - 2] and _is_c(end - 1)

    def _cvc(end: int) -> bool:
        if end < 3:
            return False
        return _is_c(end - 3) and not _is_c(end - 2) and _is_c(end - 1) and w[end - 1] not in "wxy"

    # Step 1a
    if w.endswith("sses") or w.endswith("ies"):
        w = w[:-2]
    elif not w.endswith("ss") and w.endswith("s"):
        w = w[:-1]

    # Step 1b
    step1b_second = False
    if w.endswith("eed"):
        if len(w) > 3 and _m(len(w) - 3) > 0:
            w = w[:-1]
    elif w.endswith("ed"):
        stem_end = len(w) - 2
        if _has_vowel(stem_end):
            w = w[:stem_end]
            step1b_second = True
    elif w.endswith("ing"):
        stem_end = len(w) - 3
        if _has_vowel(stem_end):
            w = w[:stem_end]
            step1b_second = True

    if step1b_second:
        if w.endswith(("at", "bl", "iz")):
            w += "e"
        elif _double_c(len(w)) and w[-1] not in "lsz":
            w = w[:-1]
        elif _m(len(w)) == 1 and _cvc(len(w)):
            w += "e"

    # Step 1c
    if w.endswith("y") and len(w) > 2 and _has_vowel(len(w) - 1):
        w = w[:-1] + "i"

    # Step 2
    step2_map = (
        ("ational", "ate"),
        ("tional", "tion"),
        ("enci", "ence"),
        ("anci", "ance"),
        ("izer", "ize"),
        ("abli", "able"),
        ("alli", "al"),
        ("entli", "ent"),
        ("eli", "e"),
        ("ousli", "ous"),
        ("ization", "ize"),
        ("ation", "ate"),
        ("ator", "ate"),
        ("alism", "al"),
        ("iveness", "ive"),
        ("fulness", "ful"),
        ("ousness", "ous"),
        ("aliti", "al"),
        ("iviti", "ive"),
        ("biliti", "ble"),
    )
    for suf, rep in step2_map:
        if w.endswith(suf):
            base = len(w) - len(suf)
            if _m(base) > 0:
                w = w[:base] + rep
            break

    # Step 3
    step3_map = (
        ("icate", "ic"),
        ("ative", ""),
        ("alize", "al"),
        ("iciti", "ic"),
        ("ical", "ic"),
        ("ful", ""),
        ("ness", ""),
    )
    for suf, rep in step3_map:
        if w.endswith(suf):
            base = len(w) - len(suf)
            if _m(base) > 0:
                w = w[:base] + rep
            break

    # Step 4
    step4_list = (
        "al",
        "ance",
        "ence",
        "er",
        "ic",
        "able",
        "ible",
        "ant",
        "ement",
        "ment",
        "ent",
        "ion",
        "ou",
        "ism",
        "ate",
        "iti",
        "ous",
        "ive",
        "ize",
    )
    for suf in step4_list:
        if w.endswith(suf):
            base = len(w) - len(suf)
            if suf == "ion":
                if base > 0 and w[base - 1] in "st" and _m(base) > 1:
                    w = w[:base]
            elif _m(base) > 1:
                w = w[:base]
            break

    # Step 5a
    if w.endswith("e"):
        base = len(w) - 1
        m_val = _m(base)
        if m_val > 1 or (m_val == 1 and not _cvc(base)):
            w = w[:-1]

    # Step 5b
    if _m(len(w)) > 1 and _double_c(len(w)) and w.endswith("l"):
        w = w[:-1]

    return w


def split_code_identifier(token: str) -> list[str]:
    """Split camelCase, PascalCase, snake_case, kebab-case, acronyms, and digits."""
    out: list[str] = []
    for part in token.replace("-", "_").split("_"):
        if not part:
            continue
        subs = _SUBTOKEN_RE.findall(part)
        if subs:
            out.extend(s.lower() for s in subs if s)
        else:
            out.append(part.lower())
    return out


def tokenize_code_text(
    text: str,
    *,
    language: str | None = None,
    is_query: bool = False,
    stem: bool = True,
    include_exact: bool = True,
) -> list[str]:
    """Tokenize source/query text cleanly into code-aware subtokens + exact channel."""
    if not text:
        return []
    sl = load_stoplists()
    lang_stops = (
        sl.by_language.get(language.lower(), sl.all_lang_union) if language else sl.all_lang_union
    )

    tokens: list[str] = []
    exact_seen: list[str] = []
    for chunk in _WORD_CHUNK_RE.findall(text):
        low_chunk = chunk.lower()
        if (
            include_exact
            and len(low_chunk) >= 2
            and ("_" in chunk or any(c.isupper() for c in chunk[1:]))
            and low_chunk not in sl.english
            and low_chunk not in lang_stops
        ):
            exact_seen.append(f"__exact_{low_chunk}")
        for sub in split_code_identifier(chunk):
            if len(sub) <= 1 and not sub.isdigit():
                continue
            if sub in sl.english or sub in lang_stops:
                continue
            if is_query and sub in sl.query_stop:
                continue
            tokens.append(porter_stem(sub) if stem else sub)

    if include_exact and exact_seen:
        tokens.extend(exact_seen)
    return tokens


def extract_exact_identifiers(text: str) -> list[str]:
    """Extract raw identifier strings preserved as lowercased unsplit forms."""
    if not text:
        return []
    return [m.lower() for m in _EXACT_IDENT_RE.findall(text)]
