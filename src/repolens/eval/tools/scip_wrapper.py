"""Optional compiler/typechecker indexer (SCIP) availability probe (Task G7)."""

from __future__ import annotations

from repolens.eval.tools.common import ToolAvailability, find_binary


def detect_scip_indexers() -> list[ToolAvailability]:
    """Check whether any optional SCIP compiler-grade indexers are present locally."""
    specs = [
        ("scip-python", "scip-python"),
        ("scip-typescript", "scip-typescript"),
        ("scip-java", "scip-java"),
        ("scip-go", "scip-go"),
        ("scip-clang", "scip-clang"),
    ]
    results: list[ToolAvailability] = []
    for label, binary in specs:
        exe = find_binary(binary)
        if exe:
            results.append(ToolAvailability(label, True, "installed", exe))
        else:
            results.append(
                ToolAvailability(
                    label, False, "unavailable", None, "optional; skipped without penalty"
                )
            )
    return results
