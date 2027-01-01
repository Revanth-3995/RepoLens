"""Read-only source indexing probe for a realistic repository."""
import json
import time
from pathlib import Path

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.store.sqlite_store import SQLiteStore

root = Path("corpus/repos/typer").resolve()
out = Path(".p3large").resolve()
start = time.perf_counter()
result = index_codebase(IndexConfig(target_path=root, out_dir=out, providers=("native",), jobs=1))
elapsed = time.perf_counter() - start
with SQLiteStore(result.db_path) as store:
    graph = store.load_graph()
    print(json.dumps({"repository": "typer", "index_seconds": round(elapsed, 2),
                      "files": len(graph.files), "nodes": len(graph.nodes),
                      "edges": len(graph.edges)}, indent=2))
