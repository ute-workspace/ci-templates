# Every check of this repository; Jenkins runs `make deps ci` (see Jenkinsfile).
PYTHON ?= python3
PRE_COMMIT ?= pre-commit
PYYAML_VERSION := 6.0.2
PRE_COMMIT_VERSION := 4.7.0
# The shellcheck of .pre-commit-config.yaml, on PATH so actionlint also checks
# the run: scripts of the workflows.
SHELLCHECK_PY_VERSION := 0.11.0.1

.PHONY: ci deps yaml test lint

ci: yaml test lint

# Installs the pinned tools into the user site (Jenkins container, with
# ~/.local/bin on PATH); locally any PyYAML, pre-commit and shellcheck work.
deps:
	$(PYTHON) -m pip install --quiet --user PyYAML==$(PYYAML_VERSION) \
	  pre-commit==$(PRE_COMMIT_VERSION) shellcheck-py==$(SHELLCHECK_PY_VERSION)

# Parses every workflow file; fails on malformed YAML.
yaml:
	$(PYTHON) -c 'import pathlib, yaml; files = sorted(pathlib.Path(".github/workflows").glob("*.y*ml")); [yaml.safe_load(p.read_text()) for p in files]; print(f"parsed {len(files)} workflow files")'

test:
	$(PYTHON) -m unittest discover -s tests -v

# Every hook of .pre-commit-config.yaml on all files. actionlint checks the
# run: scripts of the workflows only when shellcheck is on PATH, so it is required.
lint:
	@command -v shellcheck >/dev/null || { echo "shellcheck is not on PATH: run make deps (adds ~/.local/bin) or install shellcheck" >&2; exit 1; }
	$(PRE_COMMIT) run --all-files --show-diff-on-failure
