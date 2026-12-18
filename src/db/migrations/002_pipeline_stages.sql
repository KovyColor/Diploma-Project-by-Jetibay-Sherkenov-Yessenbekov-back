-- 002_pipeline_stages: per-stage status, speaker source, worker heartbeats.
--
-- Borrowed from AlemLive (team prototype): every pipeline stage has its own
-- status, and a failing later stage (diarization, analysis) never discards the
-- result of an earlier one. The transcript is kept with neutral speaker labels
-- and the stage is marked failed, instead of failing the whole meeting.
--
-- Stage status values:
--   pending         waiting for the worker
--   running         the worker is on it
--   done            finished
--   failed          finished with an error (code in <stage>_error_code)
--   skipped         not needed for this meeting
--   not_configured  the engine for this stage is not installed / switched off
--   not_started     the stage is not implemented yet (analysis until FR-10)

ALTER TABLE meetings
    ADD COLUMN asr_status text NOT NULL DEFAULT 'pending'
        CHECK (asr_status IN ('pending', 'running', 'done', 'failed')),
    ADD COLUMN diarization_status text NOT NULL DEFAULT 'pending'
        CHECK (diarization_status IN
               ('pending', 'running', 'done', 'failed', 'skipped', 'not_configured')),
    ADD COLUMN diarization_error_code text,
    ADD COLUMN analysis_status text NOT NULL DEFAULT 'not_started'
        CHECK (analysis_status IN
               ('not_started', 'pending', 'running', 'done', 'failed', 'skipped',
                'not_configured'));

-- Where the speaker label of a segment comes from. AlemLive rule: a label is
-- never "guessed" from speaker order; names appear only from a reliable source
-- (manual mapping by a Member, FR-09). Until then labels stay "Speaker N".
ALTER TABLE transcript_segments
    ADD COLUMN speaker_source text NOT NULL DEFAULT 'asr'
        CHECK (speaker_source IN ('asr', 'diarization', 'manual'));

-- Worker heartbeats for /api/diagnostics. Only engine names, model names and
-- health; never secrets, URLs with credentials or transcript content.
CREATE TABLE workers (
    id           text        PRIMARY KEY,
    started_at   timestamptz NOT NULL DEFAULT now(),
    last_seen_at timestamptz NOT NULL DEFAULT now(),
    engines      jsonb       NOT NULL DEFAULT '{}'::jsonb
);
