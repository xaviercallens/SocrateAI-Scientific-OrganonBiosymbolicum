#!/usr/bin/env python3
"""Human Researcher Quickstart for AureliaDB (LiaDB) v1.0.0.

Demonstrates SQL OLAP, O.R.E.O. positive/null/falsified balance, 128-D HNSW
vector + BM25 hybrid search, Kuzu Cypher graph traversal, cal_lens statistical
meta-analysis, and standalone deterministic reruns with zero external setup.
"""
from __future__ import annotations

import json
from pathlib import Path

from aureliadb import AureliaDB

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    with AureliaDB(DATA_DIR, read_only=False) as db:
        print("=== 1. Overview & O.R.E.O. Positive / Null / Falsified Balance ===")
        ov = db.overview()
        print(json.dumps(ov["counts"], indent=2))
        print(json.dumps(ov["oreo_outcome_balance"], indent=2))

        print("\n=== 2. Hybrid HNSW Vector + BM25 Search ===")
        hits = db.hybrid_search("CellGemma blend prior K562 Jurkat OR transductive scaling", top_k=5)
        for h in hits["experiments"]:
            print(f"  {h['exp_id']:16s} | {h['outcome_class']:10s} | {h['oreo_tier']} | cos={h['vector_cosine']} | {h['title'][:75]}")

        print("\n=== 3. Kuzu Cypher Knowledge Graph Traversal ===")
        cy = db.cypher(
            "MATCH (e:Experiment)-[:TESTED_ON]->(c:Cohort) "
            "WHERE e.outcome_class IN ['POSITIVE', 'FALSIFIED', 'RECOVERY'] "
            "RETURN e.id, e.outcome_class, e.oreo_tier, c.id "
            "ORDER BY e.id DESC LIMIT 10;"
        )
        for row in cy["rows"]:
            print(" ", row)

        print("\n=== 4. cal_lens (Calibration Lens) Cross-Study Statistical Audit ===")
        cl = db.cal_lens("full")
        print("  Baseline contrasts:", cl["baseline_illusion"]["n_contrasts"],
              "beats_p05:", cl["baseline_illusion"]["beats_baseline_p05"],
              "worse_p05:", cl["baseline_illusion"]["worse_than_baseline_p05"],
              "null/tie:", cl["baseline_illusion"]["null_or_tie"])
        print("  Random panels (#335):", cl["random_panel_illusion"]["n_panels_audited"],
              "flagged >=50%:", cl["random_panel_illusion"]["flagged_ge_50pct"],
              "median share %:", cl["random_panel_illusion"]["median_random_share_pct"])
        print("  Transductive shifts:", cl["transductive_vs_inductive"]["n_shifts"],
              "lifts:", cl["transductive_vs_inductive"]["lifts_transfer_p05"],
              "hurts:", cl["transductive_vs_inductive"]["hurts_transfer_p05"])

        print("\n=== 5. Standalone Deterministic Reruns (Zero External Repo Needed) ===")
        for eid, mode in [("D245", "offline_verifier"), ("D246", "offline_verifier"), ("D235", "selftest")]:
            rr = db.rerun(eid, mode=mode, agent_actor="human-quickstart")
            print(f"  {eid} ({mode}): passed={rr['passed']} sha256_ok={rr['sha256_verified']} ms={rr['duration_ms']} max_diff={rr['max_diff']}")


if __name__ == "__main__":
    main()
