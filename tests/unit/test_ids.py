"""Unit tests for deterministic Graph IR IDs and graph hashing."""

from repolens.graph import (
    EdgeKind,
    EdgeRecord,
    EdgeStatus,
    NodeKind,
    NodeRecord,
    SourceLocation,
    Tier,
    Visibility,
    compute_graph_hash,
    make_edge_id,
    make_external_node_id,
    make_file_id,
    make_node_id,
    make_snapshot_id,
)


def _sample_node(node_id: str, name: str = "foo") -> NodeRecord:
    return NodeRecord(
        id=node_id,
        kind=NodeKind.FUNCTION,
        name=name,
        qualified_name=f"mod.{name}",
        language="python",
        file_id=make_file_id("mod.py"),
        start_line=1,
        start_col=0,
        end_line=2,
        end_col=10,
        start_byte=0,
        end_byte=20,
        signature=f"def {name}()",
        docstring=None,
        visibility=Visibility.PUBLIC,
        is_test=False,
        content_hash=None,
        tier=Tier.TIER_1,
        extractor_name="python",
        extractor_version="0.1.0",
        ordinal=0,
    )


def test_node_id_is_deterministic_and_ordinal_sensitive() -> None:
    id1 = make_node_id("src/a.py", NodeKind.FUNCTION, "a.foo", ordinal=0)
    id2 = make_node_id("src/a.py", NodeKind.FUNCTION, "a.foo", ordinal=0)
    id3 = make_node_id("src/a.py", NodeKind.FUNCTION, "a.foo", ordinal=1)
    assert id1 == id2
    assert id1 != id3
    assert len(id1) == 32


def test_edge_id_excludes_dst_status_and_provenance() -> None:
    file_id = make_file_id("src/a.py")
    src = make_node_id("src/a.py", NodeKind.FUNCTION, "a.caller")
    e1 = make_edge_id(src, EdgeKind.CALLS, file_id, 10, 4, "callee", ordinal=0)
    # Same call site, regardless of future dst/status/provenance changes, yields identical ID.
    e2 = make_edge_id(src, EdgeKind.CALLS, file_id, 10, 4, "callee", ordinal=0)
    e3 = make_edge_id(src, EdgeKind.CALLS, file_id, 10, 4, "callee", ordinal=1)
    assert e1 == e2
    assert e1 != e3


def test_external_node_id_deduplicates() -> None:
    assert make_external_node_id("python", "requests") == make_external_node_id(
        "python", "requests"
    )
    assert make_external_node_id("python", "requests") != make_external_node_id("go", "requests")


def test_graph_hash_is_order_independent() -> None:
    n1 = _sample_node(make_node_id("a.py", NodeKind.FUNCTION, "a.f1"), "f1")
    n2 = _sample_node(make_node_id("a.py", NodeKind.FUNCTION, "a.f2"), "f2")
    file_id = make_file_id("a.py")
    loc = SourceLocation(file_id, 1, 0, 1, 4, 0, 4)
    e1 = EdgeRecord(
        id=make_edge_id(n1.id, EdgeKind.CALLS, file_id, 1, 0, "f2"),
        src=n1.id,
        dst=None,
        kind=EdgeKind.CALLS,
        status=EdgeStatus.UNRESOLVED,
        provenance="python@0.1.0",
        call_site=loc,
        target_name="f2",
    )
    h1 = compute_graph_hash([n1, n2], [e1])
    h2 = compute_graph_hash([n2, n1], [e1])
    assert h1 == h2
    assert len(h1) == 64


def test_snapshot_id_deterministic() -> None:
    s1 = make_snapshot_id("directory", "proj", None, "abc123")
    s2 = make_snapshot_id("directory", "proj", None, "abc123")
    s3 = make_snapshot_id("git_repo", "proj", "deadbeef", "abc123")
    assert s1 == s2
    assert s1 != s3
