# Agent notes

- Install: Python 3 with PyYAML, `git`, `bash`, `pre-commit`; no build step.
- Check: `make ci` runs everything Jenkins runs (`make yaml`, `make test`: 48 tests, about 1 s, `make lint`: pre-commit); Jenkins adds `make deps` (pinned PyYAML, pre-commit 4.7.0, shellcheck-py 0.11.0.1).
- actionlint's pre-commit hook runs shellcheck only when `shellcheck` is on PATH, so `make lint` fails without it; `make deps` installs it (shellcheck-py), or link the pre-commit cache's `shellcheck-py` binary into a PATH directory (not its whole `bin/`: its `python3` lacks PyYAML).
- Action pins: resolve a tag's commit with `git ls-remote <repo> 'refs/tags/<tag>*'` and take the `^{}` line for an annotated tag.
- Renovate's lookup of `aquasecurity/trivy-action` fails (`no-result`) although the tag exists; cause not verified (runner in dev-automation).
- SonarQube is internal: only Jenkins reaches it; `validate.yml` was removed, Jenkins is the required check.
