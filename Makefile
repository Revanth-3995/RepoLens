.PHONY: sync test lint typecheck check clean

sync:
	uv sync --extra dev

test:
	uv run --no-sync pytest

lint:
	uv run --no-sync ruff check src tests corpus

typecheck:
	uv run --no-sync mypy src

check: lint typecheck test

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache dist build .repolens
