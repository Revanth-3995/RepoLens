"""A4: Tech profile, layer inference, request-flow tracer, SVG/Mermaid diagrams, and Guided Path."""

from __future__ import annotations

import html
import re
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.comprehend.cards import _tarjan_scc, build_project_card
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import GraphIR, NodeRecord
from repolens.knowledge_roles import file_scope
from repolens.learn.content import load_yaml_pack
from repolens.learn.explain_file import classify_file_roles
from repolens.learn.explain_function import detect_side_effects
from repolens.learn.mermaid import (
    sanitize_mermaid_diagram,
    sanitize_mermaid_id,
    sanitize_mermaid_label,
)

_LAYER_ORDER = {
    "presentation_api": 0,
    "business_logic": 1,
    "data_access": 2,
    "utilities": 3,
    "infrastructure_config": 4,
    "tests": 5,
    "other": 6,
}

_ROLE_TO_LAYER = {
    "route_controller": "presentation_api",
    "cli": "presentation_api",
    "ui_component": "presentation_api",
    "entry_point": "presentation_api",
    "middleware": "business_logic",
    "service_business_logic": "business_logic",
    "data_model": "data_access",
    "repository_dao": "data_access",
    "migration": "data_access",
    "utility_helper": "utilities",
    "configuration": "infrastructure_config",
    "build_deploy": "infrastructure_config",
    "test": "tests",
}

_PY_ROUTE_RE = re.compile(
    r"@\w+\.(get|post|put|delete|patch|route)\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE
)
_DJANGO_PATH_RE = re.compile(
    r"\b(?:re_)?path\(\s*['\"]([^'\"]*)['\"]\s*,\s*([A-Za-z_][A-Za-z0-9_.]*)"
)
_JS_ROUTE_RE = re.compile(
    r"\b\w+\.(get|post|put|delete|patch|use)\(\s*['\"]([^'\"]+)['\"]\s*,\s*([A-Za-z_][A-Za-z0-9_.$]*)"
)
_JAVA_MAP_RE = re.compile(
    r"@(?:GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping|RequestMapping)\(\s*(?:value\s*=\s*)?['\"]([^'\"]+)['\"]"
)
_GO_ROUTE_RE = re.compile(
    r"\.(?:HandleFunc|Handle|GET|POST|PUT|DELETE|Get|Post)\(\s*['\"]([^'\"]+)['\"]\s*,\s*([A-Za-z_][A-Za-z0-9_.]*)"
)
_CLI_DECORATOR_RE = re.compile(r"@\w+\.command\(([^)]*)\)")


def _read_file_text(graph: GraphIR, rel_path: str, root_dir: Path | None) -> str:
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is None:
        return ""
    fp = base if graph.snapshot.input_kind == "single_file" else base / rel_path
    if not fp.is_file():
        return ""
    return fp.read_text(encoding="utf-8", errors="replace")


def detect_technology_profile(
    graph: GraphIR, *, root_dir: Path | None = None
) -> dict[str, Any]:
    """Detect languages, manifests, and frameworks/libraries from imports & manifests."""
    pkgs_pack = load_yaml_pack("packages.yaml").get("packages", {}) or {}
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)

    manifests_found: list[str] = []
    manifest_deps: dict[str, str] = {}
    if base is not None and base.is_dir():
        for mf in (
            "pyproject.toml",
            "requirements.txt",
            "package.json",
            "go.mod",
            "pom.xml",
            "build.gradle",
            "CMakeLists.txt",
            "Cargo.toml",
        ):
            fp = base / mf
            if fp.is_file():
                manifests_found.append(mf)
                txt = fp.read_text(encoding="utf-8", errors="replace").lower()
                for pkg_key in pkgs_pack:
                    if re.search(rf"(?<![a-z0-9_-]){re.escape(pkg_key)}(?![a-z0-9_-])", txt):
                        manifest_deps[pkg_key] = mf

    detected: dict[str, dict[str, Any]] = {}
    for pkg_key, mf in sorted(manifest_deps.items()):
        info = pkgs_pack[pkg_key]
        detected[pkg_key] = {
            "name": pkg_key,
            "category": info["category"],
            "purpose": info["purpose"],
            "evidence": f"manifest:{mf}",
        }

    # Scan external import edges in graph
    for e in graph.edges:
        if e.kind == EdgeKind.IMPORTS and e.status != EdgeStatus.RESOLVED and e.target_name:
            root_pkg = e.target_name.split(".", 1)[0].split("/", 1)[0].lstrip("@").lower()
            if root_pkg in pkgs_pack:
                info = pkgs_pack[root_pkg]
                if root_pkg not in detected:
                    detected[root_pkg] = {
                        "name": root_pkg,
                        "category": info["category"],
                        "purpose": info["purpose"],
                        "evidence": f"import:{e.target_name}",
                    }

    lang_counts = Counter(f.language for f in graph.files if f.language not in ("unknown",))
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for item in sorted(detected.values(), key=lambda x: (x["category"], x["name"])):
        by_cat.setdefault(str(item["category"]), []).append(item)

    return {
        "languages": dict(sorted(lang_counts.items())),
        "manifests_found": manifests_found,
        "detected_libraries": sorted(detected.values(), key=lambda x: (x["category"], x["name"])),
        "by_category": by_cat,
        "label": "EXTRACTED_FACT",
        "note": "Detected strictly from repository manifests and static imports.",
    }


def _is_noise_file(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").lstrip("./")
    return any(
        norm.startswith(pref) or f"/{pref}" in norm
        for pref in ("corpus/", "tests/fixtures/", ".repolens_demo/", ".repolens/")
    )


def infer_layers(graph: GraphIR, *, exclude_noise: bool = False) -> dict[str, Any]:
    """Assign files to architectural layers and observe cross-layer dependencies."""
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    file_layer: dict[str, str] = {}
    layer_files: dict[str, list[str]] = {}

    candidates = [
        f
        for f in sorted(graph.files, key=lambda x: x.repo_rel_path)
        if not (exclude_noise and _is_noise_file(f.repo_rel_path))
    ]
    if not candidates:
        candidates = sorted(graph.files, key=lambda x: x.repo_rel_path)
    kept_file_ids = {f.id for f in candidates}

    # Pre-index per-file symbols and imports once in O(V+E) instead of rebuilding full file cards N times
    syms_by_file: dict[str, list[dict[str, str]]] = {}
    for n in graph.nodes:
        if n.file_id and n.kind in (NodeKind.FUNCTION, NodeKind.CLASS):
            syms_by_file.setdefault(n.file_id, []).append({"qualified_name": n.qualified_name})

    ext_imports_by_file: dict[str, list[dict[str, str]]] = {}
    int_imports_by_file: dict[str, list[dict[str, str]]] = {}
    for e in graph.edges:
        if e.kind != EdgeKind.IMPORTS:
            continue
        sn = nodes_by_id.get(e.src)
        if not sn or not sn.file_id:
            continue
        if e.status == EdgeStatus.RESOLVED and e.dst and e.dst in nodes_by_id:
            dn = nodes_by_id[e.dst]
            int_imports_by_file.setdefault(sn.file_id, []).append({"dst_label": dn.qualified_name})
        else:
            raw_t = e.target_name or ""
            if raw_t:
                ext_imports_by_file.setdefault(sn.file_id, []).append({"dst_label": raw_t})

    for f in candidates:
        fast_card = {
            "symbols": syms_by_file.get(f.id, []),
            "external_or_unresolved_imports": ext_imports_by_file.get(f.id, []),
            "internal_imports": int_imports_by_file.get(f.id, []),
        }
        roles = classify_file_roles(graph, f, fcard=fast_card)
        assigned = "other"
        for r in roles:
            lyr = _ROLE_TO_LAYER.get(str(r["role"]))
            if lyr:
                assigned = lyr
                break
        file_layer[f.id] = assigned
        layer_files.setdefault(assigned, []).append(f.repo_rel_path)

    edge_counts: Counter[tuple[str, str]] = Counter()
    observations: list[dict[str, Any]] = []
    seen_obs: set[tuple[str, str, str, str]] = set()

    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind not in (EdgeKind.IMPORTS, EdgeKind.CALLS) or e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        sn = nodes_by_id.get(e.src)
        destination = nodes_by_id.get(e.dst)
        if not sn or not destination or not sn.file_id or not destination.file_id or sn.file_id == destination.file_id:
            continue
        if sn.file_id not in kept_file_ids or destination.file_id not in kept_file_ids:
            continue
        sf = files_by_id.get(sn.file_id)
        df = files_by_id.get(destination.file_id)
        if not sf or not df:
            continue
        ls = file_layer.get(sf.id, "other")
        ld = file_layer.get(df.id, "other")
        edge_counts[(ls, ld)] += 1
        osrc = _LAYER_ORDER.get(ls, 6)
        odst = _LAYER_ORDER.get(ld, 6)
        if ls != "tests" and ld != "tests" and osrc > odst and odst <= 2 and osrc <= 2:
            key = (sf.repo_rel_path, df.repo_rel_path, ls, ld)
            if key not in seen_obs:
                seen_obs.add(key)
                observations.append(
                    {
                        "kind": "upward_dependency",
                        "src_file": sf.repo_rel_path,
                        "src_layer": ls,
                        "dst_file": df.repo_rel_path,
                        "dst_layer": ld,
                        "observation": f"Lower layer `{ls}` ({sf.repo_rel_path}) imports/calls `{ld}` ({df.repo_rel_path}).",
                        "label": "STATIC_INFERENCE",
                    }
                )

    return {
        "layers": {k: sorted(v) for k, v in sorted(layer_files.items(), key=lambda kv: _LAYER_ORDER.get(kv[0], 99))},
        "file_layers": {files_by_id[fid].repo_rel_path: lyr for fid, lyr in sorted(file_layer.items())},
        "layer_edges": [
            {"src_layer": s, "dst_layer": d, "count": c}
            for (s, d), c in sorted(edge_counts.items())
        ],
        "observations": observations[:30],
    }


_FLOWS_CACHE: dict[tuple[str, str, bool, int, int], dict[str, Any]] = {}


def trace_request_flows(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
    max_depth: int = 5,
    max_steps: int = 24,
    exclude_noise: bool = False,
) -> dict[str, Any]:
    """Detect route/CLI/main entry points and trace resolved call chains deterministically."""
    ckey = (graph.snapshot.graph_hash, str(root_dir or ""), bool(exclude_noise), max_depth, max_steps)
    cached = _FLOWS_CACHE.get(ckey)
    if cached is not None:
        return cached
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    funcs_by_file: dict[str, list[NodeRecord]] = {}
    for n in sorted(graph.nodes, key=lambda x: (x.start_line or 0, x.id)):
        if n.kind == NodeKind.FUNCTION and n.file_id:
            funcs_by_file.setdefault(n.file_id, []).append(n)

    # Resolved CALLS adjacency
    call_adj: dict[str, list[tuple[NodeRecord, int | None]]] = {}
    for e in sorted(graph.edges, key=lambda x: x.id):
        if e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst in nodes_by_id:
            call_adj.setdefault(e.src, []).append(
                (nodes_by_id[e.dst], e.call_site.start_line if e.call_site else None)
            )

    lines_cache: dict[str, list[str]] = {}
    sfx_cache: dict[str, list[str]] = {}

    def _get_lines(rel_path: str) -> list[str]:
        if rel_path not in lines_cache:
            txt = _read_file_text(graph, rel_path, root_dir)
            lines_cache[rel_path] = txt.splitlines() if txt else []
        return lines_cache[rel_path]

    def _get_sfx(cur: NodeRecord, c_rel: str) -> list[str]:
        if cur.id not in sfx_cache:
            lines = _get_lines(c_rel)
            s_ln = max(1, cur.start_line or 1)
            e_ln = min(len(lines), cur.end_line or s_ln)
            body_pairs = [(ln, lines[ln - 1]) for ln in range(s_ln, e_ln + 1)] if lines else []
            sfx = detect_side_effects(cur.language, body_pairs)
            sfx_cache[cur.id] = sorted({s["category"] for s in sfx})
        return sfx_cache[cur.id]

    def _trace_from(start_node: NodeRecord) -> list[dict[str, Any]]:
        steps: list[dict[str, Any]] = []
        visited: set[str] = {start_node.id}
        queue: list[tuple[NodeRecord, int, str]] = [(start_node, 0, "entry")]
        while queue and len(steps) < max_steps:
            cur, depth, via = queue.pop(0)
            cf = files_by_id.get(cur.file_id or "")
            c_rel = cf.repo_rel_path if cf else ""
            steps.append(
                {
                    "depth": depth,
                    "node_id": cur.id,
                    "qualified_name": cur.qualified_name,
                    "file": c_rel,
                    "start_line": cur.start_line,
                    "via": via,
                    "side_effects": _get_sfx(cur, c_rel),
                }
            )
            if depth >= max_depth:
                continue
            for nxt, cs_ln in call_adj.get(cur.id, []):
                if nxt.id not in visited:
                    visited.add(nxt.id)
                    queue.append((nxt, depth + 1, f"calls@{cs_ln or cur.start_line}"))
        return steps

    flows: list[dict[str, Any]] = []
    seen_flow_keys: set[tuple[str, str]] = set()

    for f in sorted(graph.files, key=lambda x: x.repo_rel_path):
        if exclude_noise and _is_noise_file(f.repo_rel_path):
            continue
        lines = _get_lines(f.repo_rel_path)
        if not lines:
            continue
        file_funcs = funcs_by_file.get(f.id, [])

        def _func_at_or_after(line_no: int, funcs: list[NodeRecord] = file_funcs) -> NodeRecord | None:
            for fn in funcs:
                if fn.start_line is not None and line_no <= fn.start_line <= line_no + 4:
                    return fn
            return None

        for idx, line in enumerate(lines, start=1):
            m_py = _PY_ROUTE_RE.search(line)
            if m_py:
                fn = _func_at_or_after(idx)
                if fn and ("http", m_py.group(2)) not in seen_flow_keys:
                    seen_flow_keys.add(("http", m_py.group(2)))
                    flows.append(
                        {
                            "id": f"flow_{len(flows) + 1}",
                            "framework": "python_web",
                            "kind": "http_route",
                            "route": f"{m_py.group(1).upper()} {m_py.group(2)}",
                            "handler": fn.qualified_name,
                            "file": f.repo_rel_path,
                            "line": idx,
                            "steps": _trace_from(fn),
                        }
                    )
            m_dj = _DJANGO_PATH_RE.search(line)
            if m_dj and f.language == "python":
                h_name = m_dj.group(2).rsplit(".", 1)[-1]
                fn = next((n for n in graph.nodes if n.kind == NodeKind.FUNCTION and n.name == h_name), None)
                if fn and ("django", m_dj.group(1)) not in seen_flow_keys:
                    seen_flow_keys.add(("django", m_dj.group(1)))
                    flows.append(
                        {
                            "id": f"flow_{len(flows) + 1}",
                            "framework": "django",
                            "kind": "http_route",
                            "route": f"ROUTE /{m_dj.group(1)}",
                            "handler": fn.qualified_name,
                            "file": f.repo_rel_path,
                            "line": idx,
                            "steps": _trace_from(fn),
                        }
                    )
            m_js = _JS_ROUTE_RE.search(line)
            if m_js and f.language in ("javascript", "typescript"):
                h_name = m_js.group(3).rsplit(".", 1)[-1]
                fn = next((n for n in file_funcs if n.name == h_name), None) or next(
                    (n for n in graph.nodes if n.kind == NodeKind.FUNCTION and n.name == h_name), None
                )
                if fn and ("js_web", m_js.group(2)) not in seen_flow_keys:
                    seen_flow_keys.add(("js_web", m_js.group(2)))
                    flows.append(
                        {
                            "id": f"flow_{len(flows) + 1}",
                            "framework": "express_koa_fastify",
                            "kind": "http_route",
                            "route": f"{m_js.group(1).upper()} {m_js.group(2)}",
                            "handler": fn.qualified_name,
                            "file": f.repo_rel_path,
                            "line": idx,
                            "steps": _trace_from(fn),
                        }
                    )
            m_jv = _JAVA_MAP_RE.search(line)
            if m_jv and f.language == "java":
                fn = _func_at_or_after(idx)
                if fn and ("spring", m_jv.group(1)) not in seen_flow_keys:
                    seen_flow_keys.add(("spring", m_jv.group(1)))
                    flows.append(
                        {
                            "id": f"flow_{len(flows) + 1}",
                            "framework": "spring",
                            "kind": "http_route",
                            "route": f"ENDPOINT {m_jv.group(1)}",
                            "handler": fn.qualified_name,
                            "file": f.repo_rel_path,
                            "line": idx,
                            "steps": _trace_from(fn),
                        }
                    )
            m_go = _GO_ROUTE_RE.search(line)
            if m_go and f.language == "go":
                h_name = m_go.group(2).rsplit(".", 1)[-1]
                fn = next((n for n in graph.nodes if n.kind == NodeKind.FUNCTION and n.name == h_name), None)
                if fn and ("go_web", m_go.group(1)) not in seen_flow_keys:
                    seen_flow_keys.add(("go_web", m_go.group(1)))
                    flows.append(
                        {
                            "id": f"flow_{len(flows) + 1}",
                            "framework": "go_http",
                            "kind": "http_route",
                            "route": f"ROUTE {m_go.group(1)}",
                            "handler": fn.qualified_name,
                            "file": f.repo_rel_path,
                            "line": idx,
                            "steps": _trace_from(fn),
                        }
                    )
            m_cli = _CLI_DECORATOR_RE.search(line)
            if m_cli and f.language == "python":
                fn = _func_at_or_after(idx)
                if fn and ("cli", fn.qualified_name) not in seen_flow_keys:
                    seen_flow_keys.add(("cli", fn.qualified_name))
                    flows.append(
                        {
                            "id": f"flow_{len(flows) + 1}",
                            "framework": "typer_click",
                            "kind": "cli_command",
                            "route": f"CLI {fn.name}",
                            "handler": fn.qualified_name,
                            "file": f.repo_rel_path,
                            "line": idx,
                            "steps": _trace_from(fn),
                        }
                    )

    # Generic main() fallback if no framework route/command matched
    if not flows:
        for fn in sorted(
            (n for n in graph.nodes if n.kind == NodeKind.FUNCTION and not n.is_test and n.name in ("main", "__main__", "cli", "app", "serve", "run")),
            key=lambda x: x.qualified_name,
        )[:5]:
            frec = files_by_id.get(fn.file_id or "")
            flows.append(
                {
                    "id": f"flow_{len(flows) + 1}",
                    "framework": "generic_entrypoint",
                    "kind": "entrypoint",
                    "route": f"ENTRY {fn.name}()",
                    "handler": fn.qualified_name,
                    "file": frec.repo_rel_path if frec else "",
                    "line": fn.start_line,
                    "steps": _trace_from(fn),
                }
            )

    out_flows = {
        "flows": flows,
        "supported_frameworks": [
            "Flask / FastAPI",
            "Django urls",
            "Express / Koa / Fastify",
            "Spring @RequestMapping / @GetMapping",
            "Go net/http / gin / chi / echo",
            "Typer / Click CLI",
            "Generic main() fallback",
        ],
        "caveat": "Flows trace statically resolved CALLS edges only; dynamic middleware or unresolved dispatch is omitted.",
    }
    if len(_FLOWS_CACHE) > 24:
        _FLOWS_CACHE.clear()
    _FLOWS_CACHE[ckey] = out_flows
    return out_flows


def _detect_er_entities(graph: GraphIR, *, root_dir: Path | None = None) -> list[dict[str, Any]]:
    """Detect ORM model entities (SQLAlchemy, Django, Prisma, JPA, GORM, Mongoose)."""
    entities: list[dict[str, Any]] = []
    files_by_id = {f.id: f for f in graph.files}

    # Check Prisma schema files if present
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is not None and base.is_dir():
        for pf in sorted(base.rglob("schema.prisma"))[:3]:
            txt = pf.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"model\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{([^}]*)\}", txt, flags=re.DOTALL):
                fields = [ln.strip().split()[0] for ln in m.group(2).splitlines() if ln.strip() and not ln.strip().startswith(("//", "@@"))]
                entities.append({"name": m.group(1), "orm": "Prisma", "file": pf.name, "fields": fields[:12]})

    # Scan classes in indexed files
    for n in sorted((nd for nd in graph.nodes if nd.kind == NodeKind.CLASS), key=lambda x: x.qualified_name):
        frec = files_by_id.get(n.file_id or "")
        if frec is None:
            continue
        txt = _read_file_text(graph, frec.repo_rel_path, root_dir)
        if not txt:
            continue
        start_line = n.start_line or 1
        seg = "\n".join(txt.splitlines()[max(0, start_line - 2) : (n.end_line or start_line)])
        orm_hit = ""
        if "Column(" in seg or "mapped_column(" in seg or "__tablename__" in seg:
            orm_hit = "SQLAlchemy"
        elif "models.Model" in seg or "models.CharField" in seg:
            orm_hit = "Django"
        elif "@Entity" in seg or "@Table" in seg:
            orm_hit = "JPA"
        elif "gorm:" in seg:
            orm_hit = "GORM"
        elif "new Schema(" in seg or "mongoose.Schema" in seg:
            orm_hit = "Mongoose"
        if orm_hit:
            model_fields: list[str] = []
            for ln in seg.splitlines():
                fm = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*[:=]", ln)
                if fm and not fm.group(1).startswith("_"):
                    model_fields.append(fm.group(1))
            entities.append(
                {"name": n.name or n.qualified_name, "orm": orm_hit, "file": frec.repo_rel_path, "fields": model_fields[:12]}
            )
    return entities[:25]


_LAYER_LABELS: dict[str, str] = {
    "presentation_api": "Presentation & API",
    "business_logic": "Business Logic",
    "data_access": "Data Access & Storage",
    "infrastructure_config": "Infrastructure & Config",
    "utilities": "Utilities & Helpers",
    "tests": "Test Suite",
    "other": "Docs & Scripts",
}


def _render_box_svg(title: str, nodes: list[dict[str, str]], edges: list[tuple[str, str, str]]) -> str:
    """Deterministic zero-CSP-violation SVG diagram renderer with non-overlapping gutter channels."""
    w = 940
    # Use a clean staggered single-spine or two-lane layout with dedicated right/center routing gutters
    use_two_col = len(nodes) > 7
    col_w = 340 if use_two_col else 430
    box_h = 52
    row_h = 84 if not use_two_col else 104
    cols = 2 if use_two_col else 1
    rows = max(1, (len(nodes) + cols - 1) // cols)
    cross_edges = [e for e in edges if e[0] != e[1] and e[0] != e[1]][:32]
    h = max(280, 96 + rows * row_h + 24)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" class="repolens-diag-svg">',
        f"<title>{html.escape(title)}</title>",
        "<defs>"
        '<marker id="arch-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#60a5fa"/>'
        "</marker>"
        "</defs>",
        '<rect class="arch-background" width="100%" height="100%" rx="12" fill="#0b1220"/>',
        f'<text class="arch-label" x="28" y="34" font-family="system-ui,sans-serif" font-size="16" font-weight="700" fill="#f1f5f9">{html.escape(title)}</text>',
    ]
    pos: dict[str, tuple[int, int, int, int]] = {}
    for idx, nd in enumerate(nodes):
        if use_two_col:
            col = idx % 2
            row = idx // 2
            x = 42 + col * 500
            y = 64 + row * row_h
        else:
            x = 42
            y = 64 + idx * row_h
        pos[nd["id"]] = (x, y, col_w, box_h)

    # Render routed edges BEFORE foreground boxes/labels so arrows never cross box text
    palette = ("#60a5fa", "#34d399", "#a78bfa", "#fbbf24", "#f472b6", "#38bdf8")
    placed_labels: list[tuple[int, int]] = []
    edge_idx = 0
    for src, dst, lbl in cross_edges:
        if src not in pos or dst not in pos or src == dst:
            continue
        sx, sy, sw, sh = pos[src]
        dx, dy, dw, dh = pos[dst]
        edge_color = palette[edge_idx % len(palette)]
        edge_idx += 1

        if not use_two_col:
            # Clean right-side channel routing so vertical box stack stays 100% readable
            lane_x = sx + sw + 34 + (edge_idx * 26)
            if lane_x > w - 34:
                lane_x = sx + sw + 24 + ((edge_idx % 8) * 32)
            y1 = sy + 16 + ((edge_idx * 7) % 20)
            y2 = dy + 16 + ((edge_idx * 11) % 20)
            x1 = sx + sw
            x2 = dx + dw + 2
            path_d = (
                f"M {x1} {y1} L {lane_x - 10} {y1} "
                f"Q {lane_x} {y1}, {lane_x} {y1 + (10 if y2 > y1 else -10)} "
                f"L {lane_x} {y2 - (10 if y2 > y1 else -10)} "
                f"Q {lane_x} {y2}, {lane_x - 10} {y2} L {x2} {y2}"
            )
            lx = lane_x
            ly = int((y1 + y2) / 2)
        else:
            # 2-column routing via central gutter or outer sides
            if (sx < dx and dx > sx + sw) or (sx > dx and sx > dx + dw):
                x1 = sx + sw if sx < dx else sx
                x2 = dx - 2 if sx < dx else dx + dw + 2
                y1 = sy + sh // 2
                y2 = dy + dh // 2
                cx1 = int((x1 + x2) / 2)
                path_d = f"M {x1} {y1} C {cx1} {y1}, {cx1} {y2}, {x2} {y2}"
                lx = int((x1 + x2) / 2 + ((edge_idx % 3) - 1) * 34)
                ly = int((y1 + y2) / 2)
            else:
                out_left = sx == 42
                rail = (sx - 20 - (edge_idx % 5) * 14) if out_left else (sx + sw + 22 + (edge_idx % 5) * 14)
                x1 = sx if out_left else sx + sw
                x2 = (dx - 2) if out_left else (dx + dw + 2)
                y1 = sy + sh // 2
                y2 = dy + dh // 2
                path_d = f"M {x1} {y1} C {rail} {y1}, {rail} {y2}, {x2} {y2}"
                lx = rail
                ly = int((y1 + y2) / 2)

        # Nudge overlapping labels vertically so numbers never collide
        for px_old, py_old in placed_labels:
            if abs(lx - px_old) < 66 and abs(ly - py_old) < 20:
                ly = py_old + 22
        placed_labels.append((lx, ly))

        parts.append(
            f'<path d="{path_d}" fill="none" stroke="{edge_color}" stroke-opacity="0.78" stroke-width="1.8" marker-end="url(#arch-arrow)">'
            f"<title>{html.escape(src + ' -> ' + dst + ': ' + lbl)}</title></path>"
        )
        short_lbl = lbl.replace(" edge(s)", "")[:14]
        pill_w = max(28, len(short_lbl) * 7 + 12)
        parts.append(
            f'<g class="arch-edge-pill">'
            f'<rect class="arch-label-bg" x="{lx - pill_w // 2}" y="{ly - 10}" width="{pill_w}" height="18" rx="9" fill="#0f172a" stroke="{edge_color}" stroke-width="1"/>'
            f'<text class="arch-label" x="{lx}" y="{ly + 2.5}" text-anchor="middle" font-family="system-ui,sans-serif" font-size="10.5" font-weight="600" fill="#e2e8f0">{html.escape(short_lbl)}</text>'
            f"</g>"
        )

    for _idx, nd in enumerate(nodes):
        x, y, cw, ch = pos[nd["id"]]
        parts.append(
            f'<g class="arch-cluster" data-node-id="{html.escape(nd["id"])}">'
            f'<rect class="arch-node-box" x="{x}" y="{y}" width="{cw}" height="{ch}" rx="10" fill="#162032" stroke="#334155" stroke-width="1.5"/>'
            f'<rect x="{x}" y="{y}" width="6" height="{ch}" rx="3" fill="#3b82f6"/>'
            f'<text class="arch-label" x="{x + 18}" y="{y + 31}" font-family="system-ui,sans-serif" font-size="13" font-weight="600" fill="#f1f5f9">{html.escape(nd["label"][:46])}</text>'
            f"</g>"
        )
    parts.append("</svg>")
    return "\n".join(parts)


def build_diagram(
    graph: GraphIR,
    *,
    kind: str = "layers",
    root_dir: Path | None = None,
    exclude_noise: bool = False,
) -> dict[str, Any]:
    """Generate deterministic SVG + Mermaid + accessible list for `layers|flow|classes|cycles|er`."""
    k = kind.strip().lower()
    nodes_out: list[dict[str, str]] = []
    edges_out: list[tuple[str, str, str]] = []
    mermaid_lines: list[str] = []

    if k == "layers":
        lay = infer_layers(graph, exclude_noise=exclude_noise)
        mermaid_lines.append("flowchart TD")
        for lyr in lay["layers"]:
            nice = _LAYER_LABELS.get(lyr, lyr.replace("_", " ").title())
            lbl = sanitize_mermaid_label(f"{nice} ({len(lay['layers'][lyr])} files)")
            nodes_out.append({"id": lyr, "label": f"{nice} ({len(lay['layers'][lyr])} files)"})
            mermaid_lines.append(f'  {sanitize_mermaid_id(lyr)}["{lbl}"]')
        for ed in lay["layer_edges"]:
            edges_out.append((ed["src_layer"], ed["dst_layer"], f"{ed['count']} edge(s)"))
            mermaid_lines.append(
                f"  {sanitize_mermaid_id(ed['src_layer'])} -->|{ed['count']}| {sanitize_mermaid_id(ed['dst_layer'])}"
            )
        title = "Layer Dependency Map"

    elif k == "flow":
        tr = trace_request_flows(graph, root_dir=root_dir)
        mermaid_lines.append("sequenceDiagram")
        if tr["flows"]:
            fl = tr["flows"][0]
            for st in fl["steps"]:
                nid = str(st["node_id"])
                nodes_out.append({"id": nid, "label": str(st["qualified_name"])})
            for i in range(len(fl["steps"]) - 1):
                a, b = fl["steps"][i], fl["steps"][i + 1]
                edges_out.append((str(a["node_id"]), str(b["node_id"]), str(b["via"])))
                sa = sanitize_mermaid_id(str(a["qualified_name"]))
                sb = sanitize_mermaid_id(str(b["qualified_name"]))
                via_lbl = sanitize_mermaid_label(str(b["via"]), max_len=40)
                mermaid_lines.append(f"  {sa}->>{sb}: {via_lbl}")
            title = f"Request Flow: {fl['route']}"
        else:
            title = "Request Flow (no routes or entry points detected)"

    elif k == "classes":
        mermaid_lines.append("classDiagram")
        nodes_by_id = {n.id: n for n in graph.nodes}
        seen_ids: set[str] = set()
        for n in sorted((nd for nd in graph.nodes if nd.kind == NodeKind.CLASS), key=lambda x: x.qualified_name)[:20]:
            seen_ids.add(n.id)
            nodes_out.append({"id": n.id, "label": n.qualified_name})
            cname = sanitize_mermaid_id(n.name or n.qualified_name, prefix="cls")
            mermaid_lines.append(f"  class {cname}")
        for e in sorted(graph.edges, key=lambda x: x.id):
            if e.kind in (EdgeKind.INHERITS, EdgeKind.IMPLEMENTS) and e.src in seen_ids and e.dst in seen_ids:
                edges_out.append((e.src, e.dst, e.kind.value))
                sn = sanitize_mermaid_id(nodes_by_id[e.src].name or e.src, prefix="cls")
                dn = sanitize_mermaid_id(nodes_by_id[e.dst].name or e.dst, prefix="cls")
                mermaid_lines.append(f"  {dn} <|-- {sn}")
        title = "Class & Inheritance Diagram"

    elif k == "cycles":
        mermaid_lines.append("flowchart LR")
        files_by_id = {f.id: f for f in graph.files}
        nodes_by_id = {n.id: n for n in graph.nodes}
        adj: dict[str, set[str]] = {f.repo_rel_path: set() for f in graph.files}
        for e in graph.edges:
            if e.kind == EdgeKind.IMPORTS and e.status == EdgeStatus.RESOLVED and e.dst:
                source_node, destination_node = nodes_by_id.get(e.src), nodes_by_id.get(e.dst)
                if source_node and destination_node and source_node.file_id and destination_node.file_id and source_node.file_id in files_by_id and destination_node.file_id in files_by_id:
                    sp, dp = files_by_id[source_node.file_id].repo_rel_path, files_by_id[destination_node.file_id].repo_rel_path
                    if sp != dp:
                        adj[sp].add(dp)
        sccs = _tarjan_scc([f.repo_rel_path for f in graph.files], adj)
        for cyc in sccs:
            for p in cyc:
                nodes_out.append({"id": p, "label": p})
                mermaid_lines.append(f'  {sanitize_mermaid_id(p, prefix="f")}["{sanitize_mermaid_label(p)}"]')
            for i in range(len(cyc)):
                a, b = cyc[i], cyc[(i + 1) % len(cyc)]
                if b in adj.get(a, set()):
                    edges_out.append((a, b, "cycle"))
                    mermaid_lines.append(
                        f"  {sanitize_mermaid_id(a, prefix='f')} --> {sanitize_mermaid_id(b, prefix='f')}"
                    )
        title = f"Import Cycles ({len(sccs)} SCCs)"

    elif k == "er":
        mermaid_lines.append("erDiagram")
        ents = _detect_er_entities(graph, root_dir=root_dir)
        for ent in ents:
            ename = sanitize_mermaid_id(str(ent["name"]), prefix="ent")
            nodes_out.append({"id": ent["name"], "label": f"{ent['name']} ({ent['orm']})"})
            mermaid_lines.append(f"  {ename} {{")
            for fld in ent["fields"]:
                mermaid_lines.append(f"    string {sanitize_mermaid_id(str(fld), prefix='col')}")
            mermaid_lines.append("  }")
        title = f"Detected Data Models ({len(ents)} entities)"

    else:
        raise ValueError(f"Unsupported diagram kind '{kind}'; expected layers|flow|classes|cycles|er")

    svg = _render_box_svg(title, nodes_out, edges_out)
    mermaid_src = sanitize_mermaid_diagram("\n".join(mermaid_lines) + "\n")
    return {
        "kind": k,
        "title": title,
        "nodes": nodes_out,
        "edges": [{"src": s, "dst": d, "label": lbl} for s, d, lbl in edges_out],
        "svg": svg,
        "mermaid": mermaid_src,
        "list_view": [f"{s} -> {d} ({lbl})" for s, d, lbl in edges_out] or [n["label"] for n in nodes_out],
    }


def build_guided_learning_path(
    graph: GraphIR, *, root_dir: Path | None = None,
    studied_ids: set[str] | None = None, findings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build deterministic ordered 'read this first' tour grouped by layer with reading-time estimate."""
    pcard = build_project_card(graph)
    lay = infer_layers(graph)
    file_layers = lay["file_layers"]
    files_by_id = {f.id: f for f in graph.files}
    metrics = {m.node_id: m for m in graph.function_metrics}
    pr_map = {str(h["node_id"]): float(h.get("pagerank", 0.0)) for h in pcard.get("top_hubs", [])}
    ep_ids = {str(ep["node_id"]) for ep in pcard.get("entry_point_candidates", [])}

    fn_nodes = [n for n in graph.nodes if n.kind == NodeKind.FUNCTION and not n.is_test]
    callees_by_nid: dict[str, list[str]] = {}
    nodes_by_id = {n.id: n for n in graph.nodes}
    for e in graph.edges:
        if e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst and e.dst in nodes_by_id:
            callees_by_nid.setdefault(e.src, []).append(nodes_by_id[e.dst].name)

    scored: list[tuple[tuple[Any, ...], NodeRecord, str, int]] = []
    for n in fn_nodes:
        frec = files_by_id.get(n.file_id or "")
        rel_p = frec.repo_rel_path if frec else ""
        lyr = file_layers.get(rel_p, "other")
        if _is_noise_file(rel_p):
            continue
        start_line = n.start_line or 1
        loc = metrics[n.id].loc_code if n.id in metrics else max(1, (n.end_line or start_line) - start_line + 1)
        is_ep = 1 if n.id in ep_ids else 0
        scope = file_scope(rel_p, n.is_test)
        is_doc_or_bench = int(scope != "production")
        pr = pr_map.get(n.id, 0.0)
        scored.append(
            (
                (is_doc_or_bench, -is_ep, int(n.visibility.value != "public"), _LAYER_ORDER.get(lyr, 6), -pr, -loc, n.qualified_name, n.id),
                n,
                rel_p,
                loc,
            )
        )
    scored.sort(key=lambda x: x[0])
    # Prefer production code whenever available, then spread the first pass
    # across files so one large module does not dominate the reading sequence.
    if any(key[0] == 0 for key, *_ in scored):
        scored = [item for item in scored if item[0][0] == 0]
    first_pass, remaining = [], []
    seen_files: set[str] = set()
    for item in scored:
        if item[2] in seen_files:
            remaining.append(item)
        else:
            seen_files.add(item[2])
            first_pass.append(item)
    scored = first_pass + remaining
    studied = studied_ids or set()

    steps: list[dict[str, Any]] = []
    tot_loc = 0
    for idx, (_key, nd, rel_p, loc) in enumerate(scored[:25], start=1):
        tot_loc += loc
        lyr = file_layers.get(rel_p, "other")
        nice_lyr = _LAYER_LABELS.get(lyr, lyr.replace("_", " ").title())
        est_min = round(max(0.5, loc / 20.0), 1)
        doc_line = (nd.docstring or "").strip().splitlines()[0] if (nd.docstring or "").strip() else ""
        callees = sorted(set(callees_by_nid.get(nd.id, [])))[:4]
        checkpoints = [
            f"Signature: `{nd.signature or nd.name}`",
            f"Calls: {', '.join(f'`{c}`' for c in callees)}" if callees else "Leaf/self-contained function (no resolved internal callees).",
        ]
        if doc_line:
            checkpoints.insert(0, f"Summary: {doc_line}")
        related = [f for f in findings or [] if f.get("file") == rel_p and (nd.start_line or 1) <= int(f.get("start_line") or 0) <= (nd.end_line or nd.start_line or 1)]
        steps.append(
            {
                "order": idx,
                "node_id": nd.id,
                "qualified_name": nd.qualified_name,
                "name": nd.name,
                "file": rel_p,
                "start_line": nd.start_line,
                "end_line": nd.end_line,
                "layer": nice_lyr,
                "is_entry_point": nd.id in ep_ids,
                "loc_code": loc,
                "estimated_minutes": est_min,
                "checkpoints": checkpoints,
                "scope": file_scope(rel_p, nd.is_test),
                "studied": nd.id in studied or nd.qualified_name in studied,
                "related_findings": related,
            }
        )

    return {
        "steps": steps,
        "total_steps": len(steps),
        "total_estimated_minutes": round(max(1.0, tot_loc / 20.0), 1),
        "reading_speed_note": "Estimated reading time assumes ~20 code lines/minute (heuristic).",
        "next_step": next((step for step in steps if not step["studied"]), None),
    }
