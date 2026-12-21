# make test -> runs every lesson example offline with a scripted fake model (no account, no cost)
PY ?= python

test:
	$(PY) -m pytest

.PHONY: test
