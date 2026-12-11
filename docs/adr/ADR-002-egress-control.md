# ADR-002: Egress control and its verification

- Status: proposed (to be accepted by the team in review)
- Date: 2026-12-11
- Owner: Yerassyl Jetibay (Track A), with Zhanassyl Sherkenov (worker)
- Task: LAM-n (to be created, SR1-09)

## Context

Zero egress is the central claim of the project (NFR-01, NFR-10, objective O2). The worker must reach PostgreSQL and the shared file storage, and the LLM runtime, but nothing outside the server. The 22.10 sketch put the worker only on the `ai` network while drawing it writing to PostgreSQL on `app`, which cannot work with internal networks (SR1-11b, G-06). The supervisor also asked how the blocking is **verified** (SR1-09c).

## Options considered

| Option | For | Against |
|---|---|---|
| **A. Docker networks with `internal: true`.** `edge` (Caddy, published ports), `app` (internal: API, PostgreSQL, worker), `ai` (internal: worker, LLM runtime). The worker is attached to **both** `app` and `ai`; Caddy is attached to `edge` and `app` and is the only service that publishes ports; the API is only on `app`. | Declarative, in the compose file, reviewable in a PR; internal networks have no gateway to the outside; no extra service | Relies on Docker's implementation; a later edit of the compose file could silently attach a container to a non-internal network |
| B. Host firewall rules (nftables / iptables `DOCKER-USER` chain) dropping outbound traffic from the container subnets | Enforced by the host kernel even if the compose file is wrong | Host-specific, outside the repository's control at the customer; harder to test in CI |
| C. Egress proxy with an allow-list, all outbound traffic forced through it | Fine-grained, logs attempts | Allows *some* egress by design; more moving parts; not needed because nothing is allowed |

## Decision

**Option A as the primary control, verified by an automated test with a negative control; option B as documented defence in depth for production installs.**

- Compose networks: `edge` (bridge), `app` (`internal: true`), `ai` (`internal: true`). Services: `caddy` → `edge`, `app`; `api` → `app`; `postgres` → `app`; `worker` → `app`, `ai`; `llm` → `ai`. Storage is a named volume mounted into `api` and `worker`.
- Models are downloaded once at installation by a separate `models-init` job that runs on a non-internal network and is not part of the running stack; the running worker and LLM load models only from the local volume (`HF_HUB_OFFLINE=1`).
- **Verification (SEC-01).** A test runs inside `worker` and `llm`: TCP to a public IP:443, DNS lookup of a public name, HTTPS GET to a public URL. Pass = all fail.
- **Negative control.** The same test image is started on a non-internal network by `compose.egress-control.yml`; there the same requests must succeed. If the control fails, the CI environment has no internet and the main result is not accepted.
- A CI lint step fails if any service other than `caddy` is attached to a non-internal network or publishes ports.
- Production install guide: an `nftables` rule set that drops outbound traffic from the `app` and `ai` subnets.

## Consequences

- The worker's two-network attachment is the documented, intended topology (shown in the context and component diagrams in 07).
- The egress claim can be demonstrated live at the defence: run SEC-01, then the negative control.
- Model downloads are a separate, explicit installation step; offline installation from a prepared model archive is possible.
- Tests: SEC-01, the compose lint step; NFR-10 is partly checked by the same test.
