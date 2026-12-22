
PYTHON = python3

install:
	$(PYTHON) -m pip install "pydantic>=2,<3"

run:
	$(PYTHON) main.py

debug:
	$(PYTHON) -m pdb main.py

clean:
	find . -type d-name "__pycache__" -exec rm -rf {} + rm -rf .mypy_cache

lint:
	flake8 . & mypy . --warn-return-any \
	--warn-unused-ignores --ignore-missing-imports \
	--disallow-untyped-defs \
	--check-untyped-defs

lint-strict:
	flake8 . & mypy . --strict

.PHONY: install run debug clean