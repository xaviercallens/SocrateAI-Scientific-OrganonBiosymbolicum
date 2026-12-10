# AureliaDB (`LiaDB`) v1.0.0 — Open Scientific Dataset Card

*In tribute to Aurelia Callens (Lia / Oreo), aspiring biology researcher.*

## Summary
**AureliaDB v1.0.0** is an open, reproducible, multimodal scientific dataset and database snapshot capturing **248 computational biology and ML research experiments** (`D1`–`D246`, plus merged GPU CellGemma blend studies `CG_BLEND_K562` and `CG_BLEND_JURKAT`), **67 biological cohorts**, **175,851 granular metric & matched-random-null rows**, **267 structured statistical contrasts**, **43 living methodological lessons (`LL-1`–`LL-43`)**, **275 SHA-256-hashed runnable scripts/verifiers**, and **2,501 knowledge-graph edges**.

Crucially, **AureliaDB treats null, falsified, and literature-recovery results as first-class records** alongside genuine positive findings under the **O.R.E.O.** (*Observed · Reproducible · Evaluated · Open*) evidence standard — allowing both human researchers and autonomous AI agents to inspect what failed, verify what worked, avoid repeating refuted hypotheses, run cross-study meta-analyses (`cal_lens`), and deterministically rerun bundled verifiers and self-tests.

## Open Storage Formats Included in v1.0.0
1. **Apache Parquet (`data/parquet/*.parquet`, ZSTD-compressed, ~3.3 MB total):** 100% engine-agnostic columnar tables (`experiments`, `cohorts`, `contrasts`, `metrics_psv`, `lessons`, `scripts`, `graph_edges`, `artifact_blobs`) readable directly from DuckDB, Polars, pandas, R (`arrow`), or Spark.
2. **DuckDB 2.0 Snapshot (`data/aurelia.lia.duckdb`, ~17 MB):** Pre-indexed with persisted HNSW cosine vector similarity (`vss`), BM25 full-text search (`fts`), and `v_oreo_*` / `v_cal_lens_*` analytical views.
3. **Zero-Lock-In Bootstrap (`lia bootstrap`):** Rebuilds both `aurelia.lia.duckdb` and the embedded **Kuzu 0.11 Cypher property graph (`aurelia.lia.kuzu`)** strictly from `data/parquet/` + `data/embedder.json` in `< 5` seconds on any OS.
4. **Cryptographic Integrity (`data/manifest.json`):** SHA-256 checksums and row counts for every published file.

## Scope, Ethics & Limitations
- **Exploratory research only:** No clinical, diagnostic, prognostic, or therapeutic recommendations.
- **Public non-identifiable source metadata only:** All biological metrics summarize public open-access cohorts (cBioPortal, NCBI GEO, Perturb-seq public screens, DepMap, GTEx). Zero restricted or private patient-level data and zero held-out outcomes (`04-2`) are included.
- **Model-assisted provenance:** Individual experiments were produced and audited through a closed-loop multi-agent workflow (Antigravity + Claude Code + zero-context Goldfish review) and are marked explicitly as exploratory (`not human-checked`).
- **License:** MIT (`LICENSE`).
