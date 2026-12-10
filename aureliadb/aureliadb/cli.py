"""Ergonomic `lia` CLI for AureliaDB (Lineage & Invariant Archive).

Examples:
  lia ingest --repo /path/to/repo --ll-file /path/to/LL.md
  lia overview
  lia search "medulloblastoma transductive scaling"
  lia similar D245
  lia graph "MATCH (e:Experiment)-[:TESTED_ON]->(c:Cohort) RETURN e.id, e.outcome_class, c.id LIMIT 10"
  lia sql "SELECT * FROM v_oreo_outcome_balance"
  lia stats --kind full
  lia oreo --limit 15
  lia card D245
  lia rerun D245 --mode offline_verifier
  lia mcp
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .db import AureliaDB
from .ingest import bootstrap_from_parquet, ingest_repository
from .mcp_server import serve_stdio


def _default_data_dir() -> Path:
    return Path(os.environ.get("AURELIADB_DATA_DIR", str(Path(__file__).resolve().parent.parent / "data")))


def _print_json(obj) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="lia",
        description="AureliaDB (LiaDB) — Multimodal Biological Research Database (DuckDB VSS+FTS + Kuzu Cypher + cal_lens + OREO + MCP)",
    )
    ap.add_argument("--data-dir", default=str(_default_data_dir()), help="Directory storing aurelia.lia.duckdb & aurelia.lia.kuzu")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ing = sub.add_parser("ingest", help="Ingest git repository experiments, sim/ scripts, and LL.md into AureliaDB")
    p_ing.add_argument("--repo", required=True, help="Path to source git repository")
    p_ing.add_argument("--ll-file", required=True, help="Path to LL.md lessons learned register")
    p_ing.add_argument("--catalog", default="", help="Optional path to CATALOG.json")

    sub.add_parser("bootstrap", help="Rebuild DuckDB (HNSW+FTS+views) and Kuzu Cypher graph strictly from open Parquet files")

    sub.add_parser("overview", help="Show database counts and O.R.E.O. positive/null/falsified balance")

    p_s = sub.add_parser("search", help="Hybrid HNSW vector + BM25 search across experiments and lessons")
    p_s.add_argument("query", help="Search query")
    p_s.add_argument("--top-k", type=int, default=8)
    p_s.add_argument("--outcome", default=None, help="Optional outcome_class filter (POSITIVE, NULL, FALSIFIED, RECOVERY, ...)")

    p_sim = sub.add_parser("similar", help="Find nearest neighboring experiments in 128-D scientific embedding space")
    p_sim.add_argument("exp_id", help="Reference experiment ID (e.g. D245)")
    p_sim.add_argument("--top-k", type=int, default=8)

    p_g = sub.add_parser("graph", help="Run a read-only Cypher traversal on the Kuzu biological knowledge graph")
    p_g.add_argument("cypher", help="Cypher query")

    p_sql = sub.add_parser("sql", help="Run a read-only DuckDB analytical SQL query")
    p_sql.add_argument("query", help="SQL query")

    p_st = sub.add_parser("stats", help="Run cal_lens (Calibration Lens) statistical meta-analyses")
    p_st.add_argument("--kind", default="full", choices=["full", "baseline_illusion", "random_panels", "transductive", "conformal"])

    p_or = sub.add_parser("oreo", help="Show O.R.E.O. falsified-and-null first registry")
    p_or.add_argument("--limit", type=int, default=15)

    p_c = sub.add_parser("card", help="Show complete experiment dossier + graph neighborhood + rerun receipts")
    p_c.add_argument("exp_id", help="Experiment ID (e.g. D245)")

    p_rr = sub.add_parser("rerun", help="Retrieve and deterministically rerun an experiment verifier or selftest")
    p_rr.add_argument("exp_id", help="Experiment ID (e.g. D245, D234, D235)")
    p_rr.add_argument("--mode", default="offline_verifier", choices=["offline_verifier", "live_verifier", "selftest"])
    p_rr.add_argument("--repo", default="", help="Optional override path to source git repository")

    p_log = sub.add_parser("log", help="Log a new biological experiment (positive, null, or falsified)")
    p_log.add_argument("--exp-id", required=True)
    p_log.add_argument("--title", required=True)
    p_log.add_argument("--headline", required=True)
    p_log.add_argument("--cohorts", required=True, help="Comma-separated cohort IDs")
    p_log.add_argument("--modalities", required=True, help="Comma-separated modalities")
    p_log.add_argument("--methods", required=True, help="Comma-separated methods")
    p_log.add_argument("--outcome", default=None)
    p_log.add_argument("--opposite", default="")
    p_log.add_argument("--n-samples", type=int, default=0)
    p_log.add_argument("--delta", type=float, default=None)
    p_log.add_argument("--p-boot", type=float, default=None)
    p_log.add_argument("--random-share", type=float, default=None)

    p_pq = sub.add_parser("export-parquet", help="Export all tables to ZSTD-compressed columnar Parquet files")
    p_pq.add_argument("--dest", default="")

    sub.add_parser("mcp", help="Start stdio JSON-RPC 2.0 MCP server for AI agents")

    ns = ap.parse_args(argv)
    data_dir = Path(ns.data_dir)

    if ns.cmd == "ingest":
        res = ingest_repository(
            db_path=data_dir / "aurelia.lia.duckdb",
            kuzu_path=data_dir / "aurelia.lia.kuzu",
            parquet_dir=data_dir / "parquet",
            repo_path=Path(ns.repo),
            ll_path=Path(ns.ll_file),
            catalog_path=Path(ns.catalog) if ns.catalog else None,
        )
        _print_json(res)
        return 0

    if ns.cmd == "bootstrap":
        _print_json(bootstrap_from_parquet(data_dir))
        return 0

    if ns.cmd == "mcp":
        serve_stdio(data_dir)
        return 0

    read_only = ns.cmd not in ("rerun", "log", "export-parquet")
    with AureliaDB(data_dir, read_only=read_only) as db:
        if ns.cmd == "overview":
            _print_json(db.overview())
        elif ns.cmd == "search":
            _print_json(db.hybrid_search(ns.query, top_k=ns.top_k, outcome_filter=ns.outcome))
        elif ns.cmd == "similar":
            _print_json(db.similar_experiments(ns.exp_id, top_k=ns.top_k))
        elif ns.cmd == "graph":
            _print_json(db.cypher(ns.cypher))
        elif ns.cmd == "sql":
            _print_json(db.sql(ns.query, allow_write=False))
        elif ns.cmd == "stats":
            _print_json(db.cal_lens(ns.kind))
        elif ns.cmd == "oreo":
            _print_json(db.oreo_falsified_first(limit=ns.limit))
        elif ns.cmd == "card":
            _print_json(db.experiment_card(ns.exp_id))
        elif ns.cmd == "rerun":
            res = db.rerun(ns.exp_id, mode=ns.mode, repo_path=Path(ns.repo) if ns.repo else None)
            _print_json(res)
            return 0 if res["passed"] else 1
        elif ns.cmd == "log":
            res = db.log_experiment(
                exp_id=ns.exp_id,
                title=ns.title,
                headline=ns.headline,
                cohorts=[x.strip() for x in ns.cohorts.split(",") if x.strip()],
                modalities=[x.strip() for x in ns.modalities.split(",") if x.strip()],
                methods=[x.strip() for x in ns.methods.split(",") if x.strip()],
                outcome_class=ns.outcome,
                opposite_findings=ns.opposite,
                n_samples=ns.n_samples,
                delta_vs_baseline=ns.delta,
                p_boot=ns.p_boot,
                random_panel_share_pct=ns.random_share,
            )
            _print_json(res)
        elif ns.cmd == "export-parquet":
            _print_json(db.export_parquet(Path(ns.dest) if ns.dest else None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
