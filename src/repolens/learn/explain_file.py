"""A3: Rule-based File Role Classifier, File Lesson, and Module/Package Lesson."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from repolens.comprehend.cards import build_file_card, build_module_card
from repolens.graph.ir import FileRecord, GraphIR
from repolens.knowledge_roles import file_scope
from repolens.learn.content import load_yaml_pack

_DOC_EXTS = frozenset({".md", ".rst", ".txt", ".adoc"})
_BUILD_NAMES = frozenset(
    {
        "makefile",
        "dockerfile",
        "cmakelists.txt",
        "pyproject.toml",
        "package.json",
        "go.mod",
        "pom.xml",
        "build.gradle",
        "setup.py",
        "setup.cfg",
    }
)


def classify_file_roles(
    graph: GraphIR,
    file_rec: FileRecord,
    fcard: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Classify a file's architectural role(s) with explicit triggered evidence."""
    fc = fcard or build_file_card(graph, target=file_rec.id)
    p_low = file_rec.repo_rel_path.lower()
    fname = p_low.rsplit("/", 1)[-1]
    stem = fname.rsplit(".", 1)[0]
    ext = ("." + fname.rsplit(".", 1)[-1]) if "." in fname else ""

    sym_names = [str(s.get("qualified_name", "")).lower() for s in fc.get("symbols", [])]
    short_names = [qn.rsplit(".", 1)[-1].rsplit("::", 1)[-1] for qn in sym_names]
    ext_imports = [str(im.get("dst_label", "")).lower() for im in fc.get("external_or_unresolved_imports", [])]
    int_imports = [str(im.get("dst_label", "")).lower() for im in fc.get("internal_imports", [])]
    all_imports_txt = " ".join(ext_imports + int_imports)

    roles: list[dict[str, Any]] = []

    def _add(role: str, ev: str) -> None:
        roles.append({"role": role, "evidence": ev, "label": "STATIC_INFERENCE"})

    if file_rec.is_test or any(seg in p_low.split("/") for seg in ("test", "tests", "__tests__", "spec", "specs")):
        _add("test", f"Path/framework test heuristic (`is_test={file_rec.is_test}`, `{file_rec.repo_rel_path}`).")

    if file_scope(p_low, file_rec.is_test) == "documentation" or ext in _DOC_EXTS:
        _add("documentation", f"Documentation filename or extension (`{fname}`).")

    if fname in _BUILD_NAMES or any(seg in p_low for seg in ("deploy", ".github/workflows", "docker", "helm", "k8s")):
        _add("build_deploy", f"Build/deployment manifest pattern (`{fname}`).")

    if file_scope(p_low, file_rec.is_test) == "generated":
        _add("generated", f"Generated-file naming pattern (`{fname}`).")

    if "migration" in p_low or "alembic" in p_low:
        _add("migration", f"Migration path pattern (`{file_rec.repo_rel_path}`).")

    if any(tok in p_low for tok in ("config", "settings", ".env")) or stem in ("config", "settings", "constants"):
        _add("configuration", f"Configuration path/name (`{fname}`).")

    if any(tok in p_low for tok in ("middleware", "interceptor", "filter")):
        _add("middleware", f"Middleware path/name (`{fname}`).")

    if any(tok in p_low for tok in ("route", "routes", "controller", "views", "endpoint", "api", "handler")) or any(
        fw in all_imports_txt for fw in ("fastapi", "flask", "express", "gin", "chi", "spring")
    ):
        _add("route_controller", "Route/controller naming or web framework import detected.")

    if stem in ("cli", "cmd", "command", "commands") or "cmd" in p_low.split("/") or any(
        fw in all_imports_txt for fw in ("typer", "click", "argparse", "cobra", "commander")
    ):
        _add("cli", "CLI path/name or CLI framework import detected.")

    if ext in (".jsx", ".tsx", ".vue", ".svelte") or any(tok in p_low for tok in ("components/", "pages/", "ui/static")):
        _add("ui_component", f"UI extension/directory (`{file_rec.repo_rel_path}`).")

    if any(tok in p_low for tok in ("model", "models", "schema", "schemas", "entity", "entities")) or any(
        fw in all_imports_txt for fw in ("sqlalchemy", "prisma", "mongoose", "gorm", "pydantic")
    ):
        _add("data_model", "Data-model/schema naming or ORM/validation import detected.")

    if any(tok in p_low for tok in ("repo", "repository", "dao", "store", "db", "database")) or any(
        fw in all_imports_txt for fw in ("sqlite3", "psycopg", "pymongo", "database/sql")
    ):
        _add("repository_dao", "Persistence/store/DAO path or database driver import detected.")

    if any(tok in p_low for tok in ("service", "services", "usecase", "domain", "engine", "logic")):
        _add("service_business_logic", f"Service/domain naming (`{file_rec.repo_rel_path}`).")

    if any(tok in p_low for tok in ("util", "utils", "helper", "helpers", "common", "shared")):
        _add("utility_helper", f"Utility/helper naming (`{file_rec.repo_rel_path}`).")

    if stem in ("main", "__main__", "app", "server", "index", "manage") or any(
        nm in ("main", "__main__", "cli", "serve") for nm in short_names
    ):
        _add("entry_point", f"Entry-point filename/symbol (`{fname}`).")

    if not roles:
        _add("unclear", "Role unclear from path, imports, and symbol structure.")
    return roles


def _annotate_external_imports(ext_imports: list[dict[str, Any]]) -> list[dict[str, Any]]:
    pkgs = load_yaml_pack("packages.yaml").get("packages", {}) or {}
    out: list[dict[str, Any]] = []
    for im in ext_imports:
        raw_lbl = str(im.get("dst_label", "")).strip()
        root_pkg = raw_lbl.split(".", 1)[0].split("/", 1)[0].lstrip("@").lower()
        info = pkgs.get(root_pkg)
        out.append(
            {
                **im,
                "package_key": root_pkg,
                "detected_category": info.get("category") if isinstance(info, dict) else None,
                "detected_purpose": info.get("purpose") if isinstance(info, dict) else None,
            }
        )
    return out


def build_file_lesson(
    graph: GraphIR,
    *,
    target: str,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Build deterministic A3 File Lesson combining role inference, annotated imports, and symbols."""
    fcard = build_file_card(graph, target=target)
    frec = next(f for f in graph.files if f.id == fcard["file_id"])
    roles = classify_file_roles(graph, frec, fcard=fcard)

    # Read leading comment/lines if no module docstring
    leading_txt = str(fcard.get("module_docstring", ""))
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is not None:
        fp = base if graph.snapshot.input_kind == "single_file" else base / frec.repo_rel_path
        if fp.is_file() and leading_txt == "No docstring present":
            head_lines = [
                ln for ln in fp.read_text(encoding="utf-8", errors="replace").splitlines()[:6]
                if ln.strip().startswith(("#", "//", "/*"))
            ]
            if head_lines:
                leading_txt = "\n".join(head_lines)

    sym_facts = [
        {
            **s,
            "summary": f"{s['kind']} `{s['qualified_name']}` (lines {s['start_line']}-{s['end_line']})",
        }
        for s in fcard.get("symbols", [])
    ]

    return {
        "level": "file_lesson",
        "file": frec.repo_rel_path,
        "language": frec.language,
        "parse_status": frec.parse_status.value,
        "loc": fcard["loc"],
        "roles": roles,
        "leading_documentation": leading_txt,
        "symbols": sym_facts,
        "internal_imports": fcard["internal_imports"],
        "external_imports": _annotate_external_imports(fcard["external_or_unresolved_imports"]),
        "importers": fcard["reverse_importers"],
        "test_links": fcard["test_links"],
        "diagnostics": fcard["diagnostics"],
        "facts": fcard["facts"],
    }


def build_module_lesson(graph: GraphIR, *, target: str) -> dict[str, Any]:
    """Build deterministic A3 Module/Package Lesson with SCC cycles & layer notes."""
    mcard = build_module_card(graph, target=target)
    files_by_path = {f.repo_rel_path: f for f in graph.files}
    member_roles: list[dict[str, Any]] = []
    for rel_p in mcard.get("files", []):
        frec = files_by_path.get(rel_p)
        if frec:
            roles = classify_file_roles(graph, frec)
            member_roles.append(
                {"file": rel_p, "roles": [r["role"] for r in roles], "language": frec.language}
            )
    return {
        "level": "module_lesson",
        **mcard,
        "member_roles": member_roles,
        "has_import_cycles": bool(mcard.get("file_sccs")),
        "fan_in_total": sum(mcard.get("incoming_module_edges", {}).values()),
        "fan_out_total": sum(mcard.get("outgoing_module_edges", {}).values()),
    }
