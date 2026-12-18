.PHONY: help format lint test test-live cov release-check

PKG_PATHS := packages/fmql/src packages/fmql/tests \
             packages/fmql-semantic/src packages/fmql-semantic/tests \
             packages/fmql-semantic/tests_live \
             scripts

help:
	@echo "Targets:"
	@echo "  format    - run black across all packages"
	@echo "  lint      - run ruff and black --check across all packages"
	@echo "  test      - run pytest for every package"
	@echo "  test-live - run the semantic live tests against a real embedding model"
	@echo "                (needs FMQL_LIVE_TESTS=1 and FMQL_EMBEDDING_MODEL; see docs/fmql-semantic.md)"
	@echo "  cov       - run pytest with coverage for fmql (fails under fail_under in its pyproject.toml)"
	@echo "  release-check PKG=<package> - check that fmql or fmql-semantic is ready to release:"
	@echo "                CHANGELOG, tag, lint, tests as CI runs them, then build and install it"
	@echo "                on it and install it outside the repo"
	@echo "                (tags, pushes and uploads nothing; see docs/monorepo.md)"

format:
	uv run black $(PKG_PATHS)

lint:
	uv run ruff check $(PKG_PATHS)
	uv run black --check $(PKG_PATHS)

test:
	cd packages/fmql && uv run pytest
	cd packages/fmql-semantic && uv run pytest
	uv run pytest scripts/tests

test-live:
	cd packages/fmql-semantic && uv run pytest tests_live -rs

cov:
	cd packages/fmql && uv run pytest \
		--cov --cov-report=term-missing --cov-report=xml

release-check:
	uv run python scripts/release_check.py $(PKG)
