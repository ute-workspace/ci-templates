# CI/CD

This covers how the ci-templates repository validates itself
(`Jenkinsfile`, `Makefile`). It is a distinct topic from the
reusable workflows this repository ships for other repositories to call —
see `docs/product-overview.md` for what those workflows do and
`docs/architecture.md` for their data flow and integrations.

## CI/CD model

Jenkins is the only CI of this repository and its required check; no GitHub
Actions workflow validates it. The `Jenkinsfile` (on `jenkins-library`,
`ci-standard` agents only) runs on pull requests and on `main`:
the copied agent standards check, a gitleaks secret scan, the `CI`
stage and SonarQube. The `CI` stage runs `make deps ci` in the pinned
`PYTHON_IMAGE` (Python 3.13 with git and make); `make deps` installs the
PyYAML and pre-commit versions the `Makefile` pins (6.0.2 and 4.7.0).

Legacy: kept for existing consumers until roadmap item 14 moves them to
`jenkins-library` and Zot; the repository is then archived.

## Pipeline owner

CODEOWNERS governs required review; see `CODEOWNERS` at the repository
root.

## Build

There is no build step: this repository ships YAML workflow files and
Markdown docs, not compiled or bundled artifacts.

## Test

`make ci` runs three targets in order and stops at the first failure.

`make yaml` parses every file under `.github/workflows/*.y*ml` with
PyYAML (`yaml.safe_load`) to catch malformed YAML. It does not execute the
workflows themselves; their semantics are linted by `make lint`.

`make lint` runs every hook of `.pre-commit-config.yaml` on all files
(`pre-commit run --all-files --show-diff-on-failure`): the pre-commit-hooks
hygiene hooks, gitleaks, yamllint (`.yamllint.yml`; lines over 120
characters are warnings), actionlint with shellcheck,
shellcheck for `scripts/` and ruff for `tests/`.

`make test` runs `python3 -m unittest discover -s tests -v`.
`tests/test_copied_standards.py` covers the copied agent standards check
(clean, individual, multiple, and both-skill-directory findings, a missing
caller checkout, annotation escaping) and its integration in every reusable
workflow: the embedded step matches `scripts/check-copied-standards.sh`,
runs after a checkout of the caller project, and fails with `::error`
annotations on findings, while a failed caller checkout only warns.
For the two deployment workflows it also makes a real non-cone sparse
checkout of a fixture Git repository with the workflow's own patterns, then
runs the embedded step, so symlinked `.agents`/`.claude` parents are proven
to reach the check and unrelated caller files are proven not to be checked
out. These tests need `git`.
`tests/test_docs_image_pins.py` fails, naming the file and line, when an
`image:` line in `docs/` or `examples/` is not a digest reference
(`<name>@sha256:<digest>`).

## Deployment

Nothing is deployed from this repository. A merge to `main` makes the
current workflow file content available to consumers pinned to a mutable
ref (e.g. `@main` or a moving major tag); consumers pinned to a commit SHA
or an existing tag are unaffected until they bump their pin. Tagging a
release (see `CHANGELOG.md`) is the only "release" action this repository
performs.

## Rollback

Revert the merge commit on `main`, or re-point the tag used by this
repository's own release process. Consumers pinned to a commit SHA are
unaffected by either action and roll back only by changing their own pin.

## Required credentials

`make ci` requires no secret. The Jenkins pipeline uses only the
credentials its `jenkins-library` steps bind (SonarQube token). The reusable
workflows this repository ships declare their own required secrets (`ANSIBLE_PRIVATE_KEY`, `GHCR_USERNAME`,
`GHCR_TOKEN`, `RUNTIME_ENV_CONTENT`, `ANSIBLE_REPOSITORY_TOKEN`,
`GITOPS_REPOSITORY_TOKEN`); see `docs/architecture.md` (Security model) —
those are supplied by the calling/consumer repository, not this one.

## Local gates

Before opening or updating a PR, run from the repository root what Jenkins
runs (needs Python 3 with PyYAML, `git`, `bash`, `make`, `pre-commit` and
`shellcheck` on `PATH`; `make lint` fails without `shellcheck`, which
actionlint needs to check the workflows' `run:` scripts):

```bash
make ci
```

`pre-commit install` once runs the hooks of `make lint` on every commit.

After changing `scripts/check-copied-standards.sh`, copy its body (without
the leading `#` comment lines) into the "Check for copied agent standards"
step of every reusable workflow; the tests fail until all copies match.

## SonarQube

SonarQube is internal and reachable only from Jenkins, so the repository's
`Jenkinsfile` runs `sonarQubeScan()` after the `CI` stage; it waits for the
quality gate.
No coverage report is sent: the shipped code is YAML and shell, which
Python coverage does not measure.
`sonar-project.properties` sets the sources; the project key is the
repository name.
