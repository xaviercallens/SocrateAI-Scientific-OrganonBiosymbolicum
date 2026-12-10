"""Stdio JSON-RPC 2.0 MCP Server for AureliaDB (`aurelia-mcp` / `lia mcp`).

Exposes 9 agent-native tools to Antigravity, Claude Code, Codex, and Gemini CLI:
  1. aurelia_overview             — DB counts, OREO outcome balance (positive/null/falsified)
  2. aurelia_hybrid_search        — HNSW Vector + BM25 FTS RRF search across experiments & lessons
  3. aurelia_similar_experiments  — 128-D cosine nearest neighbors of any experiment
  4. aurelia_sql_query            — Safe read-only OLAP SQL over DuckDB tables & OREO/cal_lens views
  5. aurelia_graph_cypher         — Safe read-only Cypher traversal over Kuzu biological graph
  6. aurelia_experiment_card      — Full structured dossier + graph neighborhood + rerun history
  7. aurelia_cal_lens_stats       — Run Calibration Lens statistical & meta-analysis audits
  8. aurelia_rerun_experiment     — Retrieve verified verifier/selftest script, execute & log receipt
  9. aurelia_log_experiment       — Log a new positive, null, or falsified biological experiment
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .db import AureliaDB

TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "aurelia_overview",
        "description": "Return AureliaDB (LiaDB) database statistics, counts across SQL/Vector/Graph tables, and the O.R.E.O. positive vs null vs falsified outcome balance.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "aurelia_hybrid_search",
        "description": "Search biological experiments and lessons learned using Reciprocal Rank Fusion of DuckDB HNSW cosine vector similarity and BM25 full-text search.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language biological or methodological query"},
                "top_k": {"type": "integer", "default": 8, "minimum": 1, "maximum": 50},
                "outcome_filter": {
                    "type": "string",
                    "enum": ["POSITIVE", "RECOVERY", "MIXED", "NULL", "FALSIFIED", "PROPOSAL_UNRUN", "FORMAL_PROOF"],
                    "description": "Optional filter to restrict search to positive, null, falsified, or recovery results",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "aurelia_similar_experiments",
        "description": "Find nearest neighboring experiments in 128-D scientific embedding space (text + statistical signature) via DuckDB HNSW cosine index.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "exp_id": {"type": "string", "description": "Experiment identifier (e.g. D245, D243)"},
                "top_k": {"type": "integer", "default": 8, "minimum": 1, "maximum": 30},
            },
            "required": ["exp_id"],
        },
    },
    {
        "name": "aurelia_sql_query",
        "description": "Execute a safe read-only DuckDB analytical SQL query across experiments, cohorts, contrasts, metrics_psv, lessons, scripts, experiment_runs, and v_oreo_* / v_cal_lens_* views.",
        "inputSchema": {
            "type": "object",
            "properties": {"sql": {"type": "string", "description": "Read-only SELECT / WITH / DESCRIBE / SHOW SQL query"}},
            "required": ["sql"],
        },
    },
    {
        "name": "aurelia_graph_cypher",
        "description": "Execute a safe read-only Cypher traversal on the Kuzu biological knowledge graph (Nodes: Experiment, Cohort, Modality, Method, Outcome, Lesson, Script; Edges: TESTED_ON, USES_MODALITY, APPLIES_METHOD, YIELDED, DISTILLED_LESSON, VERIFIED_BY, REFERENCES_EXP).",
        "inputSchema": {
            "type": "object",
            "properties": {"cypher": {"type": "string", "description": "Read-only MATCH ... RETURN ... Cypher query"}},
            "required": ["cypher"],
        },
    },
    {
        "name": "aurelia_experiment_card",
        "description": "Retrieve the complete scientific dossier for an experiment including O.R.E.O. integrity tier, contrasts, opposite findings, Kuzu graph neighborhood, and past rerun receipts.",
        "inputSchema": {
            "type": "object",
            "properties": {"exp_id": {"type": "string", "description": "Experiment identifier (e.g. D245)"}},
            "required": ["exp_id"],
        },
    },
    {
        "name": "aurelia_cal_lens_stats",
        "description": "Run Calibration Lens (cal_lens) statistical meta-analyses directly on stored experiments: baseline illusion, #335 matched random panels, 03-1 transductive vs inductive shifts, or 24-4 conformal width calibration.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {
                    "type": "string",
                    "enum": ["full", "baseline_illusion", "random_panels", "transductive", "conformal"],
                    "default": "full",
                }
            },
        },
    },
    {
        "name": "aurelia_rerun_experiment",
        "description": "Retrieve an experiment's stored verifier_script or sim/ script, verify its SHA-256 hash, execute deterministically in an isolated workspace (enforcing 04-2 holdout guard), and record an immutable receipt in experiment_runs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "exp_id": {"type": "string", "description": "Experiment ID (e.g. D245, D234, D235)"},
                "mode": {
                    "type": "string",
                    "enum": ["offline_verifier", "live_verifier", "selftest"],
                    "default": "offline_verifier",
                },
            },
            "required": ["exp_id"],
        },
    },
    {
        "name": "aurelia_log_experiment",
        "description": "Log a new biological experiment (positive, null, falsified, or recovery) with automatic O.R.E.O. scoring, 128-D vector indexing, and Kuzu knowledge graph synchronization.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "exp_id": {"type": "string"},
                "title": {"type": "string"},
                "headline": {"type": "string"},
                "cohorts": {"type": "array", "items": {"type": "string"}},
                "modalities": {"type": "array", "items": {"type": "string"}},
                "methods": {"type": "array", "items": {"type": "string"}},
                "outcome_class": {"type": "string"},
                "opposite_findings": {"type": "string"},
                "n_samples": {"type": "integer", "default": 0},
                "delta_vs_baseline": {"type": "number"},
                "p_boot": {"type": "number"},
                "random_panel_share_pct": {"type": "number"},
                "transductive_delta": {"type": "number"},
            },
            "required": ["exp_id", "title", "headline", "cohorts", "modalities", "methods"],
        },
    },
]


def dispatch_tool(db: AureliaDB, name: str, args: dict[str, Any]) -> Any:
    if name == "aurelia_overview":
        return db.overview()
    if name == "aurelia_hybrid_search":
        return db.hybrid_search(
            str(args["query"]),
            top_k=int(args.get("top_k", 8)),
            outcome_filter=args.get("outcome_filter"),
        )
    if name == "aurelia_similar_experiments":
        return db.similar_experiments(str(args["exp_id"]), top_k=int(args.get("top_k", 8)))
    if name == "aurelia_sql_query":
        return db.sql(str(args["sql"]), allow_write=False)
    if name == "aurelia_graph_cypher":
        return db.cypher(str(args["cypher"]))
    if name == "aurelia_experiment_card":
        return db.experiment_card(str(args["exp_id"]))
    if name == "aurelia_cal_lens_stats":
        return db.cal_lens(str(args.get("kind", "full")))
    if name == "aurelia_rerun_experiment":
        return db.rerun(str(args["exp_id"]), mode=str(args.get("mode", "offline_verifier")), agent_actor="mcp-agent")
    if name == "aurelia_log_experiment":
        return db.log_experiment(
            exp_id=str(args["exp_id"]),
            title=str(args["title"]),
            headline=str(args["headline"]),
            cohorts=[str(x) for x in args.get("cohorts", [])],
            modalities=[str(x) for x in args.get("modalities", [])],
            methods=[str(x) for x in args.get("methods", [])],
            outcome_class=args.get("outcome_class"),
            opposite_findings=str(args.get("opposite_findings", "")),
            n_samples=int(args.get("n_samples", 0)),
            delta_vs_baseline=args.get("delta_vs_baseline"),
            p_boot=args.get("p_boot"),
            random_panel_share_pct=args.get("random_panel_share_pct"),
            transductive_delta=args.get("transductive_delta"),
        )
    raise ValueError(f"Unknown tool: {name}")


def handle_jsonrpc_message(db: AureliaDB, msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP request and return a JSON-RPC response dict (or None for notifications)."""
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "notifications/initialized" or req_id is None:
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "aureliadb-mcp", "version": __version__},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SPEC}}
    if method == "tools/call":
        tname = str(params.get("name") or "")
        targs = params.get("arguments") or {}
        try:
            payload = dispatch_tool(db, tname, targs)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2, default=str)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": f"{type(exc).__name__}: {exc}"})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(data_dir: Path) -> None:
    """Run line-delimited JSON-RPC 2.0 MCP loop over stdin/stdout."""
    with AureliaDB(data_dir, read_only=False) as db:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as exc:
                err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()
                continue
            resp = handle_jsonrpc_message(db, msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, default=str) + "\n")
                sys.stdout.flush()


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="AureliaDB (LiaDB) stdio MCP server for AI research agents.")
    ap.add_argument(
        "--data-dir",
        default=os.environ.get("AURELIADB_DATA_DIR", str(Path(__file__).resolve().parent.parent / "data")),
        help="Path to AureliaDB data directory containing aurelia.lia.duckdb & aurelia.lia.kuzu",
    )
    ns = ap.parse_args(argv)
    serve_stdio(Path(ns.data_dir))


if __name__ == "__main__":
    main()
