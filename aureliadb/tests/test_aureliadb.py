"""Comprehensive end-to-end test suite for AureliaDB (LiaDB)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from aureliadb import AureliaDB, classify_outcome, score_oreo
from aureliadb.cal_lens import bh_fdr, paired_bootstrap_summary, random_effects_meta
from aureliadb.mcp_server import handle_jsonrpc_message
from aureliadb.runner import HoldoutGuardError
from aureliadb.schema import rebuild_indexes
from aureliadb.vectors import HybridScientificEmbedder

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TestOreoAndCalLensUnit(unittest.TestCase):
    def test_oreo_outcome_taxonomy_and_scoring(self) -> None:
        oc_f, _ = classify_outcome(
            title="Multi-omic fusion test",
            headline="Fusion trails plain baseline (-0.0410, p=0.41)",
            delta_vs_baseline=-0.041,
            p_boot=0.41,
            random_panel_share_pct=88.0,
            has_opposite_findings=True,
        )
        self.assertEqual(oc_f, "FALSIFIED")
        o4 = score_oreo(
            has_provenance=True,
            has_repro_script=True,
            has_baseline_or_null_eval=True,
            outcome_class=oc_f,
            has_opposite_findings=True,
        )
        self.assertEqual(o4.score, 4)
        self.assertEqual(o4.tier, "OREO-4")
        self.assertTrue(o4.is_falsified_or_null)

        oc_r, _ = classify_outcome(
            title="Medulloblastoma subgroups",
            headline="Clin+Mut recovers Northcott (2017) subgroups",
            delta_vs_baseline=0.1151,
            p_boot=0.0008,
            random_panel_share_pct=5.8,
        )
        self.assertEqual(oc_r, "RECOVERY")

        oc_p, _ = classify_outcome(
            title="Novel biomarker gain",
            headline="Beats plain baseline cleanly (+0.0820, p=0.001)",
            delta_vs_baseline=0.082,
            p_boot=0.001,
            random_panel_share_pct=12.0,
        )
        self.assertEqual(oc_p, "POSITIVE")

    def test_cal_lens_math(self) -> None:
        q = bh_fdr([0.001, 0.04, 0.20, 0.80])
        self.assertEqual(len(q), 4)
        self.assertAlmostEqual(q[0], 0.004, places=6)
        self.assertAlmostEqual(q[1], 0.08, places=6)
        self.assertTrue(all(0.0 <= x <= 1.0 for x in q))

        bs = paired_bootstrap_summary([0.05, 0.07, 0.06, 0.08, 0.04], n_boot=2000, seed=42)
        self.assertEqual(bs["n"], 5)
        self.assertGreater(bs["ci95"][0], 0.0)
        self.assertLess(bs["p_boot_two_sided"], 0.05)

        re_meta = random_effects_meta([0.10, 0.12, 0.08], [0.02, 0.02, 0.02])
        self.assertEqual(re_meta["k"], 3)
        self.assertAlmostEqual(re_meta["pooled"], 0.10, places=3)
        self.assertLess(re_meta["p_two_sided"], 1e-4)

    def test_isolated_db_logging_vector_and_graph(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with AureliaDB(td) as db:
                emb = HybridScientificEmbedder.fit([
                    "D901 medulloblastoma transductive scaling shift",
                    "D902 breast cancer spatial stroma boundary positive",
                    "D903 liver cancer random panel falsified null",
                ])
                db.con.execute(
                    "INSERT OR REPLACE INTO aurelia_meta (key, value) VALUES ('embedder_json', ?)",
                    [emb.to_json()],
                )
                r1 = db.log_experiment(
                    exp_id="D901",
                    title="Medulloblastoma transductive scaling shift",
                    headline="Transductive scaling lifts WGS to WES (+0.0700)",
                    cohorts=["mbl_dkfz_2017"],
                    modalities=["mutations"],
                    methods=["transductive_vs_inductive", "paired_bootstrap"],
                    delta_vs_baseline=0.07,
                    p_boot=0.0002,
                    opposite_findings="Conformal AGE ratio worsens under shift",
                )
                r2 = db.log_experiment(
                    exp_id="D903",
                    title="Liver cancer random panel falsified",
                    headline="Multi-omic fusion trails plain RNA (-0.0171); random panels capture 89%",
                    cohorts=["hcc_clca_2024"],
                    modalities=["rna", "mutations"],
                    methods=["multi_omic_fusion", "matched_random_panel"],
                    delta_vs_baseline=-0.0171,
                    p_boot=0.30,
                    random_panel_share_pct=89.0,
                    opposite_findings="No fusion gain over plain RNA",
                )
                self.assertEqual(r1["status"], "LOGGED")
                self.assertEqual(r2["outcome_class"], "FALSIFIED")

                hits = db.hybrid_search("liver cancer random panel", top_k=2)
                self.assertEqual(hits["experiments"][0]["exp_id"], "D903")

                g = db.cypher("MATCH (e:Experiment)-[:TESTED_ON]->(c:Cohort) RETURN e.id, c.id ORDER BY e.id;")
                self.assertEqual(g["row_count"], 2)
                self.assertEqual(g["rows"][0], ["D901", "mbl_dkfz_2017"])

                # Guardrails: read-only SQL & Cypher block writes
                with self.assertRaises(PermissionError):
                    db.sql("DROP TABLE experiments")
                with self.assertRaises(PermissionError):
                    db.cypher("MATCH (e:Experiment) DELETE e")
                with self.assertRaises(HoldoutGuardError):
                    db.rerun("D901", mode="run_holdout")


class TestLiveIngestedAureliaDB(unittest.TestCase):
    @unittest.skipUnless((DATA_DIR / "aurelia.lia.duckdb").exists(), "Run `lia ingest` first to populate data/")
    def test_live_populated_database_end_to_end(self) -> None:
        with AureliaDB(DATA_DIR, read_only=False) as db:
            ov = db.overview()
            self.assertGreaterEqual(ov["counts"]["experiments"], 245)
            self.assertGreaterEqual(ov["counts"]["lessons"], 39)
            self.assertGreaterEqual(ov["counts"]["scripts"], 200)
            self.assertGreaterEqual(ov["counts"]["metrics_psv"], 50000)

            # Vector + BM25 hybrid search
            hs = db.hybrid_search("medulloblastoma transductive scaling WGS WES", top_k=5)
            top_ids = [x["exp_id"] for x in hs["experiments"]]
            self.assertIn("D245", top_ids)
            self.assertGreater(len(hs["lessons"]), 0)

            # Nearest-neighbor cosine similarity
            sim = db.similar_experiments("D245", top_k=5)
            self.assertEqual(len(sim), 5)
            self.assertTrue(all(-1.0 <= x["cosine_similarity"] <= 1.0 for x in sim))

            # Kuzu Cypher multi-hop query
            cy = db.cypher(
                "MATCH (e:Experiment {id:'D245'})-[:TESTED_ON]->(c:Cohort) RETURN e.id, e.outcome_class, c.id;"
            )
            self.assertTrue(any(r[2] == "mbl_dkfz_2017" for r in cy["rows"]))

            # cal_lens full statistical audit
            cl = db.cal_lens("full")
            self.assertGreater(cl["baseline_illusion"]["n_contrasts"], 10)
            self.assertGreater(cl["random_panel_illusion"]["n_panels_audited"], 5)

            # Real deterministic rerun of D245 offline verifier + D235 selftest
            rr_d245 = db.rerun("D245", mode="offline_verifier", agent_actor="unittest")
            self.assertTrue(rr_d245["passed"], msg=rr_d245)
            self.assertTrue(rr_d245["sha256_verified"])
            self.assertEqual(rr_d245["exit_code"], 0)

            rr_d235 = db.rerun("D235", mode="selftest", agent_actor="unittest")
            self.assertTrue(rr_d235["passed"], msg=rr_d235)
            self.assertTrue(rr_d235["sha256_verified"])

            # Holdout guard must strictly refuse --run-holdout
            with self.assertRaises(HoldoutGuardError):
                db.rerun("D235", mode="run_holdout")

            # MCP JSON-RPC 2.0 protocol end-to-end check
            init_r = handle_jsonrpc_message(db, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            self.assertEqual(init_r["result"]["serverInfo"]["name"], "aureliadb-mcp")
            list_r = handle_jsonrpc_message(db, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            self.assertEqual(len(list_r["result"]["tools"]), 9)
            call_r = handle_jsonrpc_message(
                db,
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "aurelia_overview", "arguments": {}},
                },
            )
            self.assertFalse(call_r["result"]["isError"])
            parsed = json.loads(call_r["result"]["content"][0]["text"])
            self.assertGreaterEqual(parsed["counts"]["experiments"], 245)


if __name__ == "__main__":
    unittest.main()
