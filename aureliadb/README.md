# AureliaDB (`LiaDB`) v1.0.0

> **A**nalytical **U**nified **R**esearch **E**ngine for **L**ineage, **I**nvariants & **A**ssays  
> *In tribute to Aurelia, aspiring biology researcher.*

**AureliaDB** (CLI shorthand: **`lia`** — *Lineage & Invariant Archive*) is an open-source, agent-native **multimodal scientific database** built for computational biology, oncology multi-omics, and reproducible ML research.

It ships **pre-populated (`v1.0.0`)** with **248 real experiments** (`D1`–`D246`, plus merged GPU CellGemma blend studies `CG_BLEND_K562` and `CG_BLEND_JURKAT`), **67 public cohorts**, **175,851 granular metric & matched-random-null rows**, **267 structured contrasts**, **43 living methodological lessons (`LL-1`–`LL-43`)**, **275 SHA-256-hashed runnable scripts/verifiers**, and **2,501 knowledge-graph edges** — giving human researchers and autonomous AI agents immediate access to **positive, null, falsified, and recovery results alike**.

See [`DATASET_CARD.md`](./DATASET_CARD.md) and [`data/manifest.json`](./data/manifest.json) for full provenance and SHA-256 integrity receipts.

---

## Why This Open-Source Stack?

| Layer | Open-Source Engine | Role in AureliaDB |
| :--- | :--- | :--- |
| **Columnar OLAP + Open Lakehouse** | **DuckDB 2.0 + ZSTD Apache Parquet** (MIT) | Sub-50 ms SQL over 175k+ metric/null rows; zero daemon; engine-agnostic Parquet snapshot (`~3.3 MB` in `data/parquet/`) directly readable from DuckDB, Polars, pandas, R, or Spark. |
| **Vector Similarity + Hybrid Search** | **DuckDB `vss` (HNSW cosine) + `fts` (BM25)** | 128-D Hybrid Scientific Embeddings (`96-D` deterministic TF-IDF SVD + `32-D` statistical signature vector) fused via Reciprocal Rank Fusion (`rrf_fuse`) with zero API keys, plus pluggable `EmbedderProtocol`. |
| **Biological Knowledge Graph** | **Kuzu 0.11 (Embedded Cypher)** (MIT) | Native Cypher property graph linking `Experiment`, `Cohort`, `Modality`, `Method`, `Outcome`, `Lesson`, and `Script` across 7 edge types (`TESTED_ON`, `USES_MODALITY`, `APPLIES_METHOD`, `YIELDED`, `DISTILLED_LESSON`, `VERIFIED_BY`, `REFERENCES_EXP`). Auto-rebuilds from Parquet/DuckDB on first use. |
| **Integrity Ledger (`O.R.E.O.`)** | `aureliadb/oreo_ledger.py` | **O**bserved · **R**eproducible · **E**valuated · **O**pen (`OREO-0`..`OREO-4`), storing `POSITIVE`, `RECOVERY`, `MIXED`, `NULL`, `FALSIFIED`, `PROPOSAL_UNRUN`, and `FORMAL_PROOF` outcomes equally. |
| **Statistical Engine (`cal_lens`)** | `aureliadb/cal_lens.py` | *Calibration Lens* — 10,000-draw paired bootstrap, DerSimonian-Laird random-effects meta-analysis (`I^2`), Benjamini-Hochberg FDR, baseline-illusion audit, `#335` random-panel audit, `03-1` transductive-vs-inductive audit, and `24-4` conformal calibration audit. |
| **Deterministic Rerun Engine** | `aureliadb/runner.py` | Retrieves stored verifiers or `sim/` scripts, verifies SHA-256 parity, enforces `04-2`/`LL-37` hold-out guardrails (`HoldoutGuardError`), executes in a sandbox, and records immutable receipts in `experiment_runs`. |
| **Agent Access (MCP + CLI + SDK)** | `aureliadb/mcp_server.py` (`aurelia-mcp`) | Stdio JSON-RPC 2.0 MCP server exposing **9 agent tools** to Antigravity, Claude Code, Codex, and Gemini CLI. |
| **Optional Multi-User Lab Server** | `deploy/docker-compose.postgres.yml` | Mirror schema for concurrent lab servers using **PostgreSQL 17 + `pgvector` + Apache AGE**. |

---

## 1-Minute Quickstart (For Human Researchers & AI Agents)

No external repository or database server is required — everything runs directly from the shipped v1.0.0 snapshot:

```bash
# 0. Clone the public v1.0.0 release (or cd into aureliadb/)
git clone --branch release/aureliadb-v1.0.0 --single-branch https://github.com/xaviercallens/SocrateAI-Scientific-OrganonBiosymbolicum.git
cd SocrateAI-Scientific-OrganonBiosymbolicum/aureliadb

# 1. Rebuild local DuckDB (HNSW+FTS) & Kuzu Cypher graph from open Parquet (~4s, works on any OS)
uv run --project . lia bootstrap

# 2. Explore O.R.E.O. positive / null / falsified balance & overview
uv run --project . lia overview

# 3. Hybrid HNSW Vector + BM25 search across experiments and LL-1..LL-43 lessons
uv run --project . lia search "transductive scaling medulloblastoma lymphoma hospital shift" --top-k 5

# 4. Find nearest neighboring experiments in 128-D scientific space
uv run --project . lia similar D245 --top-k 5

# 5. Traverse the Kuzu Cypher biological knowledge graph
uv run --project . lia graph "MATCH (e:Experiment)-[:TESTED_ON]->(c:Cohort) WHERE e.outcome_class IN ['POSITIVE','FALSIFIED'] RETURN e.id, e.outcome_class, e.oreo_tier, c.id ORDER BY e.id DESC LIMIT 10;"

# 6. Run Calibration Lens (cal_lens) statistical meta-analyses
uv run --project . lia stats --kind full

# 7. Deterministically rerun bundled verifiers & self-tests (zero external repo required!)
uv run --project . lia rerun D245 --mode offline_verifier
uv run --project . lia rerun D246 --mode offline_verifier
uv run --project . lia rerun D234 --mode selftest
uv run --project . lia rerun D235 --mode selftest

# 8. Run the human & MCP agent example scripts
uv run --project . python examples/01_human_researcher_quickstart.py
uv run --project . python examples/02_agent_mcp_quickstart.py
```

---

## Connecting AI Agents via MCP (`aurelia-mcp`)

Add [`deploy/mcp_client_config.json`](./deploy/mcp_client_config.json) to **Antigravity, Claude Code, Codex, or Gemini CLI**:

```json
{
  "mcpServers": {
    "aureliadb": {
      "command": "uv",
      "args": ["run", "--project", "/path/to/aureliadb", "aurelia-mcp", "--data-dir", "/path/to/aureliadb/data"]
    }
  }
}
```

**9 Exposed MCP Tools:** `aurelia_overview`, `aurelia_hybrid_search`, `aurelia_similar_experiments`, `aurelia_sql_query`, `aurelia_graph_cypher`, `aurelia_experiment_card`, `aurelia_cal_lens_stats`, `aurelia_rerun_experiment`, and `aurelia_log_experiment`.

---

## Re-Ingesting Fresh Research Waves
```bash
uv run --project . lia ingest \
  --repo /path/to/SocrateAI-Scientific-Oncology-Epigenetics \
  --ll-file /path/to/LL.md \
  --catalog /path/to/CATALOG.json
```

*Exploratory research software and open scientific archive (MIT License). Contains zero clinical, diagnostic, prognostic, or therapeutic claims and zero restricted held-out patient outcomes.*
