"""PyCG offline Python call-graph wrapper (baseline tool + Task G5 PyCGProvider)."""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from repolens import __version__
from repolens.eval.tools.common import (
    NormalizedCall,
    SubprocessStats,
    ToolAvailability,
    collect_repolens_file_list,
    find_binary,
    measure_subprocess,
)
from repolens.graph.enums import Confidence, EdgeKind, EdgeStatus, ResolutionMethod
from repolens.graph.ir import EdgeResolutionRecord, GraphIR, NodeRecord
from repolens.resolve.base import ProviderOutput, ResolutionOptions

_PYCG_SHIM = (
    "import importlib.util, sys\n"
    "class _F:\n"
    " def find_spec(self, n, p=None, t=None):\n"
    "  if n == 'pycg' or n.startswith('pycg.'):\n"
    "   s = importlib.util.find_spec('PyCG' + n[4:])\n"
    "   if s and s.origin:\n"
    "    return importlib.util.spec_from_file_location(\n"
    "     n, s.origin, submodule_search_locations=s.submodule_search_locations)\n"
    "  return None\n"
    "sys.meta_path.insert(0, _F())\n"
    "from pycg.__main__ import main\n"
    "sys.argv = ['pycg', *sys.argv[1:]]\n"
    "main()\n"
)


def _pycg_base_cmd() -> tuple[list[str], str] | None:
    """Return `(cmd_prefix, display_path)` for either `pycg` CLI or isolated `.eval_venvs/pycg`."""
    exe = find_binary("pycg")
    if exe is not None:
        return ([exe], exe)
    venv_py = (
        Path(".eval_venvs/pycg/Scripts/python.exe")
        if Path(".eval_venvs/pycg/Scripts/python.exe").is_file()
        else Path(".eval_venvs/pycg/bin/python")
    )
    if venv_py.is_file():
        return ([str(venv_py.resolve()), "-c", _PYCG_SHIM], str(venv_py.resolve()))
    return None


def detect_pycg_availability() -> ToolAvailability:
    """Detect `pycg` binary on PATH or inside isolated `.eval_venvs/pycg`."""
    found = _pycg_base_cmd()
    if found is None:
        return ToolAvailability(
            "pycg",
            False,
            "unavailable",
            None,
            "pycg not found (install into .eval_venvs/pycg with Python <=3.10)",
        )
    cmd_prefix, disp = found
    stats = measure_subprocess([*cmd_prefix, "--help"], timeout_sec=10.0)
    ok = stats.returncode == 0 or "usage:" in (stats.stdout + stats.stderr).lower()
    return ToolAvailability("pycg", ok, f"pycg==0.0.8 ({disp})", disp)


def detect_pycg() -> tuple[bool, str]:
    """Tuple helper consumed by `PyCGProvider.is_available()`."""
    avail = detect_pycg_availability()
    return (avail.available, avail.binary_path or avail.note)


def parse_pycg_json_output(raw_json: str) -> dict[str, list[str]]:
    """Parse PyCG output JSON `{caller_qname: [callee_qname, ...]}` deterministically."""
    data = json.loads(raw_json)
    if not isinstance(data, dict):
        return {}
    cleaned: dict[str, list[str]] = {}
    for src, targets in data.items():
        if isinstance(src, str) and isinstance(targets, list):
            cleaned[src] = sorted(str(t) for t in targets if isinstance(t, str))
    return cleaned


def _normalize_pycg_candidates(qname: str) -> list[str]:
    """Generate RepoLens candidate qualified-name variants for a PyCG dotted name."""
    norm = qname.replace("\\", ".").replace("/", ".")
    cands = [norm]
    for prefix in ("src.", "lib."):
        if norm.startswith(prefix):
            cands.append(norm[len(prefix) :])
    if ".__init__." in norm:
        cands.append(norm.replace(".__init__.", "."))
    if norm.endswith(".__init__"):
        cands.append(norm[: -len(".__init__")])
    return cands


def map_pycg_qname_to_node_ids(
    pycg_qname: str,
    nodes_by_qname: dict[str, list[NodeRecord]],
) -> list[str]:
    """Map one PyCG qualified name to matching RepoLens node IDs."""
    if pycg_qname.startswith("<") or ".<builtin>" in pycg_qname:
        return []
    hits: list[str] = []
    seen: set[str] = set()
    for cand in _normalize_pycg_candidates(pycg_qname):
        for n in nodes_by_qname.get(cand, []):
            if n.id not in seen:
                seen.add(n.id)
                hits.append(n.id)
    if hits:
        return hits
    # Suffix fallback on module.attr matching (e.g. `foo.bar` -> `pkg.foo.bar`)
    suffix = f".{pycg_qname}"
    for qk, lst in nodes_by_qname.items():
        if qk.endswith(suffix):
            for n in lst:
                if n.id not in seen:
                    seen.add(n.id)
                    hits.append(n.id)
    return hits


def run_pycg_callgraph(
    repo_path: Path,
    py_files: list[str] | None = None,
    *,
    package_root: Path | None = None,
    timeout_sec: float = 120.0,
) -> tuple[list[NormalizedCall], SubprocessStats | None, ToolAvailability]:
    """Run PyCG CLI via subprocess on Python files and return NormalizedCall list."""
    avail = detect_pycg_availability()
    found = _pycg_base_cmd()
    if not avail.available or found is None:
        return ([], None, avail)
    cmd_prefix, _ = found

    repo_path = repo_path.resolve()
    target_files = (
        py_files
        if py_files is not None
        else collect_repolens_file_list(repo_path, languages=("python",))
    )
    py_only = [f for f in target_files if f.endswith(".py")]
    if not py_only:
        return ([], SubprocessStats(0.0, 0, 0, "", ""), avail)

    pkg_dir = (
        package_root.resolve()
        if package_root is not None
        else (repo_path / "src" if (repo_path / "src").is_dir() else repo_path)
    )
    tmp_dir = Path(tempfile.mkdtemp(prefix="rl_pycg_"))
    out_json = tmp_dir / "pycg.json"
    try:
        cmd = [
            *cmd_prefix,
            "--package",
            pkg_dir.as_posix(),
            "--output",
            out_json.as_posix(),
            *[f.replace("\\", "/") for f in py_only],
        ]
        try:
            stats = measure_subprocess(cmd, cwd=repo_path, timeout_sec=timeout_sec)
        except OSError as exc:
            return ([], SubprocessStats(0.0, 0, -1, "", str(exc)), avail)
        if not out_json.is_file():
            return ([], stats, avail)
        raw_map = parse_pycg_json_output(out_json.read_text(encoding="utf-8", errors="replace"))
        calls: list[NormalizedCall] = []
        for src_q, targets in sorted(raw_map.items()):
            for tgt_q in targets:
                calls.append(
                    NormalizedCall(
                        tool="pycg",
                        src_file="",
                        src_qname=src_q,
                        dst_file=None,
                        dst_qname=tgt_q,
                    )
                )
        return (calls, stats, avail)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def run_pycg_provider(graph: GraphIR, options: ResolutionOptions) -> ProviderOutput:
    """Resolve RepoLens Python CALLS edges using external PyCG when installed."""
    del options
    avail = detect_pycg_availability()
    output = ProviderOutput(provider_name="pycg")
    if not avail.available:
        return output

    root_dir = Path(graph.snapshot.root_path)
    if graph.snapshot.input_kind == "single_file":
        root_dir = root_dir.parent
    py_files = sorted(
        f.repo_rel_path
        for f in graph.files
        if f.language == "python" and f.repo_rel_path.endswith(".py")
    )
    calls, _stats, _ = run_pycg_callgraph(root_dir, py_files)
    if not calls:
        return output

    nodes_by_id = {n.id: n for n in graph.nodes}
    nodes_by_qname: dict[str, list[NodeRecord]] = {}
    for n in graph.nodes:
        nodes_by_qname.setdefault(n.qualified_name, []).append(n)

    # Map src_node_id -> set of resolved dst_node_ids reported by PyCG
    pycg_targets_by_src: dict[str, list[str]] = {}
    for call in calls:
        src_ids = map_pycg_qname_to_node_ids(call.src_qname, nodes_by_qname)
        dst_ids = (
            map_pycg_qname_to_node_ids(call.dst_qname, nodes_by_qname) if call.dst_qname else []
        )
        if not src_ids or not dst_ids:
            continue
        for sid_n in src_ids:
            bucket = pycg_targets_by_src.setdefault(sid_n, [])
            for did in dst_ids:
                if did not in bucket:
                    bucket.append(did)

    sid = graph.snapshot.id
    for edge in sorted(graph.edges, key=lambda e: e.id):
        if edge.kind != EdgeKind.CALLS:
            continue
        src_node = nodes_by_id.get(edge.src)
        if src_node is None or src_node.language != "python":
            continue
        raw_tgt = (edge.target_name or "").rsplit(".", 1)[-1]
        cand_ids = [
            did
            for did in pycg_targets_by_src.get(edge.src, [])
            if nodes_by_id.get(did) is not None and nodes_by_id[did].name == raw_tgt
        ]
        if len(cand_ids) == 1:
            output.resolutions.append(
                EdgeResolutionRecord(
                    snapshot_id=sid,
                    edge_id=edge.id,
                    provider="pycg",
                    dst=cand_ids[0],
                    status=EdgeStatus.RESOLVED,
                    method=ResolutionMethod.EXTERNAL_TOOL.value,
                    reason=None,
                    candidate_count=1,
                    candidates=(cand_ids[0],),
                    rank_info={"tool": "pycg", "version": __version__},
                    confidence=Confidence.MEDIUM,
                )
            )
        elif len(cand_ids) > 1:
            output.resolutions.append(
                EdgeResolutionRecord(
                    snapshot_id=sid,
                    edge_id=edge.id,
                    provider="pycg",
                    dst=None,
                    status=EdgeStatus.AMBIGUOUS,
                    method=ResolutionMethod.EXTERNAL_TOOL.value,
                    reason=None,
                    candidate_count=len(cand_ids),
                    candidates=tuple(cand_ids[:10]),
                    rank_info={"tool": "pycg"},
                    confidence=Confidence.LOW,
                )
            )
    return output
