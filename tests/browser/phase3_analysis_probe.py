"""Measure read-only analysis on the isolated Typer index."""
import json
import time
from pathlib import Path

from repolens.learn.architecture import infer_layers
from repolens.learn.rules.engine import analyze_findings
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj
from repolens.store.sqlite_store import SQLiteStore

with SQLiteStore(Path(".p3large/repolens.db")) as store:
    graph = store.load_graph()
results = {}
start = time.perf_counter()
index = RetrievalIndex.build(graph)
results["index_build_seconds"] = round(time.perf_counter() - start, 3)
start = time.perf_counter()
hits = index.score_b2_bm25f("command option validation")
results["search_seconds"] = round(time.perf_counter() - start, 3)
results["search_candidates"] = len(hits)
start = time.perf_counter()
adj = FunctionGraphAdj.build(graph, index)
results["graph_seconds"] = round(time.perf_counter() - start, 3)
results["graph_documents"] = len(adj.out_neighbors)
start = time.perf_counter()
layers = infer_layers(graph)
results["layers_seconds"] = round(time.perf_counter() - start, 3)
results["layers"] = len(layers["layers"])
start = time.perf_counter()
findings = analyze_findings(graph)
results["findings_seconds"] = round(time.perf_counter() - start, 3)
results["findings"] = len(findings["findings"])
print(json.dumps(results, indent=2))
