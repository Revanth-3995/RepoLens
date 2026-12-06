"""Feature family definitions and reserved supervised system configs (O9)."""

from __future__ import annotations

from repolens.features.schema import (
    EXPLORATORY_FILE_PPR_FEATURE,
    FEATURE_NAMES,
    FROZEN_FEATURES,
)

DENSE_POOL_FEATURES: tuple[str, ...] = ("dense_pool_cosine", "dense_pool_zscore")

BASE_FAMILIES: dict[str, tuple[str, ...]] = {
    "L": tuple(f.name for f in FROZEN_FEATURES if f.group == "lexical"),
    "C": tuple(f.name for f in FROZEN_FEATURES if f.group == "code_field"),
    "G": tuple(f.name for f in FROZEN_FEATURES if f.group == "typed_graph"),
    "R": tuple(f.name for f in FROZEN_FEATURES if f.group == "repo_context"),
    "D": DENSE_POOL_FEATURES,
    # Exploratory X8 only (O16): Aider file-level PPR isolated outside frozen 41 features
    "F": (EXPLORATORY_FILE_PPR_FEATURE,),
}

# Verify frozen partition sizes match Task B specification (8, 12, 14, 7) + 2 pool dense.
assert len(BASE_FAMILIES["L"]) == 8
assert len(BASE_FAMILIES["C"]) == 12
assert len(BASE_FAMILIES["G"]) == 14
assert len(BASE_FAMILIES["R"]) == 7
assert len(BASE_FAMILIES["D"]) == 2

# Reserved system-to-family mappings (O9).
RESERVED_SYSTEMS: dict[str, tuple[str, ...]] = {
    "B6": ("L", "C", "R"),
    "B7": ("L", "C", "R", "G"),
    "B6a": ("L", "C"),
    "B7a": ("L", "C", "G"),
    "B6d": ("L", "C", "R", "D"),
    "B8": ("L", "C", "R", "G", "D"),
    # 8-subset ablation grid (X2)
    "L": ("L",),
    "L+C": ("L", "C"),
    "L+R": ("L", "R"),
    "L+G": ("L", "G"),
    "L+C+R": ("L", "C", "R"),
    "L+C+G": ("L", "C", "G"),
    "L+R+G": ("L", "R", "G"),
    "L+C+R+G": ("L", "C", "R", "G"),
    # Exploratory X8 (O16)
    "B6f": ("L", "C", "R", "F"),
    "B7f": ("L", "C", "R", "G", "F"),
}

EXPLORATORY_SYSTEMS: tuple[str, ...] = ("B6f", "B7f")

X2_ABLATION_GRID: tuple[str, ...] = (
    "L",
    "L+C",
    "L+R",
    "L+G",
    "L+C+R",
    "L+C+G",
    "L+R+G",
    "L+C+R+G",
)


def resolve_system_families(system: str) -> tuple[str, ...]:
    """Return canonical tuple of feature-family codes for a reserved system or `+` spec."""
    key = system.strip()
    if key in RESERVED_SYSTEMS:
        return RESERVED_SYSTEMS[key]
    parts = [p.strip().upper() for p in key.split("+") if p.strip()]
    if not parts or any(p not in BASE_FAMILIES for p in parts):
        raise ValueError(
            f"Unknown ranker feature system '{system}'. "
            f"Valid: {sorted(RESERVED_SYSTEMS)} or '+' mix of {sorted(BASE_FAMILIES)}."
        )
    # Canonical family ordering L, C, R, G, D, F
    order = ("L", "C", "R", "G", "D", "F")
    return tuple(f for f in order if f in parts)


def features_for_system(system: str, *, normalized: bool = False) -> tuple[str, ...]:
    """Return ordered feature names for `system` (raw or `norm_` prefixed)."""
    families = resolve_system_families(system)
    names: list[str] = []
    extra = DENSE_POOL_FEATURES + (EXPLORATORY_FILE_PPR_FEATURE,)
    for fam in families:
        for col in BASE_FAMILIES[fam]:
            if normalized and (col in FEATURE_NAMES or col in extra):
                names.append(f"norm_{col}")
            else:
                names.append(col)
    return tuple(names)


def family_of_feature(feature_name: str) -> str:
    """Return family code ('L', 'C', 'G', 'R', or 'D') for a feature column name."""
    raw = feature_name[5:] if feature_name.startswith("norm_") else feature_name
    for fam, cols in BASE_FAMILIES.items():
        if raw in cols:
            return fam
    raise KeyError(f"Unknown feature name: {feature_name}")
