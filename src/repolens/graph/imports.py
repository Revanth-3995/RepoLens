"""Phase 1 best-effort intra-repo import path resolution per language."""

from __future__ import annotations

import posixpath
from dataclasses import dataclass

from repolens.adapters.base import ImportFact
from repolens.graph.enums import EdgeStatus
from repolens.graph.ir import FileRecord

_JS_TS_EXTS: tuple[str, ...] = (
    ".ts",
    ".tsx",
    ".mts",
    ".cts",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
)


@dataclass(slots=True)
class ImportResolution:
    """Outcome of resolving an ImportFact against files inside the repository."""

    status: EdgeStatus
    target_paths: tuple[str, ...] = ()
    external_name: str | None = None


class RepoImportIndex:
    """Lookup tables built from discovered repo files for deterministic import resolution."""

    def __init__(self, files: list[FileRecord], go_module_path: str | None = None) -> None:
        self.all_paths: set[str] = {f.repo_rel_path for f in files}
        self.sorted_paths: list[str] = sorted(self.all_paths)
        self.go_module_path = go_module_path
        self.by_dir: dict[str, list[str]] = {}
        self.java_by_suffix: dict[str, list[str]] = {}
        self.java_by_pkg_dir: dict[str, list[str]] = {}
        for p in self.sorted_paths:
            d = posixpath.dirname(p)
            self.by_dir.setdefault(d, []).append(p)
            if p.endswith(".java"):
                # Index every suffix sub-path so Java com/example/Foo.java lookup is O(1)
                parts = p.split("/")
                for idx in range(len(parts)):
                    suffix = "/".join(parts[idx:])
                    self.java_by_suffix.setdefault(suffix, []).append(p)
                if d:
                    d_parts = d.split("/")
                    for idx in range(len(d_parts)):
                        pkg_suffix = "/".join(d_parts[idx:])
                        self.java_by_pkg_dir.setdefault(pkg_suffix, []).append(p)

    def resolve(self, file_rec: FileRecord, imp: ImportFact) -> ImportResolution:
        """Resolve an import statement to intra-repo file paths or an external target."""
        if imp.is_dynamic:
            return ImportResolution(status=EdgeStatus.DYNAMIC)

        lang = file_rec.language
        if lang == "python":
            return self._resolve_python(file_rec.repo_rel_path, imp)
        if lang in ("javascript", "typescript"):
            return self._resolve_js_ts(file_rec.repo_rel_path, imp)
        if lang == "java":
            return self._resolve_java(imp)
        if lang == "go":
            return self._resolve_go(imp)
        if lang in ("c", "cpp"):
            return self._resolve_c_cpp(file_rec.repo_rel_path, imp)

        return ImportResolution(
            status=EdgeStatus.UNRESOLVED,
            external_name=imp.module_specifier,
        )

    def _resolve_python(self, src_path: str, imp: ImportFact) -> ImportResolution:
        spec = imp.module_specifier.strip()
        if imp.is_relative:
            base_dir = posixpath.dirname(src_path)
            for _ in range(max(0, imp.relative_level - 1)):
                if not base_dir:
                    return ImportResolution(
                        status=EdgeStatus.UNRESOLVED,
                        external_name=f"{'.' * imp.relative_level}{spec}",
                    )
                base_dir = posixpath.dirname(base_dir)

            candidates: list[str] = []
            if spec:
                rel_mod = spec.replace(".", "/")
                joined = (
                    posixpath.normpath(posixpath.join(base_dir, rel_mod)) if base_dir else rel_mod
                )
                candidates.extend(self._python_candidates(joined))
            elif imp.imported_names:
                for name in imp.imported_names:
                    joined = (
                        posixpath.normpath(posixpath.join(base_dir, name)) if base_dir else name
                    )
                    candidates.extend(self._python_candidates(joined))
            else:
                init_p = posixpath.join(base_dir, "__init__.py") if base_dir else "__init__.py"
                if init_p in self.all_paths:
                    candidates.append(init_p)

            matches = _dedupe_existing(candidates, self.all_paths)
            return self._finalize(matches, f"{'.' * imp.relative_level}{spec or '*'}")

        if not spec:
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name="<empty>")

        mod_path = spec.replace(".", "/")
        prefixes = ["", "src"]
        candidates = []
        for prefix in prefixes:
            base = posixpath.join(prefix, mod_path) if prefix else mod_path
            candidates.extend(self._python_candidates(base))

        matches = _dedupe_existing(candidates, self.all_paths)
        if not matches and "." in spec:
            # Handle `from pkg.mod import submod` where `submod` might be a submodule
            parent_mod = spec.rsplit(".", 1)[0].replace(".", "/")
            for prefix in prefixes:
                base = posixpath.join(prefix, parent_mod) if prefix else parent_mod
                candidates.extend(self._python_candidates(base))
            matches = _dedupe_existing(candidates, self.all_paths)

        return self._finalize(matches, spec)

    @staticmethod
    def _python_candidates(base: str) -> list[str]:
        return [f"{base}.py", f"{base}.pyi", f"{base}/__init__.py"]

    def _resolve_js_ts(self, src_path: str, imp: ImportFact) -> ImportResolution:
        spec = imp.module_specifier.strip()
        if not spec.startswith("."):
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=spec)

        base_dir = posixpath.dirname(src_path)
        joined = (
            posixpath.normpath(posixpath.join(base_dir, spec))
            if base_dir
            else posixpath.normpath(spec)
        )
        if joined.startswith(".."):
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=spec)

        candidates: list[str] = [joined]
        # TS ESM imports often write './foo.js' pointing to './foo.ts' or './foo.tsx'
        stem = joined
        for js_ext in (".js", ".jsx", ".mjs", ".cjs"):
            if joined.endswith(js_ext):
                stem = joined[: -len(js_ext)]
                break

        for ext in _JS_TS_EXTS:
            candidates.append(f"{stem}{ext}")
            candidates.append(f"{joined}{ext}")
        for ext in _JS_TS_EXTS:
            candidates.append(f"{joined}/index{ext}")

        matches = _dedupe_existing(candidates, self.all_paths)
        return self._finalize(matches, spec)

    def _resolve_java(self, imp: ImportFact) -> ImportResolution:
        spec = imp.module_specifier.strip()
        if not spec:
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=spec)

        if spec.endswith(".*"):
            pkg_dir = spec[:-2].replace(".", "/")
            matches = self.java_by_pkg_dir.get(pkg_dir, [])
            return self._finalize(matches, spec)

        class_rel = spec.replace(".", "/") + ".java"
        matches = self.java_by_suffix.get(class_rel, [])
        if not matches and "." in spec:
            # Static import of member: com.example.Foo.bar -> com/example/Foo.java
            outer_rel = spec.rsplit(".", 1)[0].replace(".", "/") + ".java"
            matches = self.java_by_suffix.get(outer_rel, [])
        return self._finalize(matches, spec)

    def _resolve_go(self, imp: ImportFact) -> ImportResolution:
        spec = imp.module_specifier.strip()
        if not spec:
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=spec)

        rel_pkg: str | None = None
        if self.go_module_path and (
            spec == self.go_module_path or spec.startswith(self.go_module_path + "/")
        ):
            rel_pkg = spec[len(self.go_module_path) :].lstrip("/")
        elif spec.startswith("./") or spec.startswith("../"):
            rel_pkg = spec.lstrip("./")

        if rel_pkg is None:
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=spec)

        pkg_files = [
            p
            for p in self.by_dir.get(rel_pkg, [])
            if p.endswith(".go") and not p.endswith("_test.go")
        ]
        return self._finalize(pkg_files, spec)

    def _resolve_c_cpp(self, src_path: str, imp: ImportFact) -> ImportResolution:
        spec = imp.module_specifier.strip()
        if not spec:
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=spec)

        if not imp.is_quoted_include:
            return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=spec)

        src_dir = posixpath.dirname(src_path)
        candidates = [
            (
                posixpath.normpath(posixpath.join(src_dir, spec))
                if src_dir
                else posixpath.normpath(spec)
            ),
            posixpath.normpath(spec),
            posixpath.normpath(posixpath.join("include", spec)),
            posixpath.normpath(posixpath.join("src", spec)),
        ]
        matches = _dedupe_existing(candidates, self.all_paths)
        return self._finalize(matches, spec)

    @staticmethod
    def _finalize(matches: list[str], external_name: str) -> ImportResolution:
        if len(matches) == 1:
            return ImportResolution(status=EdgeStatus.RESOLVED, target_paths=(matches[0],))
        if len(matches) > 1:
            return ImportResolution(
                status=EdgeStatus.AMBIGUOUS,
                target_paths=tuple(matches),
                external_name=external_name,
            )
        return ImportResolution(status=EdgeStatus.UNRESOLVED, external_name=external_name)


def _dedupe_existing(candidates: list[str], all_paths: set[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for c in candidates:
        norm = posixpath.normpath(c)
        if norm in all_paths and norm not in seen:
            seen.add(norm)
            result.append(norm)
    return result


def parse_go_module_name(go_mod_content: str) -> str | None:
    """Extract the `module <path>` directive from a go.mod file."""
    for line in go_mod_content.splitlines():
        stripped = line.strip()
        if stripped.startswith("module "):
            parts = stripped.split()
            if len(parts) >= 2:
                return parts[1].strip()
    return None
