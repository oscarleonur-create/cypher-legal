.PHONY: ci lint format format-fix typecheck test test-cov clean

VENV := .venv/bin

# ── Full pipeline (runs all steps in order) ──────────────────────
ci: lint format typecheck test
	@echo ""
	@echo "✅  All CI checks passed."

# ── Linting ──────────────────────────────────────────────────────
lint:
	@echo "── ruff check ──"
	$(VENV)/ruff check .

lint-fix:
	$(VENV)/ruff check --fix .

# ── Formatting ───────────────────────────────────────────────────
format:
	@echo "── ruff format (check) ──"
	$(VENV)/ruff format --check .

format-fix:
	$(VENV)/ruff format .

# ── Type checking ────────────────────────────────────────────────
typecheck:
	@echo "── mypy ──"
	$(VENV)/mypy app

# ── Tests ────────────────────────────────────────────────────────
test:
	@echo "── pytest ──"
	$(VENV)/pytest tests -q

test-cov:
	@echo "── pytest + coverage ──"
	$(VENV)/pytest tests --cov=app --cov-report=term-missing -q

# ── Housekeeping ─────────────────────────────────────────────────
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf .mypy_cache .pytest_cache .ruff_cache htmlcov .coverage test.db test_storage
