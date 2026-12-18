-- 001_init: walking skeleton schema.
-- Meetings, the PostgreSQL job queue (FOR UPDATE SKIP LOCKED), transcript
-- segments and model runs. Applied by the API at start-up (app/migrate.py).

CREATE TABLE meetings (
    id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    title                text        NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    original_filename    text        NOT NULL,
    media_path           text        NOT NULL,
    media_format         text        NOT NULL,
    media_size_bytes     bigint      NOT NULL CHECK (media_size_bytes > 0),
    media_sha256         char(64)    NOT NULL,
    consent_confirmed_at timestamptz NOT NULL,
    status               text        NOT NULL DEFAULT 'queued'
                         CHECK (status IN ('queued', 'processing', 'done', 'failed')),
    -- Machine-readable error code only. No stack traces: they may contain
    -- transcript content (SR1-10, remark e).
    error_code           text,
    created_at           timestamptz NOT NULL DEFAULT now(),
    updated_at           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE jobs (
    id           bigserial   PRIMARY KEY,
    meeting_id   uuid        NOT NULL REFERENCES meetings (id) ON DELETE CASCADE,
    kind         text        NOT NULL DEFAULT 'transcribe',
    status       text        NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'running', 'done', 'failed')),
    attempts     integer     NOT NULL DEFAULT 0,
    max_attempts integer     NOT NULL DEFAULT 3,
    run_after    timestamptz NOT NULL DEFAULT now(),
    locked_by    text,
    locked_at    timestamptz,
    error_code   text,
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX jobs_pending_idx ON jobs (run_after, id) WHERE status = 'pending';
CREATE INDEX jobs_meeting_idx ON jobs (meeting_id);

CREATE TABLE transcript_segments (
    id         bigserial PRIMARY KEY,
    meeting_id uuid      NOT NULL REFERENCES meetings (id) ON DELETE CASCADE,
    idx        integer   NOT NULL,
    start_ms   integer   NOT NULL CHECK (start_ms >= 0),
    end_ms     integer   NOT NULL CHECK (end_ms >= start_ms),
    speaker    text      NOT NULL,
    language   text,
    text       text      NOT NULL,
    UNIQUE (meeting_id, idx)
);

-- WRK-13: which engine/model produced a result and how fast (RTF).
CREATE TABLE model_runs (
    id            bigserial   PRIMARY KEY,
    job_id        bigint      NOT NULL REFERENCES jobs (id) ON DELETE CASCADE,
    stage         text        NOT NULL,
    engine        text        NOT NULL,
    model         text        NOT NULL,
    audio_ms      integer     NOT NULL,
    processing_ms integer     NOT NULL,
    rtf           numeric(10, 4),
    created_at    timestamptz NOT NULL DEFAULT now()
);
