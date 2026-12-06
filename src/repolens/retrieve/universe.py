"""Task A1 retrieval universe builder: strictly function-like nodes with SourceReader bodies."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from repolens.graph.enums import NodeKind
from repolens.graph.ids import hash_bytes
from repolens.graph.ir import FileRecord, GraphIR, NodeRecord
from repolens.ingest.source_reader import SourceReader


@dataclass(frozen=True, slots=True)
class RetrievalDoc:
    """One retrievable function-like document inside a repository snapshot."""

    doc_id: str  # <repo>@<commit>:<repo_rel_path>:<qualified_name>:<start_line>
    node_id: str  # Internal GraphIR NodeRecord.id
    repo_name: str
    commit: str
    repo_rel_path: str
    qualified_name: str
    name: str
    language: str
    raw_kind: str
    start_line: int
    end_line: int
    signature: str
    docstring: str
    body: str
    is_test: bool

    @property
    def identifier_text(self) -> str:
        parts = [self.name, self.qualified_name]
        if self.signature:
            parts.append(self.signature)
        return " ".join(parts)

    @property
    def flat_text(self) -> str:
        return "\n".join(
            p for p in (self.repo_rel_path, self.identifier_text, self.docstring, self.body) if p
        )


def make_external_doc_id(
    repo_name: str,
    commit: str | None,
    repo_rel_path: str,
    qualified_name: str,
    start_line: int,
) -> str:
    """Format canonical external document ID cleanly for TREC/qrel/feature portability."""
    c = (commit or "nogit")[:12]
    return f"{repo_name}@{c}:{repo_rel_path}:{qualified_name}:{start_line}"


def build_retrieval_universe(
    graph: GraphIR,
    *,
    repo_name: str | None = None,
    max_body_chars: int = 32768,
) -> list[RetrievalDoc]:
    """Construct the ordered list of function-like documents for a GraphIR snapshot."""
    rname = repo_name or graph.snapshot.root_name
    commit = graph.snapshot.git_commit or "nogit"
    files_by_id: dict[str, FileRecord] = {f.id: f for f in graph.files}
    root_path = Path(graph.snapshot.root_path)
    file_bytes_cache: dict[str, bytes] = {}

    func_nodes: list[NodeRecord] = sorted(
        (n for n in graph.nodes if n.kind == NodeKind.FUNCTION),
        key=lambda n: n.id,
    )

    docs: list[RetrievalDoc] = []
    for n in func_nodes:
        frec = files_by_id.get(n.file_id or "")
        rel_path = frec.repo_rel_path if frec is not None else "<unknown>"
        start_line = int(n.start_line or 1)
        end_line = int(n.end_line or start_line)
        body = ""
        if (
            root_path.exists()
            and frec is not None
            and n.start_byte is not None
            and n.end_byte is not None
            and n.end_byte > n.start_byte
        ):
            raw = file_bytes_cache.get(frec.id)
            if raw is None:
                fp = SourceReader.resolve_file_path(graph.snapshot, frec)
                if fp.is_file():
                    raw_disk = fp.read_bytes()
                    raw = raw_disk if hash_bytes(raw_disk) == frec.content_hash else b""
                else:
                    raw = b""
                file_bytes_cache[frec.id] = raw
            if raw and int(n.end_byte) <= len(raw):
                slice_bytes = raw[int(n.start_byte) : int(n.end_byte)]
                enc = "utf-8" if frec.encoding == "utf-8-replace" else (frec.encoding or "utf-8")
                body = slice_bytes.decode(enc, errors="replace")
                if len(body) > max_body_chars:
                    body = body[:max_body_chars]

        docs.append(
            RetrievalDoc(
                doc_id=make_external_doc_id(rname, commit, rel_path, n.qualified_name, start_line),
                node_id=n.id,
                repo_name=rname,
                commit=commit,
                repo_rel_path=rel_path,
                qualified_name=n.qualified_name,
                name=n.name,
                language=n.language,
                raw_kind=n.raw_kind or "function",
                start_line=start_line,
                end_line=end_line,
                signature=n.signature or "",
                docstring=n.docstring or "",
                body=body,
                is_test=bool(n.is_test),
            )
        )
    return docs
