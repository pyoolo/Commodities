.PHONY: help install test lint reproduce clean

PYTHON ?= python
PROJECTS := $(sort $(wildcard projects/*/))

help:
	@echo "install    - install the shared package and all dependencies (dev extras included)"
	@echo "test       - run every test suite (no licensed data needed)"
	@echo "lint       - ruff check"
	@echo "reproduce  - regenerate the outputs/ of every project"
	@echo "             03 needs HHVOL_DATA (Bloomberg workbook), 05 needs LibreOffice;"
	@echo "             without them those two projects are skipped with a message"
	@echo "clean      - remove caches"

install:
	$(PYTHON) -m pip install -e ".[dev,viz]"

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .

# The repository root goes on PYTHONPATH so commodities_core resolves even
# without the editable install.
reproduce:
	@set -e; for d in $(PROJECTS); do \
		case "$$d" in \
		*03-henry-hub-vol-playbook*) \
			if [ -z "$$HHVOL_DATA" ]; then \
				echo ">> $$d  SKIPPED: set HHVOL_DATA to the Bloomberg workbook (licensed, local only)"; \
				continue; fi ;; \
		*05-oil-soy-sd-pipeline*) \
			if ! command -v soffice >/dev/null 2>&1 && \
			   [ ! -x /Applications/LibreOffice.app/Contents/MacOS/soffice ]; then \
				echo ">> $$d  SKIPPED: needs LibreOffice to recalculate the workbooks"; \
				continue; fi ;; \
		esac; \
		echo ">> $$d"; \
		( cd "$$d" && PYTHONPATH="$(CURDIR)$${PYTHONPATH:+:$$PYTHONPATH}" $(PYTHON) run_analysis.py ); \
	done

clean:
	find . -type d -name __pycache__ -not -path "./.venv/*" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache
