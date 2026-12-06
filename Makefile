.PHONY: sync test lint typecheck check clean paper repro-small all-checks

sync:
	uv sync --extra dev --extra eval --extra rank --extra ui

test:
	uv run --no-sync pytest

lint:
	uv run --no-sync ruff check src tests corpus

typecheck:
	uv run --no-sync mypy src

check: lint typecheck test

paper:
	uv run --no-sync repolens paper numbers
	uv run --no-sync repolens paper check

repro-small:
	uv run --no-sync repolens doctor
	uv run --no-sync repolens version --verbose
	uv run --no-sync pytest tests/unit/test_evidence.py tests/unit/test_audit.py tests/unit/test_comprehend.py tests/unit/test_ui.py tests/unit/test_paper.py tests/unit/test_release.py -k "not slow"

all-checks:
	uv run --no-sync ruff check src tests corpus
	uv run --no-sync mypy src
	uv run --no-sync repolens doctor
	uv run --no-sync repolens eval guard
	uv run --no-sync repolens qa verify-splits
	uv run --no-sync repolens exp check-preconditions
	uv run --no-sync repolens paper numbers
	uv run --no-sync repolens paper check
	uv run --no-sync pytest

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache dist build .repolens .repolens_demo
