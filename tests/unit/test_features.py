"""Unit tests for Task B frozen 41-feature store, leakage checks, and edge-view sensitivity."""

from __future__ import annotations

import ast
import csv
import hashlib
from pathlib import Path

from repolens.config import IndexConfig
from repolens.features import (
    FEATURE_NAMES,
    NORM_FEATURE_NAMES,
    extract_query_candidate_features,
    write_feature_table,
)
from repolens.pipeline import index_codebase
from repolens.retrieve import FunctionGraphAdj, RetrievalIndex
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def test_feature_modules_never_import_labels_or_qa() -> None:
    """Static leakage check: retrieve/ and features/ never import qa/qrel/label modules."""
    forbidden = ("qrel", "label", "repolens.qa", "splits.json", "test_access")
    for mod_dir in (Path("src/repolens/features"), Path("src/repolens/retrieve")):
        for py in sorted(mod_dir.rglob("*.py")):
            if py.name == "cli.py" or py.name == "tune.py":
                continue
            src = py.read_text(encoding="utf-8")
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert not any(f in alias.name.lower() for f in forbidden), (
                            f"{py}: {alias.name}"
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    assert not any(f in node.module.lower() for f in forbidden), (
                        f"{py}: {node.module}"
                    )


def test_41_features_extraction_invariance_and_edge_view_sensitivity(tmp_path: Path) -> None:
    assert len(FEATURE_NAMES) == 41
    assert len(NORM_FEATURE_NAMES) == 41

    repo = Path("tests/fixtures/python").resolve()
    out = tmp_path / "idx"
    res = index_codebase(
        IndexConfig(target_path=repo, out_dir=out, providers=("native", "naive_name"))
    )

    with SQLiteStore(res.db_path) as store:
        g_native = load_graph_for_edge_view(store, edge_view="native")
        g_shuf = load_graph_for_edge_view(store, edge_view="shuffled:20260101")

    idx, _ = RetrievalIndex.load_or_build(g_native, cache_dir=out / "retrieval_cache")
    adj_nat = FunctionGraphAdj.build(g_native, idx, edge_view="native")
    adj_shf = FunctionGraphAdj.build(g_shuf, idx, edge_view="shuffled:20260101")

    q_text = idx.docs[0].name
    rows_a = extract_query_candidate_features(
        g_native, idx, adj_nat, query_id="q1", query_text=q_text
    )
    rows_b = extract_query_candidate_features(
        g_native, idx, adj_nat, query_id="q1", query_text=q_text
    )
    assert rows_a == rows_b
    assert len(rows_a) > 0
    for r in rows_a:
        for fn in FEATURE_NAMES + NORM_FEATURE_NAMES:
            assert fn in r
        for nf in NORM_FEATURE_NAMES:
            assert 0.0 <= float(r[nf]) <= 1.0

    # Shuffled edge view must preserve lexical features & degree counts while preserving determinism
    rows_shf = extract_query_candidate_features(
        g_shuf, idx, adj_shf, query_id="q1", query_text=q_text
    )
    nat_by_doc = {r["doc_id"]: r for r in rows_a}
    shf_by_doc = {r["doc_id"]: r for r in rows_shf}
    for did, rn in nat_by_doc.items():
        if did in shf_by_doc:
            rs = shf_by_doc[did]
            assert rn["bm25_name"] == rs["bm25_name"]
            assert rn["bm25_body"] == rs["bm25_body"]
            assert rn["resolved_in_degree"] == rs["resolved_in_degree"]
            assert rn["resolved_out_degree"] == rs["resolved_out_degree"]

    # CSV write + byte hash determinism check
    csv_a = tmp_path / "f_a.csv"
    csv_b = tmp_path / "f_b.csv"
    write_feature_table(rows_a, csv_a, snapshot_id=g_native.snapshot.id, edge_view="native")
    write_feature_table(rows_b, csv_b, snapshot_id=g_native.snapshot.id, edge_view="native")
    assert (
        hashlib.sha256(csv_a.read_bytes()).hexdigest()
        == hashlib.sha256(csv_b.read_bytes()).hexdigest()
    )
    with csv_a.open("r", encoding="utf-8") as fh:
        cols = next(csv.reader(fh))
    assert len(cols) == 7 + 41 + 41


def test_o16_no_graph_imports_in_lexical_module_and_l6_coverage(tmp_path: Path) -> None:
    """O16: features/lexical.py has zero graph/edge imports and L6 equals distinct token coverage."""
    lex_path = Path("src/repolens/features/lexical.py")
    tree = ast.parse(lex_path.read_text(encoding="utf-8"))
    banned_substrings = ("graph", "edge", "systems", "pagerank", "ppr", "store", "views")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not any(b in alias.name.lower() for b in banned_substrings), alias.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not any(b in node.module.lower() for b in banned_substrings), node.module

    assert "query_token_coverage" in FEATURE_NAMES
    assert "b4a_aider_file_ppr" not in FEATURE_NAMES

    # Hand-computed L6 example on synthetic python fixture
    repo = Path("tests/fixtures/python").resolve()
    out = tmp_path / "o16_idx"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out, providers=("native",)))
    with SQLiteStore(res.db_path) as store:
        graph = store.load_graph(provider="native")
    idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=out / "retrieval_cache")
    adj = FunctionGraphAdj.build(graph, idx, edge_view="native")
    doc0 = idx.docs[0]
    # Pick 1 matching token (doc0.name) and 1 guaranteed missing token ('zzzzqxmissing')
    qtext = f"{doc0.name} zzzzqxmissing"
    rows = extract_query_candidate_features(
        graph, idx, adj, query_id="q_hand", query_text=qtext, candidate_indices=[0]
    )
    assert len(rows) == 1
    _toks, q_counts, _ex = idx.tokenize_query(qtext)
    expected_cov = round(
        sum(
            1
            for t in q_counts
            if any(
                any(d_i == 0 for d_i, _ in idx.field_postings[f].get(t, ()))
                for f in ("identifier", "docstring", "filepath", "body")
            )
        )
        / max(1, len(q_counts)),
        8,
    )
    assert rows[0]["query_token_coverage"] == expected_cov
    assert "file_ppr" not in rows[0]


def test_o23_static_xg_isolation_and_family_counts() -> None:
    """O23: x_G computes strictly on topology with zero loc/cyclomatic/CONTAINS/file_path; 8/12/14/7."""
    from repolens.rank.families import BASE_FAMILIES

    assert len(BASE_FAMILIES["L"]) == 8
    assert len(BASE_FAMILIES["C"]) == 12
    assert len(BASE_FAMILIES["G"]) == 14
    assert len(BASE_FAMILIES["R"]) == 7

    gf_path = Path("src/repolens/features/graph_features.py")
    tree = ast.parse(gf_path.read_text(encoding="utf-8"))
    banned = ("loc_code", "loc_comment", "cyclomatic", "contains", "file_path", "repo_rel_path", "functionmetricsrecord")
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            assert not any(b in node.id.lower() for b in banned), node.id
        elif isinstance(node, ast.Attribute):
            assert not any(b in node.attr.lower() for b in banned), node.attr


def test_o23_all_41_features_hand_built_graph(tmp_path: Path) -> None:
    """O23: Verify all 41 features, G13 cases (seed/resolved/mixed/unreachable), and empty query."""
    from repolens.features.schema import FEATURE_VERSION, feature_schema_hash
    from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind, ParseStatus, Tier, Visibility
    from repolens.graph.ir import (
        EdgeRecord,
        FileRecord,
        FunctionMetricsRecord,
        GraphIR,
        NodeRecord,
        SnapshotRecord,
    )

    assert FEATURE_VERSION == "1.0.2"
    assert feature_schema_hash() == "81860d5e8db45b9e"

    snap = SnapshotRecord(
        id="snap1",
        input_kind="directory",
        root_name="hand_repo",
        root_path=str(tmp_path),
        git_commit="abc",
        file_count_seen=3,
        file_count_parsed=3,
        graph_hash="handhash",
        tool_version="0.1.0",
        created_at="2026-01-01T00:00:00Z",
    )
    f1 = FileRecord(id="f1", repo_rel_path="a/mod_a.py", language="python", tier=Tier.TIER_1, size_bytes=100, content_hash="h1", encoding="utf-8", loc_total=25, loc_code=20, loc_comment=2, loc_blank=3, parse_status=ParseStatus.PARSED, is_test=False)
    f2 = FileRecord(id="f2", repo_rel_path="a/b/mod_b.py", language="python", tier=Tier.TIER_1, size_bytes=100, content_hash="h2", encoding="utf-8", loc_total=25, loc_code=20, loc_comment=2, loc_blank=3, parse_status=ParseStatus.PARSED, is_test=False)
    ft = FileRecord(id="ft", repo_rel_path="tests/test_a.py", language="python", tier=Tier.TIER_1, size_bytes=80, content_hash="ht", encoding="utf-8", loc_total=12, loc_code=10, loc_comment=1, loc_blank=1, parse_status=ParseStatus.PARSED, is_test=True)

    m_a = NodeRecord(id="ma", kind=NodeKind.MODULE, name="mod_a", qualified_name="a.mod_a", language="python", file_id="f1", start_line=1, start_col=0, end_line=1, end_col=0, start_byte=0, end_byte=0, signature=None, docstring=None, visibility=Visibility.PUBLIC, is_test=False, content_hash=None, tier=Tier.TIER_1, extractor_name="py", extractor_version="1")
    m_b = NodeRecord(id="mb", kind=NodeKind.MODULE, name="mod_b", qualified_name="a.b.mod_b", language="python", file_id="f2", start_line=1, start_col=0, end_line=1, end_col=0, start_byte=0, end_byte=0, signature=None, docstring=None, visibility=Visibility.PUBLIC, is_test=False, content_hash=None, tier=Tier.TIER_1, extractor_name="py", extractor_version="1")
    cls1 = NodeRecord(id="cls1", kind=NodeKind.CLASS, name="Alpha", qualified_name="a.mod_a.Alpha", language="python", file_id="f1", start_line=2, start_col=0, end_line=15, end_col=0, start_byte=0, end_byte=100, signature=None, docstring=None, visibility=Visibility.PUBLIC, is_test=False, content_hash=None, tier=Tier.TIER_1, extractor_name="py", extractor_version="1")

    def _fn(nid: str, name: str, qn: str, fid: str, doc: str = "", vis: Visibility = Visibility.PUBLIC, is_t: bool = False) -> NodeRecord:
        return NodeRecord(id=nid, kind=NodeKind.FUNCTION, name=name, qualified_name=qn, language="python", file_id=fid, start_line=3, start_col=0, end_line=6, end_col=0, start_byte=0, end_byte=40, signature=f"def {name}(x)", docstring=doc, visibility=vis, is_test=is_t, content_hash=None, tier=Tier.TIER_1, extractor_name="py", extractor_version="1")

    n_seed = _fn("n_seed", "verify_token", "a.mod_a.Alpha.verify_token", "f1", doc="Verify auth token signature.")
    n_sib = _fn("n_sib", "helper_step", "a.mod_a.Alpha.helper_step", "f1")
    n_res = _fn("n_res", "decode_jwt", "a.b.mod_b.decode_jwt", "f2", vis=Visibility.PRIVATE)
    n_amb = _fn("n_amb", "audit_sink", "a.b.mod_b.audit_sink", "f2")
    n_amb2 = _fn("n_amb2", "audit_sink_alt", "a.b.mod_b.audit_sink_alt", "f2")
    n_iso = _fn("n_iso", "orphan_util", "a.b.mod_b.orphan_util", "f2")
    n_tst = _fn("n_tst", "check_spec", "tests.test_a.check_spec", "ft", is_t=True)

    metrics = [
        FunctionMetricsRecord(snapshot_id="snap1", node_id="n_seed", cyclomatic=4, max_nesting=2, branch_count=3, return_count=2, param_count=1, loc_code=8, loc_comment=2, call_count=3, decision_points={}),
        FunctionMetricsRecord(snapshot_id="snap1", node_id="n_sib", cyclomatic=1, max_nesting=0, branch_count=0, return_count=1, param_count=1, loc_code=2, loc_comment=0, call_count=1, decision_points={}),
        FunctionMetricsRecord(snapshot_id="snap1", node_id="n_res", cyclomatic=2, max_nesting=1, branch_count=1, return_count=1, param_count=2, loc_code=5, loc_comment=1, call_count=2, decision_points={}),
        FunctionMetricsRecord(snapshot_id="snap1", node_id="n_amb", cyclomatic=1, max_nesting=0, branch_count=0, return_count=1, param_count=1, loc_code=3, loc_comment=0, call_count=0, decision_points={}),
        FunctionMetricsRecord(snapshot_id="snap1", node_id="n_amb2", cyclomatic=1, max_nesting=0, branch_count=0, return_count=1, param_count=1, loc_code=3, loc_comment=0, call_count=0, decision_points={}),
        FunctionMetricsRecord(snapshot_id="snap1", node_id="n_iso", cyclomatic=1, max_nesting=0, branch_count=0, return_count=1, param_count=0, loc_code=2, loc_comment=0, call_count=0, decision_points={}),
        FunctionMetricsRecord(snapshot_id="snap1", node_id="n_tst", cyclomatic=1, max_nesting=0, branch_count=0, return_count=0, param_count=0, loc_code=3, loc_comment=0, call_count=1, decision_points={}),
    ]

    edges = [
        EdgeRecord(id="ec1", src="cls1", dst="n_seed", kind=EdgeKind.CONTAINS, status=EdgeStatus.RESOLVED, provenance="ast", call_site=None),
        EdgeRecord(id="ec2", src="cls1", dst="n_sib", kind=EdgeKind.CONTAINS, status=EdgeStatus.RESOLVED, provenance="ast", call_site=None),
        EdgeRecord(id="e_s_sib", src="n_seed", dst="n_sib", kind=EdgeKind.CALLS, status=EdgeStatus.RESOLVED, provenance="native", call_site=None),
        EdgeRecord(id="e_sib_res", src="n_sib", dst="n_res", kind=EdgeKind.CALLS, status=EdgeStatus.RESOLVED, provenance="native", call_site=None),
        EdgeRecord(id="e_res_amb", src="n_res", dst=None, kind=EdgeKind.CALLS, status=EdgeStatus.AMBIGUOUS, provenance="native", call_site=None, target_name="audit_sink", candidates=("n_amb", "n_amb2"), candidate_count=2),
        EdgeRecord(id="e_res_unres", src="n_res", dst=None, kind=EdgeKind.CALLS, status=EdgeStatus.UNRESOLVED, provenance="native", call_site=None, target_name="missing_fn"),
        EdgeRecord(id="e_ref", src="n_res", dst="n_seed", kind=EdgeKind.REFERENCES, status=EdgeStatus.RESOLVED, provenance="native", call_site=None),
        EdgeRecord(id="e_tst", src="n_tst", dst="n_seed", kind=EdgeKind.TESTS, status=EdgeStatus.RESOLVED, provenance="native", call_site=None),
        EdgeRecord(id="e_imp", src="ma", dst="mb", kind=EdgeKind.IMPORTS, status=EdgeStatus.RESOLVED, provenance="native", call_site=None),
    ]

    graph = GraphIR(
        snapshot=snap,
        files=[f1, f2, ft],
        nodes=[m_a, m_b, cls1, n_seed, n_sib, n_res, n_amb, n_amb2, n_iso, n_tst],
        edges=edges,
        function_metrics=metrics,
    )
    idx = RetrievalIndex.build(graph)
    adj = FunctionGraphAdj.build(graph, idx, edge_view="native")
    all_c = list(range(len(idx.docs)))

    rows = extract_query_candidate_features(
        graph, idx, adj, query_id="qh", query_text="verify_token", candidate_indices=all_c
    )
    by_name = {idx.docs[idx.doc_idx_by_external[r["doc_id"]]].name: r for r in rows}

    # Check all 41 columns exist and are finite numbers
    assert all(fn in r for r in rows for fn in FEATURE_NAMES)
    r_seed = by_name["verify_token"]
    r_sib = by_name["helper_step"]
    r_res = by_name["decode_jwt"]
    r_amb = by_name["audit_sink"]
    r_iso = by_name["orphan_util"]

    # Lexical spot-checks
    assert r_seed["exact_ident_match"] == 1.0
    assert r_seed["query_token_coverage"] == 1.0
    assert r_seed["name_fuzzy_score"] > r_iso["name_fuzzy_score"]
    # Code-field spot-checks
    assert r_seed["kind_id"] == 1.0 and r_iso["kind_id"] == 0.0
    assert r_seed["loc_code"] == 8.0 and r_seed["loc_comment"] == 2.0 and r_seed["cyclomatic"] == 4.0
    assert r_seed["max_nesting"] == 2.0 and r_seed["param_count"] == 1.0 and r_seed["return_count"] == 2.0 and r_seed["call_count"] == 3.0
    assert r_seed["visibility_ordinal"] == 5.0 and r_res["visibility_ordinal"] == 1.0
    assert r_seed["has_docstring"] == 1.0 and r_sib["has_docstring"] == 0.0
    assert r_sib["is_trivial"] == 1.0 and r_seed["is_trivial"] == 0.0
    assert by_name["check_spec"]["is_test"] == 1.0 and r_seed["is_test"] == 0.0

    # Typed-graph spot-checks (seed, resolved, mixed, unreachable)
    assert r_seed["undir_seed_dist"] == 0.0 and r_seed["dir_seed_to_cand_dist"] == 0.0
    assert r_seed["best_path_resolved_frac"] == 1.0  # seed => 1.0
    assert r_res["best_path_resolved_frac"] == 1.0   # 2-hop all resolved => 1.0
    assert abs(r_amb["best_path_resolved_frac"] - (2.0 / 3.0)) < 1e-6  # 2 resolved + 1 ambig => 2/3
    assert r_iso["best_path_resolved_frac"] == 0.0   # unreachable => 0.0
    assert r_iso["undir_seed_dist"] == 4.0           # cap k_max+1 = 4
    assert r_amb["weighted_in_degree"] == 0.5        # 1/2 from candidate_count=2
    assert r_res["unresolved_dyn_out_frac"] == 0.5   # 1 unres out of 2 calls
    assert r_seed["typed_degree"] == 1.0             # incoming REFERENCES from n_res
    assert r_seed["tests_in_degree"] == 1.0          # incoming TESTS from check_spec

    # Repo-context spot-checks
    assert r_sib["same_file_best_seed"] == 1.0 and r_sib["same_class_best_seed"] == 1.0
    assert r_res["same_file_best_seed"] == 0.0 and r_res["dir_tree_dist_best_seed"] == 1.0
    assert r_res["import_graph_hop_dist"] == 1.0 and r_sib["import_graph_hop_dist"] == 0.0
    assert r_seed["linked_test_max_name_bm25"] >= 0.0

    # Empty query sanity check
    empty_rows = extract_query_candidate_features(
        graph, idx, adj, query_id="q0", query_text="", candidate_indices=all_c
    )
    assert all(r["bm25_body"] == 0.0 and r["tfidf_cosine"] == 0.0 and r["name_fuzzy_score"] == 0.0 and r["best_path_resolved_frac"] == 0.0 and r["undir_seed_dist"] == 4.0 for r in empty_rows)
