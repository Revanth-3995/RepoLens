# Performance observations

The existing 100 KLOC synthetic Ask test builds 200 files with 120 functions
each and uses the existing 300 ms p95 budget. The initial full run measured
478.04 ms. An isolated rerun measured 427.99 ms. Profiling identified graph-wide
sorting, symbol scans and unbounded fuzzy comparisons. The implementation now
filters before sorting, uses bounded top-k selection and limits fuzzy suggestions.

The independent focused rerun measured 143.79 ms p95 and passed the unchanged
budget. This is one machine and a synthetic workload. It does not measure browser
rendering, indexing time or every query distribution. The benchmark records
separate direct and ASGI timings on five repositories.

Run `pytest tests/integration/test_ui_scale.py::test_ui_ask_latency_budget_on_100kloc_project`
in an isolated environment with the project test dependencies installed.
