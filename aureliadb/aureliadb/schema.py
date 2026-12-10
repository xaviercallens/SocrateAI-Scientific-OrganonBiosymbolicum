"""DuckDB 2.0 schema for AureliaDB (Relational + HNSW Vector + BM25 FTS + OREO & cal_lens views)."""
from __future__ import annotations

import duckdb

EMBED_DIM = 128

SCHEMA_SQL = f"""
-- Metadata & schema lineage header (LIA-OREO-v1)
CREATE TABLE IF NOT EXISTS aurelia_meta (
    key VARCHAR PRIMARY KEY,
    value VARCHAR,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Biological cohorts & external public datasets
CREATE TABLE IF NOT EXISTS cohorts (
    cohort_id VARCHAR PRIMARY KEY,
    name VARCHAR,
    cancer_type VARCHAR,
    source_repo VARCHAR,
    citation VARCHAR,
    pmid VARCHAR,
    n_samples INTEGER,
    modalities_json VARCHAR,
    is_restricted_holdout BOOLEAN DEFAULT FALSE,
    first_seen_exp VARCHAR
);

-- Experiments (D1..D245+ and any newly logged research runs)
-- Stores positive, null, falsified, recovery, mixed, proposal, and formal proofs equally.
CREATE TABLE IF NOT EXISTS experiments (
    exp_id VARCHAR PRIMARY KEY,
    exp_num INTEGER,
    wave INTEGER,
    slug VARCHAR,
    title VARCHAR,
    date_str VARCHAR,
    branch VARCHAR,
    git_commit VARCHAR,
    rule_commit_seen VARCHAR,
    status VARCHAR,
    outcome_class VARCHAR,
    oreo_score INTEGER,
    oreo_tier VARCHAR,
    oreo_observed BOOLEAN,
    oreo_reproducible BOOLEAN,
    oreo_evaluated BOOLEAN,
    oreo_open BOOLEAN,
    is_positive BOOLEAN,
    is_falsified_or_null BOOLEAN,
    cohort_ids_json VARCHAR,
    modalities_json VARCHAR,
    methods_json VARCHAR,
    n_samples INTEGER,
    seed BIGINT,
    headline VARCHAR,
    opposite_findings VARCHAR,
    feedback_read VARCHAR,
    primary_delta_vs_baseline DOUBLE,
    primary_p_boot DOUBLE,
    random_panel_share_pct DOUBLE,
    transductive_delta DOUBLE,
    conformal_w_ratio DOUBLE,
    facts_path VARCHAR,
    psv_path VARCHAR,
    json_path VARCHAR,
    json_sha256 VARCHAR,
    verifier_sha256 VARCHAR,
    full_text VARCHAR,
    embedding FLOAT[{EMBED_DIM}]
);

-- Structured model-vs-baseline contrasts & statistical tests (for cal_lens meta-analysis)
CREATE TABLE IF NOT EXISTS contrasts (
    contrast_id VARCHAR PRIMARY KEY,
    exp_id VARCHAR,
    cohort_id VARCHAR,
    endpoint VARCHAR,
    arm_name VARCHAR,
    baseline_name VARCHAR,
    metric_name VARCHAR,
    arm_value DOUBLE,
    baseline_value DOUBLE,
    delta DOUBLE,
    ci_low DOUBLE,
    ci_high DOUBLE,
    p_boot DOUBLE,
    q_bh DOUBLE,
    is_transductive BOOLEAN DEFAULT FALSE,
    is_control BOOLEAN DEFAULT FALSE,
    random_share_pct DOUBLE,
    flagged_335 BOOLEAN DEFAULT FALSE,
    note VARCHAR
);

-- Granular PSV metric ledger (primary metrics + matched random null control draws)
CREATE TABLE IF NOT EXISTS metrics_psv (
    row_uid BIGINT,
    exp_id VARCHAR,
    section VARCHAR,
    scope VARCHAR,
    arm VARCHAR,
    metric VARCHAR,
    value_num DOUBLE,
    value_text VARCHAR,
    ref_or_draw VARCHAR,
    status_or_flag VARCHAR,
    is_control BOOLEAN DEFAULT FALSE
);

-- Living Lessons Learned register (LL-1..LL-39+) with embeddings for semantic recall
CREATE TABLE IF NOT EXISTS lessons (
    lesson_id VARCHAR PRIMARY KEY,
    lesson_num INTEGER,
    title VARCHAR,
    what_happened VARCHAR,
    rule_text VARCHAR,
    verification VARCHAR,
    transfer_tier VARCHAR,
    linked_exps_json VARCHAR,
    embedding FLOAT[{EMBED_DIM}]
);

-- Runnable scripts & embedded verifiers for agent retrieval and deterministic reruns
CREATE TABLE IF NOT EXISTS scripts (
    script_id VARCHAR PRIMARY KEY,
    exp_id VARCHAR,
    kind VARCHAR,              -- 'embedded_verifier' | 'sim_script' | 'registered_runner'
    rel_path VARCHAR,
    branch VARCHAR,
    git_commit VARCHAR,
    sha256 VARCHAR,
    line_count INTEGER,
    has_selftest BOOLEAN DEFAULT FALSE,
    has_repro_gate BOOLEAN DEFAULT FALSE,
    requires_owner_gate BOOLEAN DEFAULT FALSE,
    source_code VARCHAR,
    command_template VARCHAR
);

-- Immutable audit trail of every agent rerun / verification executed through AureliaDB
CREATE TABLE IF NOT EXISTS experiment_runs (
    run_id VARCHAR PRIMARY KEY,
    exp_id VARCHAR,
    script_id VARCHAR,
    mode VARCHAR,              -- 'offline_verifier' | 'live_verifier' | 'selftest' | 'reproduce_only'
    ran_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    exit_code INTEGER,
    passed BOOLEAN,
    duration_ms DOUBLE,
    sha256_verified BOOLEAN,
    max_diff DOUBLE,
    stdout_excerpt VARCHAR,
    stderr_excerpt VARCHAR,
    agent_actor VARCHAR DEFAULT 'lia-runner'
);

-- Knowledge graph edge mirror in SQL (synced 1:1 with Kuzu Cypher graph)
CREATE TABLE IF NOT EXISTS graph_edges (
    edge_id VARCHAR PRIMARY KEY,
    src_type VARCHAR,
    src_id VARCHAR,
    rel_type VARCHAR,
    dst_type VARCHAR,
    dst_id VARCHAR,
    weight DOUBLE DEFAULT 1.0,
    meta_json VARCHAR
);

-- Optional bundled immutable artifact payloads (JSON/PSV) for zero-repo standalone reruns
CREATE TABLE IF NOT EXISTS artifact_blobs (
    blob_id VARCHAR PRIMARY KEY,
    exp_id VARCHAR,
    filename VARCHAR,
    sha256 VARCHAR,
    content VARCHAR
);

-- =============================================================================
-- O.R.E.O. & cal_lens (Calibration Lens) Analytical Views
-- =============================================================================

-- O.R.E.O. outcome balance: positive vs null vs falsified vs recovery
CREATE OR REPLACE VIEW v_oreo_outcome_balance AS
SELECT
    outcome_class,
    COUNT(*) AS n_experiments,
    ROUND(100.0 * COUNT(*) / NULLIF((SELECT COUNT(*) FROM experiments), 0), 2) AS pct_share,
    ROUND(AVG(oreo_score), 2) AS avg_oreo_score,
    SUM(CASE WHEN oreo_tier = 'OREO-4' THEN 1 ELSE 0 END) AS n_oreo_4
FROM experiments
GROUP BY outcome_class
ORDER BY n_experiments DESC;

-- O.R.E.O. falsified-and-null first registry (prevents repeating failed hypotheses)
CREATE OR REPLACE VIEW v_oreo_falsified_registry AS
SELECT
    exp_id,
    date_str,
    outcome_class,
    oreo_tier,
    cohort_ids_json,
    primary_delta_vs_baseline,
    primary_p_boot,
    random_panel_share_pct,
    headline,
    opposite_findings
FROM experiments
WHERE outcome_class IN ('FALSIFIED', 'NULL', 'RECOVERY')
ORDER BY exp_num DESC;

-- cal_lens: Plain-baseline contrast summary across cohorts and endpoints
CREATE OR REPLACE VIEW v_cal_lens_baseline_summary AS
SELECT
    exp_id,
    cohort_id,
    endpoint,
    arm_name,
    baseline_name,
    metric_name,
    arm_value,
    baseline_value,
    delta,
    ci_low,
    ci_high,
    p_boot,
    q_bh,
    CASE
        WHEN delta > 0 AND (p_boot IS NOT NULL AND p_boot < 0.05) THEN 'BEATS_BASELINE'
        WHEN delta < 0 AND (p_boot IS NOT NULL AND p_boot < 0.05) THEN 'WORSE_THAN_BASELINE'
        ELSE 'NULL_OR_TIE'
    END AS baseline_verdict
FROM contrasts
WHERE is_control = FALSE AND is_transductive = FALSE;

-- cal_lens: Inductive vs transductive transfer shifts (03-1 / LL-39)
CREATE OR REPLACE VIEW v_cal_lens_transductive_audit AS
SELECT
    exp_id,
    cohort_id,
    endpoint,
    arm_name,
    metric_name,
    arm_value AS transductive_val,
    baseline_value AS inductive_val,
    delta AS trans_minus_ind,
    p_boot,
    note
FROM contrasts
WHERE is_transductive = TRUE
ORDER BY ABS(delta) DESC;

-- cal_lens: Matched random panel #335 illusion audit
CREATE OR REPLACE VIEW v_cal_lens_random_panel_audit AS
SELECT
    exp_id,
    cohort_id,
    endpoint,
    arm_name,
    arm_value AS curated_score,
    baseline_value AS random_mean,
    random_share_pct,
    flagged_335,
    p_boot AS p_empirical
FROM contrasts
WHERE random_share_pct IS NOT NULL
ORDER BY random_share_pct DESC;
"""


def init_duckdb_schema(con: duckdb.DuckDBPyConnection) -> None:
    """Load VSS + FTS extensions and initialize all AureliaDB tables and views."""
    con.execute("INSTALL vss; LOAD vss;")
    con.execute("INSTALL fts; LOAD fts;")
    con.execute("SET hnsw_enable_experimental_persistence = true;")
    con.execute(SCHEMA_SQL)


def rebuild_indexes(con: duckdb.DuckDBPyConnection) -> None:
    """(Re)build HNSW cosine vector indexes and BM25 full-text indexes."""
    con.execute("LOAD vss; LOAD fts;")
    con.execute("SET hnsw_enable_experimental_persistence = true;")
    for idx in ("idx_exp_emb_hnsw", "idx_lesson_emb_hnsw"):
        con.execute(f"DROP INDEX IF EXISTS {idx};")
    exp_cnt = con.execute("SELECT COUNT(*) FROM experiments WHERE embedding IS NOT NULL").fetchone()[0]
    if exp_cnt > 0:
        con.execute(
            "CREATE INDEX idx_exp_emb_hnsw ON experiments USING HNSW (embedding) WITH (metric = 'cosine');"
        )
        con.execute(
            "PRAGMA create_fts_index('experiments', 'exp_id', 'title', 'headline', 'opposite_findings', 'full_text', overwrite=1);"
        )
    les_cnt = con.execute("SELECT COUNT(*) FROM lessons WHERE embedding IS NOT NULL").fetchone()[0]
    if les_cnt > 0:
        con.execute(
            "CREATE INDEX idx_lesson_emb_hnsw ON lessons USING HNSW (embedding) WITH (metric = 'cosine');"
        )
        con.execute(
            "PRAGMA create_fts_index('lessons', 'lesson_id', 'title', 'what_happened', 'rule_text', overwrite=1);"
        )
