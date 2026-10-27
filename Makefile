# JobAgent test profiles (see docs/testing.md).
# All targets run from the repo root with the project venv active.

.PHONY: test-fast test-contract test-integration test-e2e test-soak test-full lint
.PHONY: knowledge-build knowledge-check knowledge-report

test-fast:
	pytest -m "not (soak or e2e or integration)" -q

test-contract:
	pytest -m "contract" -q

test-integration:
	pytest -m "integration" -q

test-e2e:
	pytest -m "e2e" -q

test-soak:
	pytest -m "soak" -q -s

test-full:
	pytest -q

lint:
	ruff check .

# ---------------------------------------------------------------------------
# Knowledge graph (see docs/knowledge_graph/START_HERE.md).
# The indexer is stdlib-only, offline and deterministic. It never launches a
# browser, never submits an application and never writes outside
# docs/knowledge_graph/generated/.
# ---------------------------------------------------------------------------

knowledge-build:
	python scripts/knowledge_graph.py build

knowledge-check:
	python scripts/knowledge_graph.py check

knowledge-report:
	python scripts/knowledge_graph.py report
