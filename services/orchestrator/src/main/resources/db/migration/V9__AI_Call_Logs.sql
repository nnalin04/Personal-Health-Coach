-- V9: AI call observability
-- Captures provider/endpoint latency, success/fallback, and token/cost metadata.

CREATE TABLE IF NOT EXISTS ai_call_logs (
    id              BIGSERIAL PRIMARY KEY,
    user_id         BIGINT REFERENCES users(id) ON DELETE SET NULL,
    task_type       VARCHAR(64)  NOT NULL,
    provider        VARCHAR(64)  NOT NULL DEFAULT 'ai-engine',
    model           VARCHAR(128),
    endpoint        VARCHAR(128) NOT NULL,
    success         BOOLEAN      NOT NULL,
    fallback_used   BOOLEAN      NOT NULL DEFAULT FALSE,
    status_code     INTEGER,
    latency_ms      INTEGER      NOT NULL,
    input_tokens    INTEGER,
    output_tokens   INTEGER,
    estimated_cost  NUMERIC(12, 6),
    error_message   TEXT,
    metadata        JSONB,
    created_at      TIMESTAMP    NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_call_logs_created_at
    ON ai_call_logs(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ai_call_logs_task_created
    ON ai_call_logs(task_type, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ai_call_logs_provider_created
    ON ai_call_logs(provider, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_ai_call_logs_user_created
    ON ai_call_logs(user_id, created_at DESC);
