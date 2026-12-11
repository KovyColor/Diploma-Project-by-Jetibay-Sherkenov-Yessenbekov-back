# ADR-001: Authentication and sessions

- Status: proposed (to be accepted by the team in review)
- Date: 2026-12-11
- Owner: Yerassyl Jetibay (Track A)
- Task: LAM-n (to be created, SR1-09)

## Context

The system holds recordings and transcripts of internal meetings, which are personal data (Law No. 94-V). FR-14 requires sign-in, FR-15 the four roles of 06 §1 on every endpoint, NFR-08 lockout after repeated failed sign-ins, NFR-12 protected credentials and cookies. The system runs on one server inside the organisation; the web client and the API are served from the same origin behind Caddy. The 22.10 module table (G-05, API-02) assumed "JWT, refresh rotation" without a recorded decision (SR1-09c).

## Options considered

| Option | For | Against |
|---|---|---|
| **A. Server-side sessions** in PostgreSQL; opaque random session ID in an `HttpOnly; Secure; SameSite=Strict` cookie | Immediate revocation (sign-out, role change, account lock take effect on the next request); no token stored in JavaScript; simple on one server; same database as everything else | One database lookup per request (negligible at 5–10 req/s, NFR-07); needs CSRF protection for state-changing requests (SameSite=Strict + a CSRF header) |
| B. JWT access token (short-lived) + refresh token with rotation | Stateless verification; common in APIs consumed by many clients | Revocation needs a deny-list anyway; refresh rotation adds complexity and a second store; tokens in browser storage are exposed to XSS |
| C. External identity provider (Keycloak, or the organisation's LDAP/AD via OIDC) | Single sign-on with the organisation's accounts; mature policies | Another heavy service to run on site; not every target organisation has one; more setup for the pre-defense demo |

## Decision

**Option A**, server-side sessions.

- Passwords hashed with Argon2id (`argon2-cffi`), parameters recorded in the code.
- Session: 256-bit random ID, stored hashed in table `sessions` with user, workspace, role, created, last seen; idle timeout 8 h, absolute timeout 7 days.
- Lockout: 5 failed sign-ins in 15 min → account locked for 15 min (NFR-08); each lock is an audit event.
- Role checks in one FastAPI dependency used by every router; the permission matrix is data, and IT-04 iterates over it.
- The auth module keeps an interface so that OIDC (option C) can be added later for organisations that have an identity provider.

## Consequences

- Sign-out and role changes are effective immediately, which matters for FR-15 and for the audit story.
- CSRF protection is required: `SameSite=Strict` cookie plus a custom header checked on non-GET requests.
- Tests: IT-04 (permission matrix, 401 without session), SEC-03 (lockout, hashing, cookie flags, expiry).
- Single sign-on is out of scope for the MVP; listed as a possible extension.
