"""Unit tests for O17 evidence bundles, path search, templates, caveats, stats, & 7 languages."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from repolens.cli import app
from repolens.config import IndexConfig
from repolens.evidence import (
    build_evidence_bundle,
    compute_evidence_stats_from_bundles,
    find_evidence_paths,
    load_evidence_templates,
    render_bundle_markdown,
    render_bundle_text,
    validate_evidence_bundle,
)
from repolens.graph.enums import (
    Confidence,
    EdgeKind,
    EdgeStatus,
    NodeKind,
    ParseStatus,
    Tier,
    Visibility,
)
from repolens.graph.ir import (
    EdgeRecord,
    EdgeResolutionRecord,
    FileRecord,
    GraphIR,
    NodeRecord,
    SnapshotRecord,
    SourceLocation,
)
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.store import SQLiteStore

FIXTURE_LANGUAGES = ("python", "javascript", "typescript", "java", "go", "c", "cpp")


def test_evidence_all_7_languages_determinism_and_template_roundtrip(tmp_path: Path) -> None:
    tpls, _ = load_evidence_templates()
    stmt_specs = tpls["statements"]
    all_bundles: list[dict[str, object]] = []

    for lang in FIXTURE_LANGUAGES:
        fix_dir = Path("tests/fixtures") / lang
        out_dir = tmp_path / f"db_{lang}"
        res = index_codebase(
            IndexConfig(target_path=fix_dir, out_dir=out_dir, providers=("native",))
        )
        with SQLiteStore(res.db_path) as store:
            graph = store.load_graph(provider="native")
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=out_dir / "retrieval_cache")
        assert idx.docs, f"No docs indexed for {lang}"
        target_doc = idx.docs[-1]

        b1 = build_evidence_bundle(
            graph,
            idx,
            query_id=f"q_{lang}",
            query_text=target_doc.name,
            system="B2",
            edge_view="native",
            target_doc_id=target_doc.doc_id,
            rank=1,
            score=2.5,
            feature_contributions={"b2_bm25f_score": 1.25, "graph_b4_ppr_score": 0.4},
            learner_name="lr",
        )
        b2 = build_evidence_bundle(
            graph,
            idx,
            query_id=f"q_{lang}",
            query_text=target_doc.name,
            system="B2",
            edge_view="native",
            target_doc_id=target_doc.doc_id,
            rank=1,
            score=2.5,
            feature_contributions={"b2_bm25f_score": 1.25, "graph_b4_ppr_score": 0.4},
            learner_name="lr",
        )
        assert json.dumps(b1, sort_keys=True) == json.dumps(b2, sort_keys=True)
        assert render_bundle_markdown(b1) == render_bundle_markdown(b2)
        assert render_bundle_text(b1) == render_bundle_text(b2)
        validate_evidence_bundle(b1)

        # Body cap <= 40 lines + no OBSERVED label + template exact round-trip
        assert b1["result"]["body_line_count"] <= 40
        for st in b1["statements"]:
            assert st["label"] != "OBSERVED"
            tpl = stmt_specs[st["template_key"]]["template"]
            assert st["text"] == tpl.format(**st["fields"])
        all_bundles.append(b1)

    stats = compute_evidence_stats_from_bundles(all_bundles)
    assert stats["total_bundles"] == len(FIXTURE_LANGUAGES)


def test_evidence_path_tiebreaks_ambiguous_tier2_no_resolved_path_and_partial_warning() -> None:
    snap = SnapshotRecord(
        id="s1",
        input_kind="dir",
        root_name="repo",
        root_path="",
        git_commit="abc",
        file_count_seen=1,
        file_count_parsed=0,
        graph_hash="g123",
        tool_version="0.1.0",
        created_at="2026-01-01T00:00:00Z",
    )
    frec = FileRecord(
        id="f1",
        repo_rel_path="a.cpp",
        language="cpp",
        tier=Tier.TIER_1,
        size_bytes=300,
        content_hash="h1",
        encoding="utf-8",
        loc_total=20,
        loc_code=15,
        loc_comment=3,
        loc_blank=2,
        parse_status=ParseStatus.PARTIAL,
        is_test=False,
    )

    def _fn(nid: str, name: str, sl: int, sb: int, eb: int) -> NodeRecord:
        return NodeRecord(
            id=nid,
            kind=NodeKind.FUNCTION,
            name=name,
            qualified_name=f"a.{name}",
            language="cpp",
            file_id="f1",
            start_line=sl,
            start_col=0,
            end_line=sl + 3,
            end_col=1,
            start_byte=sb,
            end_byte=eb,
            signature=f"void {name}()",
            docstring="",
            visibility=Visibility.PUBLIC,
            is_test=False,
            content_hash="h1",
            tier=Tier.TIER_1,
            extractor_name="cpp",
            extractor_version="1.0",
        )

    nodes = [
        _fn("n_seed", "seed", 1, 0, 50),
        _fn("n_mid1", "mid1", 4, 51, 100),
        _fn("n_mid2", "mid2", 8, 101, 150),
        _fn("n_tgt", "tgt", 12, 151, 200),
        _fn("n_iso", "iso", 16, 201, 260),
    ]
    edges = [
        EdgeRecord(
            "e1",
            "n_seed",
            "n_mid1",
            EdgeKind.CALLS,
            EdgeStatus.RESOLVED,
            "native",
            SourceLocation("f1", 2, 1, 2, 10, 10, 20),
            "mid1",
            (),
            0,
            "local_binding",
            None,
            1,
            "native",
        ),
        EdgeRecord(
            "e2",
            "n_mid1",
            "n_tgt",
            EdgeKind.CALLS,
            EdgeStatus.RESOLVED,
            "native",
            SourceLocation("f1", 5, 1, 5, 10, 60, 70),
            "tgt",
            (),
            0,
            "local_binding",
            None,
            1,
            "native",
        ),
        EdgeRecord(
            "e3",
            "n_seed",
            "n_mid2",
            EdgeKind.CALLS,
            EdgeStatus.RESOLVED,
            "native",
            SourceLocation("f1", 3, 1, 3, 10, 22, 30),
            "mid2",
            (),
            0,
            "global_unique_name",
            None,
            1,
            "native",
        ),
        EdgeRecord(
            "e4",
            "n_mid2",
            "n_tgt",
            EdgeKind.CALLS,
            EdgeStatus.RESOLVED,
            "native",
            SourceLocation("f1", 9, 1, 9, 10, 110, 120),
            "tgt",
            (),
            0,
            "global_unique_name",
            None,
            1,
            "native",
        ),
        EdgeRecord(
            "e_cyc",
            "n_mid1",
            "n_seed",
            EdgeKind.CALLS,
            EdgeStatus.RESOLVED,
            "native",
            SourceLocation("f1", 6, 1, 6, 10, 71, 80),
            "seed",
            (),
            0,
            "local_binding",
            None,
            1,
            "native",
        ),
        EdgeRecord(
            "e_amb",
            "n_seed",
            None,
            EdgeKind.CALLS,
            EdgeStatus.AMBIGUOUS,
            "native",
            SourceLocation("f1", 2, 2, 2, 10, 31, 40),
            "iso",
            ("n_iso", "n_mid2"),
            0,
            "global_unique_name",
            None,
            2,
            "native",
        ),
    ]
    resols = [
        EdgeResolutionRecord(
            "s1",
            "e1",
            "native",
            "n_mid1",
            EdgeStatus.RESOLVED,
            "local_binding",
            None,
            1,
            ("n_mid1",),
            {},
            Confidence.HIGH,
        ),
        EdgeResolutionRecord(
            "s1",
            "e2",
            "native",
            "n_tgt",
            EdgeStatus.RESOLVED,
            "local_binding",
            None,
            1,
            ("n_tgt",),
            {},
            Confidence.HIGH,
        ),
        EdgeResolutionRecord(
            "s1",
            "e3",
            "native",
            "n_mid2",
            EdgeStatus.RESOLVED,
            "global_unique_name",
            None,
            1,
            ("n_mid2",),
            {},
            Confidence.LOW,
        ),
        EdgeResolutionRecord(
            "s1",
            "e4",
            "native",
            "n_tgt",
            EdgeStatus.RESOLVED,
            "global_unique_name",
            None,
            1,
            ("n_tgt",),
            {},
            Confidence.LOW,
        ),
        EdgeResolutionRecord(
            "s1",
            "e_cyc",
            "native",
            "n_seed",
            EdgeStatus.RESOLVED,
            "local_binding",
            None,
            1,
            ("n_seed",),
            {},
            Confidence.HIGH,
        ),
        EdgeResolutionRecord(
            "s1",
            "e_amb",
            "native",
            None,
            EdgeStatus.AMBIGUOUS,
            "global_unique_name",
            None,
            2,
            ("n_iso", "n_mid2"),
            {},
            Confidence.LOW,
        ),
    ]
    graph = GraphIR(
        snapshot=snap,
        files=[frec],
        nodes=nodes,
        edges=edges,
        diagnostics=[],
        edge_resolutions=resols,
        function_metrics=[],
    )
    idx = RetrievalIndex.build(graph)

    # Tier 1 tie-break: HIGH+HIGH path (e1 -> e2) beats LOW+LOW (e3 -> e4)
    p1 = find_evidence_paths(graph, seed_node_ids=["n_seed"], target_node_id="n_tgt")
    assert p1["path_tier"] == "resolved"
    assert [st.edge.id for st in p1["selected_path"]] == ["e1", "e2"]
    assert len(p1["alternative_paths"]) >= 1
    assert ["e3", "e4"] in [[st.edge.id for st in ap] for ap in p1["alternative_paths"]]

    # Tier 2 fallback: ambiguous edge e_amb -> never phrased as EXTRACTED_FACT or unqualified 'calls'
    b_iso = build_evidence_bundle(
        graph,
        idx,
        query_id="q_amb",
        query_text="iso",
        system="B2",
        edge_view="native",
        target_doc_id=idx.docs[idx.doc_idx_by_node["n_iso"]].doc_id,
        rank=1,
        score=1.0,
        b2_seeds_override=[(idx.docs[idx.doc_idx_by_node["n_seed"]].doc_id, 2.0)],
    )
    assert b_iso["path_tier"] == "possible"
    assert any(st["template_key"] == "call_ambiguous" for st in b_iso["statements"])
    for st in b_iso["statements"]:
        if st["template_key"] == "call_ambiguous":
            assert st["label"] == "STATIC_INFERENCE"
            assert "calls" not in st["text"].lower()
            assert "ambiguous" in st["text"].lower()
    assert any("PARTIAL_PARSE WARNING" in c for c in b_iso["caveats"])
    assert any("C++ macros" in c for c in b_iso["caveats"])

    # NO_RESOLVED_PATH when no edge connects
    graph_no = GraphIR(
        snapshot=snap, files=[frec], nodes=nodes, edges=[], diagnostics=[], function_metrics=[]
    )
    idx_no = RetrievalIndex.build(graph_no)
    b_none = build_evidence_bundle(
        graph_no,
        idx_no,
        query_id="q_no",
        query_text="iso",
        system="B2",
        edge_view="native",
        target_doc_id=idx_no.docs[idx_no.doc_idx_by_node["n_iso"]].doc_id,
        rank=1,
        score=1.0,
    )
    assert b_none["path_tier"] == "none"
    assert b_none["no_resolved_path"] is True
    assert any("NO_RESOLVED_PATH" in st["text"] for st in b_none["statements"])


def test_evidence_cli_and_retrieve_flag(tmp_path: Path) -> None:
    fix = Path("tests/fixtures/python").resolve()
    out_db = tmp_path / "db"
    index_codebase(IndexConfig(target_path=fix, out_dir=out_db, providers=("native",)))
    runner = CliRunner()
    res = runner.invoke(
        app,
        [
            "retrieve",
            "query",
            "--db",
            str(out_db / "repolens.db"),
            "--query",
            "greet",
            "--system",
            "B2",
            "--top-k",
            "2",
            "--evidence",
            "md",
        ],
    )
    assert res.exit_code == 0
    assert "EXTRACTED_FACT" in res.stdout
    res_j = runner.invoke(
        app,
        [
            "evidence",
            "bundle",
            "--db",
            str(out_db / "repolens.db"),
            "--query",
            "greet",
            "--format",
            "json",
        ],
    )
    assert res_j.exit_code == 0
    validate_evidence_bundle(json.loads(res_j.stdout))
