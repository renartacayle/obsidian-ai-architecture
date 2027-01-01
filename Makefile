PYTHON ?= python3

.PHONY: validate rebuild queue bundle test init

validate:
	$(PYTHON) _tools/validate_and_index.py

rebuild:
	$(PYTHON) _tools/validate_and_index.py --rebuild

queue:
	$(PYTHON) _tools/distill_queue.py list

bundle:
	$(PYTHON) _tools/distill_queue.py bundle --max-chars 24000

test:
	$(PYTHON) _tools/test_pipeline.py
	bash -n _tools/weekly_maintenance.sh

init:
	$(PYTHON) _tools/init_vault.py
