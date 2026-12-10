-- AureliaDB (LiaDB) Server Scale-Out Mirror: PostgreSQL 17 + pgvector + Apache AGE
-- Mirrors aureliadb/schema.py + Kuzu graph for multi-researcher concurrent deployments.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS age;
LOAD 'age';
SET search_path = ag_catalog, "$user", public;

SELECT create_graph('aurelia_lia_graph');

CREATE TABLE IF NOT EXISTS cohorts (
    cohort_id TEXT PRIMARY KEY,
    name TEXT,
    cancer_type TEXT,
    source_repo TEXT,
    citation TEXT,
    pmid TEXT,
    n_samples INTEGER,
    modalities_json JSONB,
    is_restricted_holdout BOOLEAN DEFAULT FALSE,
    first_seen_exp TEXT
);

CREATE TABLE IF NOT EXISTS experiments (
    exp_id TEXT PRIMARY KEY,
    exp_num INTEGER,
    wave INTEGER,
    slug TEXT,
    title TEXT,
    date_str TEXT,
    branch TEXT,
    git_commit TEXT,
    outcome_class TEXT NOT NULL,
    oreo_score INTEGER NOT NULL CHECK (oreo_score BETWEEN 0 AND 4),
    oreo_tier TEXT NOT NULL,
    is_positive BOOLEAN,
    is_falsified_or_null BOOLEAN,
    cohort_ids_json JSONB,
    modalities_json JSONB,
    methods_json JSONB,
    n_samples INTEGER,
    headline TEXT,
    opposite_findings TEXT,
    primary_delta_vs_baseline DOUBLE PRECISION,
    primary_p_boot DOUBLE PRECISION,
    random_panel_share_pct DOUBLE PRECISION,
    transductive_delta DOUBLE PRECISION,
    conformal_w_ratio DOUBLE PRECISION,
    json_sha256 TEXT,
    verifier_sha256 TEXT,
    embedding vector(128)
);

CREATE INDEX IF NOT EXISTS idx_pg_exp_hnsw
    ON experiments USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS contrasts (
    contrast_id TEXT PRIMARY KEY,
    exp_id TEXT REFERENCES experiments(exp_id),
    cohort_id TEXT,
    endpoint TEXT,
    arm_name TEXT,
    baseline_name TEXT,
    metric_name TEXT,
    arm_value DOUBLE PRECISION,
    baseline_value DOUBLE PRECISION,
    delta DOUBLE PRECISION,
    ci_low DOUBLE PRECISION,
    ci_high DOUBLE PRECISION,
    p_boot DOUBLE PRECISION,
    q_bh DOUBLE PRECISION,
    is_transductive BOOLEAN DEFAULT FALSE,
    is_control BOOLEAN DEFAULT FALSE,
    random_share_pct DOUBLE PRECISION,
    flagged_335 BOOLEAN DEFAULT FALSE,
    note TEXT
);

CREATE TABLE IF NOT EXISTS lessons (
    lesson_id TEXT PRIMARY KEY,
    lesson_num INTEGER,
    title TEXT,
    what_happened TEXT,
    rule_text TEXT,
    verification TEXT,
    transfer_tier TEXT,
    linked_exps_json JSONB,
    embedding vector(128)
);

CREATE INDEX IF NOT EXISTS idx_pg_lesson_hnsw
    ON lessons USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS scripts (
    script_id TEXT PRIMARY KEY,
    exp_id TEXT,
    kind TEXT,
    rel_path TEXT,
    branch TEXT,
    git_commit TEXT,
    sha256 TEXT NOT NULL,
    line_count INTEGER,
    has_selftest BOOLEAN DEFAULT FALSE,
    has_repro_gate BOOLEAN DEFAULT FALSE,
    requires_owner_gate BOOLEAN DEFAULT FALSE,
    source_code TEXT,
    command_template TEXT
);

CREATE TABLE IF NOT EXISTS experiment_runs (
    run_id TEXT PRIMARY KEY,
    exp_id TEXT REFERENCES experiments(exp_id),
    script_id TEXT REFERENCES scripts(script_id),
    mode TEXT,
    ran_at TIMESTAMPTZ DEFAULT NOW(),
    exit_code INTEGER,
    passed BOOLEAN,
    duration_ms DOUBLE PRECISION,
    sha256_verified BOOLEAN,
    max_diff DOUBLE PRECISION,
    stdout_excerpt TEXT,
    stderr_excerpt TEXT,
    agent_actor TEXT DEFAULT 'lia-runner'
);

CREATE OR REPLACE VIEW v_oreo_outcome_balance AS
SELECT
    outcome_class,
    COUNT(*) AS n_experiments,
    ROUND(AVG(oreo_score)::numeric, 2) AS avg_oreo_score,
    SUM(CASE WHEN oreo_tier = 'OREO-4' THEN 1 ELSE 0 END) AS n_oreo_4
FROM experiments
GROUP BY outcome_class
ORDER BY n_experiments DESC;
