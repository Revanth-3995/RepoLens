# RepoLens Architecture

## 1. Overview and Design Principles

RepoLens is a fully offline, deterministic static code analysis tool that transforms any codebase (git repository, arbitrary directory, or single file) into a typed knowledge graph stored in SQLite (`Phase 1` foundation + `Phase 2` resolution/complexity/evaluation). Core principles:

- **Zero LLM / zero network at analysis time** (network is used only in `corpus/fetch.py` to clone pinned benchmark repositories; pinned tree-sitter grammars load purely from local installed wheels with zero runtime downloads).
- **Never execute analyzed code** (only static parsing via `tree-sitter` and Python's `ast` module).
- **Strict determinism**: sorted filesystem traversal, canonical POSIX-style relative paths, deterministic SHA-256 node/edge IDs, and reproducible graph hashing. Repeat runs on unchanged inputs yield byte-identical graph hashes.
- **Pure & stateless extraction**: `LanguageAdapter.extract()` is pure and stateless so future parallelism can merge sorted per-file results deterministically.
- **Honest tiers**:
  - **Tier 0**: Any text file (file-level node, LOC counts, raw-byte content hash).
  - **Tier 1**: Languages with a tree-sitter grammar (`python`, `javascript`, `typescript`, `java`, `go`, `c`, `cpp`). Extracts symbols, containment, imports, inheritance/implements, and raw call sites by name (`unresolved` or `ambiguous`). Python augments tree-sitter with stdlib `ast` enrichment keyed by `(line, col)` and falls back to tree-sitter-only if `ast.parse` fails.
  - **Tier 2** (Phase 2 hook): Resolved call/reference edges via a pluggable `EdgeProvider` interface.
- **First-class instrumentation**: per-stage wall-clock timing, peak RSS memory, separated LOC counts (blank/comment/code), throughput (`files/sec`, `KLOC/sec`), DB size on disk, coverage (`files_parsed / files_seen`), grammar versions, Python version, and machine-readable JSON run reports.

---

## 2. Final Directory Tree

```text
Repolens/
├── pyproject.toml
├── uv.lock
├── Makefile
├── README.md
├── LICENSE
├── .pre-commit-config.yaml
├── .gitignore                      # Includes corpus/repos/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── SCHEMA.md
│   ├── DECISIONS.md
│   ├── LANGUAGE_SUPPORT.md         # Qualified-name conventions, function policy & CCN rules
│   └── EVAL_PROTOCOL.md            # Dev/held-out discipline, baselines & bootstrap rules
├── src/
│   └── repolens/
│       ├── __init__.py
│       ├── cli.py                  # Typer CLI: index, stats, export, doctor, symbols, bench, degrade, eval
│       ├── config.py               # Runtime config, defaults, ignore patterns, limits
│       ├── pipeline.py             # End-to-end orchestration + parallel/incremental cache
│       ├── ingest/                 # Discovery, ignore, language detection, hashing, SourceReader, snapshot
│       ├── adapters/               # Pure stateless LanguageAdapter + tree-sitter queries + ast enrichment
│       ├── graph/                  # Typed IR dataclasses, deterministic IDs, builder
│       ├── resolve/                # Phase 2 providers (native, naive_name, pycg), bindings, MRO/CHA, config loaders
│       ├── store/                  # SQLite WAL store, Schema v1/v2 migrations, queries, degrade views
│       ├── metrics/                # Stage timers, RSS sampler, complexity.py, decision_points.yaml, RunReport
│       ├── retrieve/               # Phase 3 offline BM25/BM25F, B0-B5 baselines, candidate pool, TREC runs
│       ├── features/               # Phase 3 frozen 41-feature extractor (x_L, x_C, x_G, x_R)
│       ├── qa/                     # Benchmark selection, locked splits, blind pooling & inter-rater tools
│       ├── rank/                   # Phase 4 supervised rankers (LR, LightGBM GBDT/LambdaMART), nested CV
│       ├── exp/                    # Phase 4 E1-E9 / X1-X7 suite, cluster bootstrap, Task F gates, reports
│       └── eval/                   # Corpus splits, blind sample/viewer, 7 baseline wrappers, report/tables/figures
├── corpus/
│   ├── manifest.yaml               # 25+ pinned open-source benchmark repositories
│   ├── manifest.lock.json          # Resolved HEAD commits recorded on first fetch (if unverified)
│   └── fetch.py                    # Clones repos at pinned commits (network only at fetch time)
└── tests/
    ├── unit/
    │   ├── test_ids.py
    │   ├── test_ingest.py
    │   ├── test_source_reader.py
    │   ├── test_store.py
    │   ├── test_imports.py
    │   └── test_metrics.py
    ├── fixtures/
    │   ├── python/
    │   ├── javascript/
    │   ├── typescript/
    │   ├── java/
    │   ├── go/
    │   ├── c/
    │   ├── cpp/
    │   └── edge_cases/             # Empty, non-UTF8, binary, 5MB+, symlink loop, unicode, syntax error
    ├── golden/                     # Hand-written expected JSON facts per language fixture
    └── integration/
        ├── test_determinism.py     # Repeat run + CRLF-vs-LF invariance tests
        ├── test_robustness.py
        ├── test_multi_repo.py
        └── test_cli.py
```

---

## 3. Pipeline Architecture

```text
  Input Path (git repo | dir | single file)
       │
       ▼
  [1. Ingest] ──► discovery (sorted, loop-safe) + ignore rules + language detection
       │          + raw-byte SHA-256 + decoding/binary check + LOC + Diagnostics
       │          (single-file input uses filename as repo_rel_path)
       ▼
  [2. Parse]  ──► Pure, stateless LanguageAdapter.extract(SourceFile) -> ExtractedFacts
       │          (Tier 1: tree-sitter .scm + Python ast enrichment; Tier 0: file-only)
       ▼
  [3. Graph]  ──► GraphBuilder (sorted merge): repository/directory/file/module nodes,
       │          containment/inheritance/implements/raw-calls edges (module node is src
       │          for module-level imports/calls; src is NEVER null),
       │          intra-repo import resolution + `external` nodes,
       │          deterministic IDs + canonical graph_hash
       │          [Hook: EdgeProvider.provide_edges(...) for Phase 2 Tier 2]
       ▼
  [4. Store]  ──► SQLite (WAL mode) atomic snapshot transaction + indices
       │          (SnapshotRecord includes root_path; SourceReader slices by start_byte..end_byte)
       ▼
  [5. Metrics]──► RunReport JSON (stage timings, peak RSS, LOC, KLOC/s, DB size, coverage,
                  Python version, grammar versions)
```

---

## 4. Coordinate System & Source Reader

- **Line numbers (`start_line`, `end_line`)**: 1-based line numbers.
- **Column numbers (`start_col`, `end_col`)**: 0-based **BYTE offsets within the line** (matching `tree-sitter`'s native `node.start_point.column` / `node.end_point.column`).
- **Byte offsets (`start_byte`, `end_byte`)**: 0-based **file-level BYTE offsets** into the raw file bytes (`node.start_byte` / `node.end_byte`).
- **`SourceReader`** (`src/repolens/ingest/source_reader.py`): Given a `SnapshotRecord` (`root_path`), `FileRecord` (`repo_rel_path`, `content_hash`), and `(start_byte, end_byte)`, re-reads the raw file bytes, verifies `sha256(raw_bytes) == file.content_hash`, and returns the exact byte slice decoded using `file.encoding`. This prepares Phase 3 body extraction without bloating the Phase 1 SQLite database.

---

## 5. Graph IR Dataclasses (`src/repolens/graph/enums.py` & `ir.py`)

### Enums
```python
class Tier(IntEnum):
    TIER_0 = 0  # File-level facts only
    TIER_1 = 1  # Tree-sitter (+ stdlib ast for Python): symbols, containment, imports, inheritance, raw calls
    TIER_2 = 2  # Phase 2 resolved calls/references

class NodeKind(str, Enum):
    REPOSITORY = "repository"
    DIRECTORY = "directory"
    FILE = "file"
    MODULE = "module"
    CLASS = "class"         # covers class, interface, struct, enum (raw_kind captures exact construct)
    FUNCTION = "function"   # covers function, method, constructor
    EXTERNAL = "external"   # unresolved external import target

class EdgeKind(str, Enum):
    CONTAINS = "contains"
    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    REFERENCES = "references"
    TESTS = "tests"         # stubbed in Phase 1

class EdgeStatus(str, Enum):
    RESOLVED = "resolved"
    AMBIGUOUS = "ambiguous"
    UNRESOLVED = "unresolved"
    DYNAMIC = "dynamic"

class ParseStatus(str, Enum):
    PARSED = "parsed"
    PARTIAL = "partial"     # syntax error encountered, partial AST extracted
    SKIPPED = "skipped"     # ignored, binary, too large, etc.
    ERROR = "error"         # permission error, decode failure, etc.

class Visibility(str, Enum):
    PUBLIC = "public"
    PRIVATE = "private"
    PROTECTED = "protected"
    INTERNAL = "internal"
    PACKAGE = "package"
    UNKNOWN = "unknown"
```

### Core IR Dataclasses
```python
@dataclass(frozen=True, slots=True)
class SourceLocation:
    file_id: str
    start_line: int   # 1-based
    start_col: int    # 0-based byte offset within line
    end_line: int     # 1-based
    end_col: int      # 0-based byte offset within line
    start_byte: int   # 0-based file byte offset
    end_byte: int     # 0-based file byte offset

@dataclass(frozen=True, slots=True)
class NodeRecord:
    id: str                         # SHA-256 hex (32 chars) of (repo_rel_path, kind, qualified_name, ordinal)
    kind: NodeKind
    name: str
    qualified_name: str
    language: str
    file_id: str | None             # None for repository/directory/external
    start_line: int | None
    start_col: int | None           # 0-based byte offset within line
    end_line: int | None
    end_col: int | None             # 0-based byte offset within line
    start_byte: int | None          # 0-based file byte offset
    end_byte: int | None            # 0-based file byte offset
    signature: str | None
    docstring: str | None
    visibility: Visibility
    is_test: bool
    content_hash: str | None
    tier: Tier
    extractor_name: str
    extractor_version: str
    raw_kind: str | None = None     # e.g., "interface", "struct", "enum", "method"
    ordinal: int = 0                # Assigned in source-position order for duplicates

@dataclass(frozen=True, slots=True)
class EdgeRecord:
    id: str                         # SHA-256 hex (32 chars) of (src, kind, call-site file/line/col, target_name, ordinal)
    src: str                        # NEVER null; module node used for module-level imports/calls
    dst: str | None                 # NodeRecord.id (incl. external) or None when unresolved/ambiguous/dynamic
    kind: EdgeKind
    status: EdgeStatus              # Attribute (not part of edge ID)
    provenance: str                 # Attribute "<extractor_name>@<extractor_version>" (not part of edge ID)
    call_site: SourceLocation | None
    target_name: str | None = None  # Raw called/imported/inherited symbol text
    candidates: tuple[str, ...] = () # Candidate NodeRecord IDs or raw targets when status == AMBIGUOUS
    ordinal: int = 0                # Disambiguates identical call-site edge keys in source order

@dataclass(frozen=True, slots=True)
class FileRecord:
    id: str                         # Deterministic ID from repo_rel_path
    repo_rel_path: str              # Canonical POSIX path (filename for single-file input)
    language: str
    tier: Tier
    size_bytes: int
    content_hash: str               # SHA-256 over raw_bytes
    encoding: str
    loc_total: int
    loc_code: int
    loc_comment: int
    loc_blank: int
    parse_status: ParseStatus
    is_test: bool

@dataclass(frozen=True, slots=True)
class DiagnosticRecord:
    id: str
    file_path: str                  # Repo-relative POSIX path
    stage: str                      # "ingest" | "parse" | "graph" | "store"
    severity: str                   # "info" | "warning" | "error"
    reason_code: str                # e.g., "NON_UTF8_FALLBACK", "SYNTAX_ERROR_PARTIAL", "BINARY_FILE"
    message: str

@dataclass(frozen=True, slots=True)
class SnapshotRecord:
    id: str                         # SHA-256 hex (32 chars) of (input_kind, root_name, git_commit or "", graph_hash)
    input_kind: str                 # "git_repo" | "directory" | "single_file"
    root_name: str
    root_path: str                  # Absolute normalized path on disk (excluded from graph_hash)
    git_commit: str | None
    file_count_seen: int
    file_count_parsed: int
    graph_hash: str                 # SHA-256 over canonical sorted nodes + edges
    tool_version: str
    created_at: str                 # ISO-8601 UTC (excluded from graph_hash)
```

### Deterministic ID & Hash Derivation (`src/repolens/graph/ids.py`)
All hashes use length-prefixed or `\x00`-delimited UTF-8 encoding via SHA-256 truncated to 32 hex characters (128 bits), except `graph_hash` and `content_hash` which use the full 64-character SHA-256 hex digest:
- **Node ID**: `sha256_32("node", repo_rel_path, kind.value, qualified_name, str(ordinal))`
  - `ordinal` is assigned deterministically in source-position order (`(start_line, start_col, start_byte)`).
- **External Node ID**: `sha256_32("external", language, qualified_name)`
- **Edge ID**: `sha256_32("edge", src, kind.value, call_site_file_id or "", str(start_line or -1), str(start_col or -1), target_name or "", str(ordinal))`
  - Notice `dst`, `status`, and `provenance` are intentionally **excluded** from the Edge ID so Phase 2 can resolve/upgrade an edge in place without changing its ID.
- **`snapshot.id`**: `sha256_32("snapshot", input_kind, root_name, git_commit or "", graph_hash)`
  - Content-addressed over the snapshot's input kind, root name, optional git commit, and graph hash; `root_path` and `created_at` are excluded so identical checkouts produce the same `snapshot.id`.
- **`graph_hash`**: Full 64-char SHA-256 over canonical JSON lines of all `NodeRecord` objects sorted by `id` followed by all `EdgeRecord` objects sorted by `id`. `root_path`, `created_at`, and `snapshot.id` are excluded.

---

## 6. Adapter Interface and Phase 2 Hook (`src/repolens/adapters/base.py`)

```python
@dataclass(frozen=True, slots=True)
class CapabilityManifest:
    language: str
    tier: Tier
    extractor_name: str
    extractor_version: str
    file_extensions: tuple[str, ...]
    filenames: tuple[str, ...] = ()
    supports_symbols: bool = False
    supports_containment: bool = False
    supports_imports: bool = False
    supports_calls: bool = False
    supports_inheritance: bool = False
    supports_implements: bool = False
    supports_docstrings: bool = False
    supports_visibility: bool = False
    supports_complexity_ast: bool = False

@dataclass(frozen=True, slots=True)
class SourceFile:
    file_id: str
    repo_rel_path: str
    language: str
    content: str
    raw_bytes: bytes
    encoding: str
    is_test: bool

class LanguageAdapter(ABC):
    """Pure, stateless per-file extractor."""

    @abstractmethod
    def capabilities(self) -> CapabilityManifest:
        """Return static capability declaration for this adapter."""

    @abstractmethod
    def extract(self, source_file: SourceFile) -> ExtractedFacts:
        """Extract language facts from a single source file without side effects or code execution."""

class EdgeProvider(Protocol):
    """Phase 2 extension hook for Tier 2 resolved call/reference/test edges."""
    name: str
    version: str

    def provide_edges(
        self,
        snapshot: SnapshotRecord,
        nodes: Sequence[NodeRecord],
        existing_edges: Sequence[EdgeRecord],
        files: Sequence[FileRecord],
    ) -> list[EdgeRecord]:
        """Return refined or newly resolved edges (preserving Edge IDs when upgrading Phase 1 edges)."""
```

---

## 7. CLI & Instrumentation Design

### CLI (`src/repolens/cli.py`)
- `repolens index <path> [--out DIR] [--languages LIST] [--max-file-size BYTES] [--seed INT]`
  - Creates/updates `<out>/repolens.db` (defaults to `.repolens/repolens.db`) and writes `<out>/run_report.json`.
- `repolens stats <db> [--snapshot ID]`
  - Prints files by language/tier, nodes/edges by kind & status, coverage ratio, and diagnostics summary.
- `repolens export <db> --format json|graphml [--out FILE] [--snapshot ID]`
  - Exports deterministic JSON or GraphML representation of the graph.
- `repolens doctor`
  - Verifies Python version, SQLite version + WAL support, offline loading of all pinned `tree-sitter` grammars (passes with network disabled), and prints exact grammar/package versions.
- `repolens symbols <db> <query> [--limit N] [--snapshot ID]`
  - Substring lookup by `name` or `qualified_name` for sanity checking.
- `repolens bench [--manifest corpus/manifest.yaml] [--repos-dir corpus/repos] [--out DIR] [--repeats N] [--limit N]`
  - Indexes each repo in a **fresh subprocess** for `--repeats N` iterations (reporting cold run, warm runs, and median metrics) and writes `bench_results.csv` plus per-repo JSON reports.

### Instrumentation (`src/repolens/metrics/`)
Every `index` run produces a `RunReport` JSON containing:
- `run_id`, `snapshot_id`, `graph_hash`, `seed`
- `timings_ms`: `ingest`, `parse`, `graph_build`, `import_resolve`, `store_write`, `total`
- `peak_rss_bytes` (via `resource.getrusage` on POSIX / `GetProcessMemoryInfo` via `ctypes` on Windows)
- `files_seen`, `files_parsed`, `files_partial`, `files_skipped`, `files_errored`, `coverage`
- `loc`: `total`, `code`, `comment`, `blank`
- `throughput`: `files_per_sec`, `kloc_per_sec`
- `db_size_bytes`
- `environment`: OS, CPU model/count, Python version, `repolens` version, `tree-sitter` version, and pinned grammar package versions.

---

## 8. Phase 2 Extensions: Resolution, Metrics, Caching & Evaluation

Phase 2 builds strictly atop Phase 1 Graph IR without breaking Phase 1 `graph_hash` determinism or mutating historical snapshot records:

1. **ResolutionProvider Pipeline (`src/repolens/resolve/`)**:
   - **Pluggable Providers**: `ResolutionProvider` ABC (`registry.py`) executes ordered providers (`native`, `naive_name`, optional `pycg`) while **conserving Phase-1 `edge_id`s** (`Edge ID` depends only on `src`, `kind`, `call_site`, `target_name`, `ordinal`).
   - **Per-Provider Provenance (`edge_resolutions`)**: Each provider persists its own predictions (`dst`, `status`, `method`, `reason`, `candidate_count`, `candidates_json`, `confidence`). Primary provider (`native` by default) also populates `edges.{dst, status, method, reason, candidate_count, provider}` for fast graph queries.
   - **Native Resolver (`NativeResolutionProvider`)**:
     - Builds `SymbolTable` with deterministic C3 MRO (Python) and DFS linearization + Class Hierarchy Analysis (CHA) across `INHERITS`/`IMPLEMENTS`.
     - Loads `ProjectConfigs` (`tsconfig.json` paths/baseUrl, `package.json` workspaces, `compile_commands.json` `-I` include directories).
     - Runs pure tree-sitter intra-file binding extraction (`bindings.py`) using `bisect_right` byte-span scope lookup to extract import bindings, constructor/annotation/param/return/member types, alias chains, function-pointer markers, callback references, and C/C++ test macro blocks (`TEST`, `TEST_CASE`, `@Test`, pytest/unittest).
     - Resolves `CALLS` deterministically through explicit priority: Dynamic detection -> `super`/self/this MRO -> aliases -> nested/enclosing class/module/imported/package-or-header -> qualified module/class receiver -> inferred receiver + CHA polymorphism -> builtin/external classification -> optional unique global name match.
     - Emits Task E extras (`--emit-extras/--no-emit-extras`): Go structural `IMPLEMENTS` (interface method-set containment), `REFERENCES` (callbacks/decorators/type refs), and static `TESTS` links (`tests_by_call`, `tests_by_import`, `tests_by_name`; never `test -> test`).

2. **Complexity & Function Metrics (`src/repolens/metrics/complexity.py`)**:
   - Evaluates all Tier-1 `FUNCTION` nodes using declarative tree-sitter AST rules (`decision_points.yaml`) excluding nested lambdas/inner functions from enclosing cyclomatic complexity.

3. **Parallelism & Incremental Caching (`--jobs`, `--incremental`)**:
   - `AUTO_PARALLEL_MIN_FILES = 300`: Empirically calibrated on Windows (`D-2-06`): below 300 files, sequential parsing is faster than `ProcessPoolExecutor` spawn overhead; at >=300 files (e.g., `hono`, `picocli`), multi-worker `ProcessPoolExecutor` accelerates parsing and merges `ExtractedFacts` in strict sorted order to guarantee identical `graph_hash`.
   - `ParseCache` (`<out>/cache.db`): Caches pickled `ExtractedFacts` keyed by `(repo_rel_path, content_hash, extractor_name, extractor_version, query_hash)` inside an auxiliary cache database rather than mutating immutable `repolens.db` snapshots.
   - `StageMemorySampler`: Background 50ms RSS poller tracking peak memory per pipeline stage cleanly in addition to process-level peak RSS.

4. **RQ-A Evaluation Harness & Paper Artifacts (`src/repolens/eval/`)**:
   - Strictly separates `dev` (16 repos) and `heldout` (26 repos) via SHA-256 stratified hashing in `corpus.py` with `ml_split = unassigned`.
   - `repolens eval guard` fails CI if any held-out repo appears inside `tests/`.
   - Wraps offline baseline tools (`ripgrep`, `universal-ctags`, raw `tree-sitter tags`, `lizard`, `radon`, Aider-style personalised PageRank, `pycg` in an isolated `.eval_venvs/pycg` Python 3.9 environment) over identical file lists with `psutil` child-tree RSS sampling.
   - Generates stratified blind held-out annotation JSONLs + HTML viewers (`repolens eval sample`) with zero leaked prediction fields, cluster-bootstrap 95% CIs + Cohen's kappa (`repolens eval score`), and full CSV/LaTeX tables + 300 DPI matplotlib figures (`repolens eval report`).

---

## 9. Phase 3 Extensions: Retrieval, Frozen 41-Feature Store, QA & Evaluation Harness

Phase 3 extends RepoLens cleanly atop Schema v3 (`src/repolens/store/migrations.py`) without modifying historical Phase 1–2 snapshots:

1. **Read-Only Edge Views (`src/repolens/store/views.py`)**:
   - Supports `--edge-view` (`native`, `naive_name`, `pycg`, `degrade:<drop>:<seed>:<mode>`, `shuffled:<seed>`, `view:<name>`).
   - `repolens graph shuffle` runs Maslov-Sneppen degree-preserving edge rewiring per `EdgeKind` without introducing self-loops, persisting `shuffled_<view>` + SQLite `VIEW` + `edge_views` row while preserving `edges` immutable.

2. **Retrieval Engine (`src/repolens/retrieve/`)**:
   - Strictly `NodeKind.FUNCTION` universe with `SourceReader`-verified bodies and `<repo>@<commit>:<path>:<qname>:<line>` external IDs.
   - Deterministic code-aware tokenizer (`camelCase`, `snake_case`, acronyms, digits, pure-Python Porter stemmer, explicit `stoplists.json`) locked under `tokenizer_hash`.
   - Offline baselines `B0` (exact/regex), `B1` (flat BM25), `B2` (4-field BM25F cached under `retrieval_cache/`), `B3` (BM25F + 1-hop typed neighbors), `B4` (BM25F + function-graph Personalized PageRank), `B4a` (Aider-style file PPR projected to functions), and optional `B5` (`[dense]` cosine similarity with `local_files_only=True`).
   - Deterministic candidate pool generator (`S=10` union / `K=100` BM25F+B0 + `<=2`-hop expansion capped at `M=300`, SHA-256 `pool_hash`).

3. **Frozen 41-Feature Store (`src/repolens/features/`)**:
   - Extracts `L1–L8`, `C1–C12`, `G1–G14`, and `R1–R7` (raw + per-query min-max normalised) into deterministic CSV/Parquet + `.manifest.json` with zero label/qrel imports (`test_features.py` static leakage check).

4. **Human QA Benchmark & Weak Supervision (`src/repolens/qa/`)**:
   - Enforces frozen O1 (30 benchmark repos, 12 `weak_only`) and O2 (`8` strictly `eval_role=heldout` `TEST` repos + `22` 5-fold stratified `TRAINVAL` repos locked in `bench/splits.json`).
   - Provides blind pooling (`repolens qa pool`), offline HTML annotation packs (`label-pack`), TREC qrel merging (`label-merge`), inter-rater kappa (`agreement`), adjudication (`adjudicate`), `freeze`, cluster-design `power`, and non-test weak supervision (`weak-gen`).

5. **RQ-B Evaluation & Reporting (`src/repolens/eval/retrieval/`)**:
   - Computes O6 graded `NDCG@10`, `MRR` (`rel>=1` & `rel==2`), `Recall@10/20`, `Precision@5`, `judged@10`, cluster-bootstrap 95% CIs, paired Wilcoxon, and Holm-Bonferroni correction across `end_to_end` and `fixed_pool` settings, plus `repolens eval report --phase 3` (`R1–R7`).
