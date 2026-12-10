# Client deployment model without Jenkins

Use GitHub Actions for CI and release, but do not let a GitHub-hosted runner SSH
directly to the client production server.

For Docker Compose use a dedicated, client-approved self-hosted runner that:

- is not the application host;
- has only the required Ansible SSH key;
- is restricted to a GitHub Actions runner group;
- runs a protected GitHub Environment with required reviewers;
- invokes a pinned `ansible` tag.

For Kubernetes, use the release workflow to create a reviewed change in the
client GitOps repository; Argo CD applies it. Do not store kubeconfig in a
general CI secret when an in-cluster GitOps controller can reconcile safely.

## Compose development stacks

Client development environments that run as Docker Compose stacks follow
these rules. They apply to development environments only: production
deployments use the runner and Ansible or the GitOps path above.

### Images by digest

Reference every registry image by digest (`<name>@sha256:<digest>`), never by
a mutable tag such as `:latest`: a redeploy then runs exactly the build that
was reviewed, and a re-pull cannot change it.

```yaml
services:
  api:
    image: example-api@sha256:<digest>
```

### Locally built images

A service whose image is built on the host and exists in no registry has a
`build:` section and no `image:` line. Compose builds it and skips it when the
stack re-pulls images on redeploy (`docker compose pull` or
`up --pull always`). Do not name it with a tag such as `example-api:latest`:
Compose would then try to pull that name, which exists in no registry, and the
redeploy would fail.

```yaml
services:
  api:
    build: .
```

### No host ports

Publish no host ports (`ports:`). Each web service joins the reverse proxy
network and is reached only by its domain through the proxy (for example a
Traefik router with TLS). Host ports of different projects on one host
collide.

A development domain is never reachable from the internet without access
control: put its router on an internal-only entrypoint or behind a VPN, an
IP allowlist, or forward-auth or basic-auth middleware. Dev servers serve
unbundled source and source maps and are not hardened; keep them patched,
and keep `.env` out of the directory they serve.

### Dev servers behind the proxy

Vite, webpack-dev-server and the Angular dev server reject requests whose
`Host` header is not in their allowed list. Use one of:

- the proxy does not forward the original host, so the dev server receives
  the container address (Traefik:
  `traefik.http.services.<name>.loadbalancer.passhostheader=false`);
- the project adds the domain to the framework's allowed hosts
  (`server.allowedHosts` in Vite, `allowedHosts` in webpack-dev-server or in
  `angular.json` serve options). Angular's Vite-based dev server ignores
  `--disable-host-check`. List the exact domain; never `allowedHosts: true`
  or `'all'`, which switch off the DNS-rebinding protection.

### On-demand services

Development services that are started only when needed belong to a Compose
profile, so `docker compose up` and a redeploy skip them, and use
`restart: "no"`. Start one with `docker compose --profile tools up -d <service>`
or `docker compose --profile tools run --rm <service>`. Long-running services
keep `restart: unless-stopped`.

```yaml
services:
  migrate:
    image: example-api@sha256:<digest>
    profiles: [tools]
    restart: "no"
```

### Secrets

- Secrets stay in the project's git-ignored `.env`; they are never committed
  to the application repository or to the stack repository.
- The `.env` file is bind-mounted read-only and read by the service at start.
  `env_file:` is not used: its path resolves inside the stack's Git clone,
  where the git-ignored file does not exist, and the values would show in
  `docker inspect`. The file is sourced by `sh`, so:
  - every value is a valid shell assignment; put secret values in single
    quotes, so `$`, `$(...)` and backticks are not expanded or run (a
    generated secret then contains no `'`);
  - the file is code: only the operator may write it (mode `0600`, or
    `0640` with the container user's group);
  - the values are in the process environment, so `docker exec <c> env`
    still shows them;
  - the image needs `sh`, and `command` replaces its default command.

  ```yaml
  services:
    api:
      volumes:
        - type: bind
          source: /path/to/project/.env
          target: /run/app.env
          read_only: true
      command:
        - sh
        - -c
        - set -a && . /run/app.env && set +a && exec node server.js
  ```

- Compose files contain no literal credentials. A database service with a
  fixed password such as `MYSQL_ROOT_PASSWORD: <literal>` in the compose
  file is an anti-pattern: the password is committed, shared by every
  environment and cannot be rotated without a commit. Use the image's
  `*_FILE` variant (for example `MYSQL_ROOT_PASSWORD_FILE`) with a
  bind-mounted file or a Compose `secrets:` entry instead.
