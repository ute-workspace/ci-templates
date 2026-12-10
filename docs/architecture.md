# Architecture

## Overview

This repository is a library of reusable GitHub Actions workflows
(`workflow_call`) plus example caller workflows. It ships no application
code and no runtime service; consumers reference a workflow file at a tag
or commit SHA and pass inputs/secrets to it. See `docs/product-overview.md`
for purpose and users.

Legacy: kept for existing consumers until roadmap item 14 moves them to
`jenkins-library` and Zot; the repository is then archived.

## Components

- `.github/workflows/container-release.yml` — builds a container image,
  scans it with Trivy, pushes it to GHCR, and emits an immutable
  `image-ref` (digest-pinned) output.
- `.github/workflows/node-container-release.yml` — same release flow as
  `container-release.yml`, plus a Node.js install/lint/start/health-check/test
  pass before the image is built.
- `.github/workflows/node-ci.yml` — Node.js CI only: install, lint, and an
  optional start/health-check/test pass. No image is built or published.
- `.github/workflows/ansible-deploy.yml` — checks out a pinned ref of an
  external Ansible repository and runs a playbook against an inventory path
  that lives on the self-hosted runner, using a private SSH key from
  secrets.
- `.github/workflows/gitops-image-promotion.yml` — checks out an external
  GitOps repository, updates a Kustomize image reference to an immutable
  digest, validates the rendered manifests, and opens a pull request there.
  It never applies manifests to a cluster directly.
- `Jenkinsfile` and `Makefile` — this repository's own CI (`make ci`); see
  `docs/ci-cd.md`.
- `scripts/check-copied-standards.sh` — canonical copied agent standards
  check. Each reusable workflow embeds its body verbatim in a "Check for
  copied agent standards" step; `tests/test_copied_standards.py` keeps the
  copies identical.
- `docs/action-pinning.md` — third-party action pinning policy.
- `docs/client-deployment.md` — deployment topology guidance for
  consumers (Compose via self-hosted runner, or Kubernetes via GitOps) and
  rules for Compose development stacks.
- `examples/*.yml` — example caller workflows showing how a consumer repo
  invokes each reusable workflow.

## Data flow

Copied agent standards check (all five reusable workflows): inspect the
caller project for `.agents/core`, `.agent-standards.yml`, and every entry
directly under `.claude/skills/` and `.agents/skills/`. Each finding is an
`::error` annotation naming the path and linking to agent-standards'
`scripts/clean-project.py`, and is listed in the job summary. Any finding
makes the check exit 1, which fails the step and the job; the check runs
before every build, push, deploy or promotion step, so none of them runs.
Detection uses only these fixed paths: nothing is read from agent-standards
(no skill list, token, pinned commit, or checkout). A symlinked `.agents`, `.claude`,
or skills directory, or a non-directory at a skills path, is reported as a
finding itself and never followed. A missing caller checkout, or a caller
checkout step whose outcome is not `success` (even if it left a directory
behind), is a visible "not checked" `::warning` and summary, not a clean
result, and does not fail the job (exit 0). An entry the check cannot list,
such as one under an unreadable skills directory, is not a finding and does
not fail the job either.
Paths in the job summary are HTML-entity encoded so names cannot inject
Markdown or links. Non-ASCII characters, including bidirectional
formatting characters, are shown as-is, so a displayed name can differ
visually from the real one; every such entry is still reported.

Container release (`container-release.yml`, `node-container-release.yml`):
checkout -> copied standards check -> (Node install/lint/start/health-check/test, node variant only)
-> login to GHCR -> compute tags/labels (`docker/metadata-action`) -> build
image locally (`push: false, load: true`) -> Trivy scan of the local image
(fails the job on HIGH/CRITICAL findings, `trivyignores` narrows this on
`container-release.yml`) -> `docker push --all-tags` -> parse the pushed
digest from `docker push`'s own output -> emit `image-ref` as
`ghcr.io/<image-name>@sha256:...` -> build-provenance attestation of the
pushed digest -> report the attestation result in the job summary.
The `attest` input (checked first, before anything is built) is `required`
(default) or `skip`. `required` fails the job when attestation fails or
does not run; the image is already pushed by then, and the summary says
it is not attested. `skip` does not attest and reports the image as
"Not attested" (`::warning` and summary), never as attested. GitHub stores
attestations for a private repository only on some billing plans, so a
private caller on such a plan sets `attest: skip`. The job permissions
(`attestations: write`, `id-token: write`) are the same in both modes,
so the caller still grants them.

Ansible deploy: sparse-checkout the caller project to `caller-project`
-> copied standards check -> install a private SSH key from secrets -> checkout a
pinned ref of the external Ansible repository -> install its pinned
Ansible Galaxy collections -> run the named playbook against the given
inventory path, passing GHCR and runtime-env secrets through as needed.

GitOps promotion: sparse-checkout the caller project to `caller-project`
-> copied standards check -> checkout the external GitOps repository -> set the image
reference in a Kustomize overlay to the caller-supplied digest -> build the
kustomization to validate it renders -> commit, push a promotion branch,
and open a pull request in the GitOps repository for review.

## External integrations

- **GHCR (`ghcr.io`)** — image registry; both release workflows log in
  with `GITHUB_TOKEN` and push there.
- **Trivy** (`aquasecurity/trivy-action`) — vulnerability scan of the
  locally built image before it is pushed.
- **`actions/attest-build-provenance`** — build provenance attestation,
  required by default; a caller opts out with `attest: skip`.
- **Node.js / npm** (`actions/setup-node`) — install, lint, start, and test
  a Node.js application before building its image (`node-ci.yml`,
  `node-container-release.yml`).
- **External Ansible repository** — a separate, pinned repository checked
  out at deploy time; not vendored here.
- **External GitOps repository + Kustomize** — a separate repository whose
  Kustomize overlays this workflow edits and opens a PR against.
- **Argo CD** (consumer-side, not invoked by this repo) — expected to
  reconcile the GitOps repository after a promotion PR merges; see
  `docs/client-deployment.md`.

## Environments

This repository defines no environments of its own. Consumers supply a
GitHub Environment name via `deployment-environment` (`ansible-deploy.yml`,
`gitops-image-promotion.yml`) to gate deployment/promotion behind GitHub's
own environment protection rules (e.g. required reviewers).

## Security model

- The copied standards check reads only the caller checkout. In
  `ansible-deploy.yml` and `gitops-image-promotion.yml` the caller project
  is a separate sparse checkout (`path: caller-project`,
  `persist-credentials: false`, default `github.token`, no `repository` or
  `ref`), so the external Ansible/GitOps checkouts are never inspected and
  no deployment credential is used. Its non-cone sparse patterns select
  `.agent-standards.yml`, `.agents` and `.claude` themselves (so a
  symlinked parent is checked out as a link), and below those parents only
  `core` and `skills`; other caller files are excluded. The check's `run` script contains no
  `${{ }}` expressions; the only expression is the
  `CALLER_CHECKOUT_OUTCOME` env value (`steps.caller-checkout.outcome`).
  Paths are escaped before being written to annotations and the summary.
- `ansible-deploy.yml` requires `runner-label` to identify a dedicated
  deployment runner that is documented as never the application host
  itself.
- Secrets (`ANSIBLE_PRIVATE_KEY`, `GHCR_USERNAME`, `GHCR_TOKEN`,
  `RUNTIME_ENV_CONTENT`, `ANSIBLE_REPOSITORY_TOKEN`, `GITOPS_REPOSITORY_TOKEN`)
  are declared as reusable-workflow `secrets:` inputs; the workflow files
  never contain literal credential values.
- Container release jobs fail on HIGH/CRITICAL Trivy findings unless
  suppressed via `trivyignores`.
- GHCR login in the release workflows uses the ambient `GITHUB_TOKEN`, not
  a separate stored credential.
- See `docs/action-pinning.md` for the third-party action pinning policy
  and `docs/client-deployment.md` for the recommended deployment topology
  (no direct SSH from a GitHub-hosted runner to a production host;
  GitOps instead of a stored kubeconfig for Kubernetes targets).

## Deployment model

This repository is not deployed; it is consumed by reference
(`uses: ute-workspace/ci-templates/.github/workflows/<file>.yml@<ref>`).
See `docs/client-deployment.md` for how consumers wire these workflows to
their own Compose or Kubernetes targets, and `examples/*.yml` for concrete
caller syntax.

## Observability

Each reusable workflow's own job log is the only observability surface;
there is no separate logging/metrics/tracing integration. The container
release workflows print the parsed pushed digest and the Trivy scan
results to the job log.

## Known limitations

- The copied standards check does not fail the job when it cannot inspect
  the caller project (missing or failed caller checkout, unreadable skills
  directory); it only warns.
- A failed required attestation fails the job after the image is pushed:
  the tags already point to an image without an attestation. With
  `attest: skip` the image has no verifiable provenance; the run log, the
  pushed digest and the image's OCI labels only trace it to its commit.
- `gitops-image-promotion.yml` validates that the kustomization renders,
  but does not verify that Argo CD (or another controller) actually
  reconciles the resulting change.

## Constraints

- `docker push`'s own output, not `docker/build-push-action`'s
  build-time digest output, is the source of truth for the digest recorded
  in `image-ref`, because the release build step uses `push: false, load:
  true` (so Trivy/tests can inspect the local image first) and the actual
  registry push is a separate `docker push` step; the two can produce
  different manifest digests for the same local image.
- `trivyignores` paths are resolved relative to the repo root (the
  runner's working directory), not relative to a Dockerfile in a
  subdirectory; callers whose Dockerfile lives in a subdirectory must pass
  an explicit path.

## Exceptions

None currently tracked for this repository.
