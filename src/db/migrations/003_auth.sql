-- 003_auth: workspaces, users, server-side sessions, consent records, audit log.
--
-- ADR-001 (option A): opaque session ID in an HttpOnly cookie, only its
-- SHA-256 is stored, so a database dump does not give working sessions.
-- FR-14 sign-in, FR-15 four roles (06 §1), FR-16 workspace isolation,
-- FR-02 consent record, NFR-04 append-only audit log, NFR-08 lockout.

CREATE TABLE workspaces (
    id         uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    name       text        NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE users (
    id            uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id  uuid        NOT NULL REFERENCES workspaces (id),
    -- Stored as typed; uniqueness is case-insensitive (index below).
    login         text        NOT NULL CHECK (login ~ '^[A-Za-z0-9._@-]{3,64}$'),
    display_name  text        NOT NULL CHECK (length(display_name) BETWEEN 1 AND 200),
    -- Argon2id PHC string (argon2-cffi). Never a plain or reversible password.
    password_hash text        NOT NULL CHECK (password_hash LIKE '$argon2id$%'),
    role          text        NOT NULL
                  CHECK (role IN ('administrator', 'member', 'viewer', 'auditor')),
    is_active     boolean     NOT NULL DEFAULT true,
    locked_until  timestamptz,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX users_login_key ON users (lower(login));

-- Failed sign-ins within the window are counted to lock the account (NFR-08:
-- 5 failures in 15 min -> locked for 15 min). Old rows are deleted on success.
CREATE TABLE login_failures (
    id         bigserial   PRIMARY KEY,
    user_id    uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    failed_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX login_failures_user_idx ON login_failures (user_id, failed_at);

CREATE TABLE sessions (
    -- SHA-256 of the 256-bit random token that is sent in the cookie.
    token_hash   bytea       PRIMARY KEY CHECK (length(token_hash) = 32),
    user_id      uuid        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    created_at   timestamptz NOT NULL DEFAULT now(),
    last_seen_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX sessions_user_idx ON sessions (user_id);

-- Meetings belong to a workspace and to the Member who uploaded them.
-- Meetings uploaded before this migration go to a workspace named "Default".
ALTER TABLE meetings
    ADD COLUMN workspace_id uuid REFERENCES workspaces (id),
    ADD COLUMN created_by   uuid REFERENCES users (id) ON DELETE SET NULL;

WITH w AS (
    INSERT INTO workspaces (name)
    SELECT 'Default' WHERE EXISTS (SELECT 1 FROM meetings)
    RETURNING id
)
UPDATE meetings SET workspace_id = (SELECT id FROM w);

ALTER TABLE meetings ALTER COLUMN workspace_id SET NOT NULL;

CREATE INDEX meetings_workspace_idx ON meetings (workspace_id, created_at DESC);

-- FR-02: who confirmed consent, when, and for which version of the consent text.
CREATE TABLE consents (
    id           bigserial   PRIMARY KEY,
    meeting_id   uuid        NOT NULL REFERENCES meetings (id) ON DELETE CASCADE,
    user_id      uuid        REFERENCES users (id) ON DELETE SET NULL,
    text_version text        NOT NULL,
    confirmed_at timestamptz NOT NULL DEFAULT now()
);

-- NFR-04 / FR-18: the audit log. Actor, action, object and time only, never
-- meeting content (no titles, file names, transcript text or passwords).
CREATE TABLE audit_log (
    id           bigserial   PRIMARY KEY,
    at           timestamptz NOT NULL DEFAULT now(),
    workspace_id uuid,
    actor_id     uuid,
    action       text        NOT NULL,
    object_type  text,
    object_id    text,
    details      jsonb       NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX audit_log_ws_at_idx ON audit_log (workspace_id, at DESC);

CREATE FUNCTION audit_log_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit_log is append-only' USING ERRCODE = 'insufficient_privilege';
END;
$$;

-- Rejects UPDATE, DELETE and TRUNCATE for every role, the application's own included.
CREATE TRIGGER audit_log_no_update_delete
    BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION audit_log_append_only();

CREATE TRIGGER audit_log_no_truncate
    BEFORE TRUNCATE ON audit_log
    FOR EACH STATEMENT EXECUTE FUNCTION audit_log_append_only();
