.PHONY: help format lint test test-live cov

PKG_PATHS := packages/fmql/src packages/fmql/tests \
             packages/fmql-semantic/src packages/fmql-semantic/tests \
             packages/fmql-semantic/tests_live

help:
	@echo "Targets:"
	@echo "  format    - run black across all packages"
	@echo "  lint      - run ruff and black --check across all packages"
	@echo "  test      - run pytest for every package"
	@echo "  test-live - run the semantic live tests against a real embedding model"
	@echo "                (needs FMQL_LIVE_TESTS=1 and FMQL_EMBEDDING_MODEL; see docs/fmql-semantic.md)"
	@echo "  cov       - run pytest with coverage (fmql: fails under 84%)"

format:
	uv run black $(PKG_PATHS)

lint:
	uv run ruff check $(PKG_PATHS)
	uv run black --check $(PKG_PATHS)

test:
	cd packages/fmql && uv run pytest
	cd packages/fmql-semantic && uv run pytest

test-live:
	cd packages/fmql-semantic && uv run pytest tests_live -rs

cov:
	cd packages/fmql && uv run pytest \
		--cov=fmql --cov-report=term-missing --cov-report=xml \
		--cov-fail-under=84
