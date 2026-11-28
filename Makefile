# Developer shortcuts: `make check` before every pull request.
PY ?= python3

check:
	$(PY) -m unittest discover -s tests
	$(PY) scripts/cli.py format --check
	$(PY) scripts/cli.py validate
	node --check site/app.js

fix:
	$(PY) scripts/cli.py format

build:
	$(PY) scripts/cli.py build --out _site

serve: build
	$(PY) -m http.server -d _site

.PHONY: check fix build serve
