# ci-templates

Public, versioned reusable GitHub Actions workflows (`workflow_call`) for
internal and client repositories. This repository owns the GitHub Actions
pipeline implementation; Jenkins shared steps live in `jenkins-library`.
Legacy: kept for existing consumers until roadmap item 14 moves them to
`jenkins-library` and Zot; the repository is then archived.

UTE Specification v1.1:
https://app.notion.com/p/42b835bcec6d8181ab68e72f3c344479

## Stack and layout

- `.github/workflows/` — the five reusable workflows (`container-release.yml`,
  `node-container-release.yml`, `node-ci.yml`, `ansible-deploy.yml`,
  `gitops-image-promotion.yml`), kept unchanged for existing consumers.
- `Jenkinsfile` and `Makefile` — this repository's own CI (`make ci`).
- `scripts/check-copied-standards.sh` — canonical copied agent standards
  check, embedded verbatim in every reusable workflow.
- `tests/` — Python `unittest` unit and workflow integration tests.
- `examples/` — caller workflows; `docs/` — product overview, architecture,
  CI/CD, action pinning, client deployment.
- No build step and no deployment: the repository ships YAML and Markdown.

## Commands

Run from the repository root; needs Python 3 with PyYAML, `git`, `bash`,
`make`, `pre-commit` and `shellcheck` on `PATH` (`make lint` fails without it).

```bash
make ci     # every check below, as Jenkins runs it
make yaml   # parse every workflow file
make test   # unit and workflow integration tests
make lint   # pre-commit hooks (pre-commit-hooks, gitleaks, yamllint,
            # actionlint, shellcheck, ruff); `pre-commit install` runs them on commit
```

## Gates

- Run the commands above before opening a PR or marking it ready.
- Jenkins (`Jenkinsfile`) runs `make ci`, the copied standards check, a
  secret scan and SonarQube on pull requests and on `main`. It is the only CI
  and the required check.
- `CODEOWNERS` governs required review.

## Project rules

- The repository is public: no secrets, internal network topology or
  customer configuration (`SECURITY.md`). Consumers supply their own
  secrets, GitHub Environment protections and deployment runners.
- Consumers pin a tag or commit SHA; a merge to `main` reaches only callers
  on a mutable ref. Treat workflow inputs, outputs, secrets and permissions
  as a public interface and document changes in `docs/architecture.md`,
  `docs/product-overview.md` and `examples/`.
- Third-party actions are pinned to a commit SHA with the version as a
  comment (`docs/action-pinning.md`); Renovate keeps the pins current.
- After changing `scripts/check-copied-standards.sh`, copy its body (without
  the leading `#` comment lines) into the "Check for copied agent standards"
  step of every reusable workflow; the tests fail until all copies match.
  Findings fail the job; a caller checkout that cannot be inspected only
  warns. The `.agents/core`, `.agent-standards.yml`,
  `.claude/skills` and `.agents/skills` paths it names are what it detects
  in caller projects.
- Changes to `Jenkinsfile` or `Makefile` are documented in `docs/ci-cd.md`.
- `CHANGELOG.md` is for releases only.
