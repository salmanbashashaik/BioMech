-- MyoLink TimescaleDB schema.
-- Applied automatically by the timescaledb container on first boot
-- (mounted at /docker-entrypoint-initdb.d/01_init.sql).

CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Downsampled raw EMG, one row per (patient, channel, sample), for
-- offline analysis and the historical scope view. High-rate raw data
-- lives on the bus; only a decimated copy lands here.
CREATE TABLE IF NOT EXISTS emg_downsampled (
    t           TIMESTAMPTZ       NOT NULL,
    patient_id  TEXT              NOT NULL,
    channel     SMALLINT          NOT NULL,
    value       REAL              NOT NULL
);
SELECT create_hypertable('emg_downsampled', by_range('t'), if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS ix_emg_downsampled_patient_t
    ON emg_downsampled (patient_id, t DESC);

-- One row per analysis window's feature vector (Hudgins features).
CREATE TABLE IF NOT EXISTS feature_vectors (
    t                  TIMESTAMPTZ NOT NULL,
    patient_id         TEXT        NOT NULL,
    window_id          BIGINT      NOT NULL,
    window_ms          INT         NOT NULL,
    hop_ms             INT         NOT NULL,
    num_channels       SMALLINT    NOT NULL,
    feats_per_channel  SMALLINT    NOT NULL,
    feats              REAL[]      NOT NULL
);
SELECT create_hypertable('feature_vectors', by_range('t'), if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS ix_feature_vectors_patient_t
    ON feature_vectors (patient_id, t DESC);

-- One row per decoded intent event.
CREATE TABLE IF NOT EXISTS intent_events (
    t                     TIMESTAMPTZ NOT NULL,
    patient_id            TEXT        NOT NULL,
    window_id             BIGINT      NOT NULL,
    grasp_class           TEXT        NOT NULL,
    confidence            REAL        NOT NULL,
    model_version         TEXT        NOT NULL,
    feature_latency_ms    REAL,
    inference_latency_ms  REAL
);
SELECT create_hypertable('intent_events', by_range('t'), if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS ix_intent_events_patient_t
    ON intent_events (patient_id, t DESC);

-- Per-stage latency spans, keyed by pipeline stage, for the end-to-end
-- latency budget dashboard (CLAUDE.md sec. 2.4).
CREATE TABLE IF NOT EXISTS latency_spans (
    t           TIMESTAMPTZ NOT NULL,
    patient_id  TEXT        NOT NULL,
    window_id   BIGINT      NOT NULL,
    stage       TEXT        NOT NULL,  -- 'acquisition' | 'transport' | 'feature' | 'inference' | 'actuate' | 'render'
    latency_ms  REAL        NOT NULL
);
SELECT create_hypertable('latency_spans', by_range('t'), if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS ix_latency_spans_patient_stage_t
    ON latency_spans (patient_id, stage, t DESC);

-- Retention: this is dev/sim data — keep 7 days by default.
SELECT add_retention_policy('emg_downsampled', INTERVAL '7 days', if_not_exists => TRUE);
SELECT add_retention_policy('feature_vectors', INTERVAL '7 days', if_not_exists => TRUE);
SELECT add_retention_policy('intent_events', INTERVAL '7 days', if_not_exists => TRUE);
SELECT add_retention_policy('latency_spans', INTERVAL '7 days', if_not_exists => TRUE);
