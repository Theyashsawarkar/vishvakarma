---
paths:
  - "**/Dockerfile*"
  - "**/*.dockerfile"
  - "**/{compose,docker-compose}*.y*ml"
  - "**/.dockerignore"
---

# Container rules (pack: containers)

- Pin base images to a version (and a digest for production); prefer slim or distroless.
- Multi-stage builds: build tools stay in the build stage; the final image has only what runs.
- Run as a non-root user (`USER`); read-only root filesystem where possible.
- A `.dockerignore` that keeps out `.git`, `node_modules`, `.env` and secrets; never `COPY` a secret
  or pass one as a build arg; runtime secrets come from the environment or a secret store.
- Order layers for cache: dependency manifests and install before the source copy.
- A `HEALTHCHECK` (or the orchestrator's); handle SIGTERM for a graceful stop.
- Compose: named volumes for data, explicit networks, no host ports for internal services, `.env`
  files out of git.
