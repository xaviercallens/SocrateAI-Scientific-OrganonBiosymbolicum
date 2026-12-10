"""Unified AureliaDB Facade (DuckDB 2.0 OLAP + HNSW VSS + BM25 FTS + Kuzu Cypher + cal_lens + OREO + Runner)."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb

from .cal_lens import (
    baseline_illusion_audit,
    conformal_calibration_audit,
    full_cal_lens_report,
    random_panel_illusion_audit,
    transductive_vs_inductive_audit,
)
from .graph import AureliaGraph
from .oreo_ledger import classify_outcome, score_oreo
from .runner import rerun_experiment
from .schema import EMBED_DIM, init_duckdb_schema, rebuild_indexes
from .vectors import HybridScientificEmbedder, rrf_fuse

WRITE_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|COPY|ATTACH|DETACH|PRAGMA|CALL|EXPORT|IMPORT)\b",
    re.IGNORECASE,
)


class AureliaDB:
    """High-level Multimodal Biological Research Database (`AureliaDB` / `LiaDB`)."""

    def __init__(self, data_dir: str | Path, *, read_only: bool = False) -> None:
        self.data_dir = Path(data_dir)
        self.db_path = self.data_dir / "aurelia.lia.duckdb"
        self.kuzu_path = self.data_dir / "aurelia.lia.kuzu"
        self.parquet_dir = self.data_dir / "parquet"
        self.read_only = read_only

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.con = duckdb.connect(str(self.db_path), read_only=read_only)
        if read_only:
            self.con.execute("LOAD vss; LOAD fts;")
        else:
            init_duckdb_schema(self.con)

        self._embedder: HybridScientificEmbedder | None = None
        self._graph: AureliaGraph | None = None

    def close(self) -> None:
        if self._graph is not None:
            self._graph.close()
            self._graph = None
        if self.con is not None:
            self.con.close()
            self.con = None

    def __enter__(self) -> "AureliaDB":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @property
    def graph(self) -> AureliaGraph:
        if self._graph is None:
            if not self.kuzu_path.exists():
                from .ingest import rebuild_kuzu_from_duckdb

                n_exp = int(self.con.execute("SELECT COUNT(*) FROM experiments").fetchone()[0])
                if n_exp > 0:
                    rebuild_kuzu_from_duckdb(self.con, self.kuzu_path)
                    self._graph = AureliaGraph(self.kuzu_path, read_only=self.read_only)
                else:
                    self._graph = AureliaGraph.recreate(self.kuzu_path)
            else:
                self._graph = AureliaGraph(self.kuzu_path, read_only=self.read_only)
        return self._graph

    @property
    def embedder(self) -> HybridScientificEmbedder:
        if self._embedder is None:
            row = self.con.execute("SELECT value FROM aurelia_meta WHERE key = 'embedder_json'").fetchone()
            if row and row[0]:
                self._embedder = HybridScientificEmbedder.from_json(row[0])
            else:
                self._embedder = HybridScientificEmbedder(vocab={}, idf=[], proj=[])
        return self._embedder

    # ------------------------------------------------------------------
    # Overview & OREO Integrity Ledger
    # ------------------------------------------------------------------
    def overview(self) -> dict[str, Any]:
        counts = {}
        for tbl in ("experiments", "cohorts", "contrasts", "metrics_psv", "lessons", "scripts", "experiment_runs", "graph_edges"):
            counts[tbl] = int(self.con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        oreo_rows = self.con.execute("SELECT outcome_class, n_experiments, pct_share, avg_oreo_score, n_oreo_4 FROM v_oreo_outcome_balance").fetchall()
        meta = dict(self.con.execute("SELECT key, value FROM aurelia_meta WHERE key <> 'embedder_json'").fetchall())
        return {
            "database": "AureliaDB (LiaDB)",
            "meta": meta,
            "counts": counts,
            "oreo_outcome_balance": [
                {
                    "outcome_class": r[0],
                    "n_experiments": int(r[1]),
                    "pct_share": float(r[2]) if r[2] is not None else 0.0,
                    "avg_oreo_score": float(r[3]) if r[3] is not None else 0.0,
                    "n_oreo_4": int(r[4]),
                }
                for r in oreo_rows
            ],
        }

    def oreo_falsified_first(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.con.execute(
            f"SELECT exp_id, date_str, outcome_class, oreo_tier, cohort_ids_json, primary_delta_vs_baseline, primary_p_boot, random_panel_share_pct, headline FROM v_oreo_falsified_registry LIMIT {int(limit)}"
        ).fetchall()
        return [
            {
                "exp_id": r[0],
                "date": r[1],
                "outcome_class": r[2],
                "oreo_tier": r[3],
                "cohorts": json.loads(r[4] or "[]"),
                "delta_vs_baseline": r[5],
                "p_boot": r[6],
                "random_panel_share_pct": r[7],
                "headline": r[8],
            }
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Vector Similarity (HNSW VSS) & Hybrid Vector + BM25 Search (RRF)
    # ------------------------------------------------------------------
    def hybrid_search(
        self,
        query: str,
        *,
        top_k: int = 10,
        outcome_filter: str | None = None,
        include_lessons: bool = True,
    ) -> dict[str, Any]:
        """Reciprocal Rank Fusion of DuckDB HNSW cosine search + BM25 FTS."""
        q_struct = {"outcome_class": outcome_filter.upper()} if outcome_filter else None
        q_vec = self.embedder.embed_query(query, struct=q_struct)

        where = "WHERE embedding IS NOT NULL"
        params: list[Any] = [q_vec]
        if outcome_filter:
            where += " AND UPPER(outcome_class) = ?"
            params.append(outcome_filter.upper())

        vec_rows = self.con.execute(
            f"""
            SELECT exp_id, array_cosine_similarity(embedding, ?::FLOAT[{EMBED_DIM}]) AS sim
            FROM experiments
            {where}
            ORDER BY sim DESC
            LIMIT {max(top_k * 3, 25)}
            """,
            params,
        ).fetchall()
        vec_hits = [(r[0], float(r[1])) for r in vec_rows]

        fts_hits: list[tuple[str, float]] = []
        try:
            f_where = "WHERE score IS NOT NULL"
            f_params: list[Any] = [query]
            if outcome_filter:
                f_where += " AND UPPER(outcome_class) = ?"
                f_params.append(outcome_filter.upper())
            f_rows = self.con.execute(
                f"""
                SELECT exp_id, score FROM (
                    SELECT exp_id, outcome_class, fts_main_experiments.match_bm25(exp_id, ?) AS score
                    FROM experiments
                )
                {f_where}
                ORDER BY score DESC
                LIMIT {max(top_k * 3, 25)}
                """,
                f_params,
            ).fetchall()
            fts_hits = [(r[0], float(r[1])) for r in f_rows]
        except Exception:
            fts_hits = []

        fused = rrf_fuse(vec_hits, fts_hits, top_k=top_k)
        exp_results = []
        for item in fused:
            row = self.con.execute(
                "SELECT exp_id, title, outcome_class, oreo_tier, cohort_ids_json, primary_delta_vs_baseline, random_panel_share_pct, headline FROM experiments WHERE exp_id = ?",
                [item["id"]],
            ).fetchone()
            if row:
                exp_results.append(
                    {
                        **item,
                        "exp_id": row[0],
                        "title": row[1],
                        "outcome_class": row[2],
                        "oreo_tier": row[3],
                        "cohorts": json.loads(row[4] or "[]"),
                        "delta_vs_baseline": row[5],
                        "random_panel_share_pct": row[6],
                        "headline": row[7],
                    }
                )

        lesson_results = []
        if include_lessons:
            l_rows = self.con.execute(
                f"""
                SELECT lesson_id, title, rule_text, array_cosine_similarity(embedding, ?::FLOAT[{EMBED_DIM}]) AS sim
                FROM lessons
                WHERE embedding IS NOT NULL
                ORDER BY sim DESC
                LIMIT 5
                """,
                [q_vec],
            ).fetchall()
            lesson_results = [
                {"lesson_id": r[0], "title": r[1], "rule": r[2], "cosine": round(float(r[3]), 4)}
                for r in l_rows
            ]

        return {"query": query, "outcome_filter": outcome_filter, "experiments": exp_results, "lessons": lesson_results}

    def similar_experiments(self, exp_id: str, *, top_k: int = 8) -> list[dict[str, Any]]:
        """Find nearest biological/statistical neighbors of a given experiment using HNSW cosine."""
        eid = exp_id.strip().upper()
        ref = self.con.execute("SELECT embedding FROM experiments WHERE UPPER(exp_id) = ?", [eid]).fetchone()
        if not ref or ref[0] is None:
            raise KeyError(f"Experiment '{exp_id}' not found or missing embedding.")
        rows = self.con.execute(
            f"""
            SELECT exp_id, title, outcome_class, oreo_tier, cohort_ids_json, primary_delta_vs_baseline,
                   random_panel_share_pct, array_cosine_similarity(embedding, ?::FLOAT[{EMBED_DIM}]) AS sim, headline
            FROM experiments
            WHERE UPPER(exp_id) <> ? AND embedding IS NOT NULL
            ORDER BY sim DESC
            LIMIT {int(top_k)}
            """,
            [ref[0], eid],
        ).fetchall()
        return [
            {
                "exp_id": r[0],
                "title": r[1],
                "outcome_class": r[2],
                "oreo_tier": r[3],
                "cohorts": json.loads(r[4] or "[]"),
                "delta_vs_baseline": r[5],
                "random_panel_share_pct": r[6],
                "cosine_similarity": round(float(r[7]), 4),
                "headline": r[8],
            }
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Safe Analytical SQL & Kuzu Cypher Queries
    # ------------------------------------------------------------------
    def sql(self, query: str, *, allow_write: bool = False) -> dict[str, Any]:
        if not allow_write and WRITE_SQL_RE.search(query):
            raise PermissionError("Write SQL statements are blocked in read-only agent mode.")
        cur = self.con.execute(query)
        cols = [d[0] for d in (cur.description or [])]
        rows = cur.fetchall()
        return {"columns": cols, "rows": [list(r) for r in rows], "row_count": len(rows)}

    def cypher(self, query: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self.graph.query_cypher(query, params=params, allow_write=False)

    def experiment_card(self, exp_id: str) -> dict[str, Any]:
        eid = exp_id.strip().upper()
        row = self.con.execute(
            """
            SELECT exp_id, wave, slug, title, date_str, branch, git_commit, outcome_class, oreo_score, oreo_tier,
                   cohort_ids_json, modalities_json, methods_json, n_samples, seed, headline, opposite_findings,
                   feedback_read, primary_delta_vs_baseline, primary_p_boot, random_panel_share_pct,
                   transductive_delta, conformal_w_ratio, json_path, psv_path, facts_path, json_sha256, verifier_sha256
            FROM experiments WHERE UPPER(exp_id) = ?
            """,
            [eid],
        ).fetchone()
        if row is None:
            raise KeyError(f"Experiment '{exp_id}' not found.")
        contrasts = self.con.execute(
            """
            SELECT endpoint, arm_name, baseline_name, metric_name, arm_value, baseline_value, delta, p_boot, q_bh,
                   is_transductive, random_share_pct, flagged_335
            FROM contrasts WHERE exp_id = ? ORDER BY is_control, is_transductive, endpoint
            """,
            [row[0]],
        ).fetchall()
        runs = self.con.execute(
            "SELECT run_id, mode, ran_at, exit_code, passed, duration_ms, sha256_verified, max_diff FROM experiment_runs WHERE exp_id = ? ORDER BY ran_at DESC LIMIT 10",
            [row[0]],
        ).fetchall()
        return {
            "exp_id": row[0],
            "wave": row[1],
            "slug": row[2],
            "title": row[3],
            "date": row[4],
            "branch": row[5],
            "git_commit": row[6],
            "outcome_class": row[7],
            "oreo_score": row[8],
            "oreo_tier": row[9],
            "cohorts": json.loads(row[10] or "[]"),
            "modalities": json.loads(row[11] or "[]"),
            "methods": json.loads(row[12] or "[]"),
            "n_samples": row[13],
            "seed": row[14],
            "headline": row[15],
            "opposite_findings": row[16],
            "feedback_read": row[17],
            "primary_delta_vs_baseline": row[18],
            "primary_p_boot": row[19],
            "random_panel_share_pct": row[20],
            "transductive_delta": row[21],
            "conformal_w_ratio": row[22],
            "artifacts": {"json": row[23], "psv": row[24], "facts": row[25], "json_sha256": row[26], "verifier_sha256": row[27]},
            "contrasts": [
                {
                    "endpoint": c[0], "arm": c[1], "baseline": c[2], "metric": c[3],
                    "arm_val": c[4], "baseline_val": c[5], "delta": c[6], "p_boot": c[7], "q_bh": c[8],
                    "is_transductive": c[9], "random_share_pct": c[10], "flagged_335": c[11],
                }
                for c in contrasts
            ],
            "graph_neighborhood": self.graph.neighborhood(row[0]),
            "recent_reruns": [
                {"run_id": r[0], "mode": r[1], "ran_at": str(r[2]), "exit_code": r[3], "passed": r[4], "duration_ms": r[5], "sha256_verified": r[6], "max_diff": r[7]}
                for r in runs
            ],
        }

    # ------------------------------------------------------------------
    # cal_lens Statistical Meta-Analyses
    # ------------------------------------------------------------------
    def cal_lens(self, kind: str = "full") -> dict[str, Any]:
        if kind == "full":
            return full_cal_lens_report(self.con)
        if kind == "baseline_illusion":
            return baseline_illusion_audit(self.con)
        if kind == "random_panels":
            return random_panel_illusion_audit(self.con)
        if kind == "transductive":
            return transductive_vs_inductive_audit(self.con)
        if kind == "conformal":
            return conformal_calibration_audit(self.con)
        raise ValueError(f"Unknown cal_lens audit kind '{kind}'.")

    # ------------------------------------------------------------------
    # Deterministic Retrieve & Rerun + Live Experiment Logging
    # ------------------------------------------------------------------
    def rerun(self, exp_id: str, *, mode: str = "offline_verifier", repo_path: Path | None = None, agent_actor: str = "lia-agent") -> dict[str, Any]:
        if self.read_only:
            raise PermissionError("Cannot log rerun receipt on a read-only AureliaDB handle.")
        return rerun_experiment(self.con, exp_id, mode=mode, repo_path=repo_path, agent_actor=agent_actor)

    def log_experiment(
        self,
        *,
        exp_id: str,
        title: str,
        headline: str,
        cohorts: list[str],
        modalities: list[str],
        methods: list[str],
        outcome_class: str | None = None,
        opposite_findings: str = "",
        n_samples: int = 0,
        delta_vs_baseline: float | None = None,
        p_boot: float | None = None,
        random_panel_share_pct: float | None = None,
        transductive_delta: float | None = None,
        branch: str = "local",
        git_commit: str = "",
        lesson_ids: list[str] | None = None,
        wave: int = 0,
    ) -> dict[str, Any]:
        """Log a new biological experiment (positive, null, or falsified) with OREO scoring, vector embedding, and Kuzu graph sync."""
        if self.read_only:
            raise PermissionError("Cannot log experiment on a read-only AureliaDB handle.")
        eid = exp_id.strip().upper()
        m_num = re.search(r"(\d+)", eid)
        exp_num = int(m_num.group(1)) if m_num else 9999
        oc = outcome_class.upper() if outcome_class else classify_outcome(
            title=title, headline=headline, delta_vs_baseline=delta_vs_baseline, p_boot=p_boot,
            random_panel_share_pct=random_panel_share_pct, has_opposite_findings=bool(opposite_findings),
        )[0]
        oreo = score_oreo(
            has_provenance=bool(cohorts or git_commit),
            has_repro_script=bool(git_commit),
            has_baseline_or_null_eval=(delta_vs_baseline is not None or random_panel_share_pct is not None),
            outcome_class=oc,
            has_opposite_findings=bool(opposite_findings),
        )
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        txt = f"{eid} {title} {' '.join(cohorts)} {' '.join(modalities)} {' '.join(methods)} {oc} {headline} {opposite_findings}"
        struct = {
            "outcome_class": oc, "modalities": modalities, "methods": methods,
            "primary_delta_vs_baseline": delta_vs_baseline, "random_panel_share_pct": random_panel_share_pct,
            "transductive_delta": transductive_delta, "oreo_score": oreo.score, "n_samples": n_samples,
        }
        emb = self.embedder.embed_record(txt, struct=struct)

        for cid in cohorts:
            self.con.execute(
                """
                INSERT OR IGNORE INTO cohorts (cohort_id, name, cancer_type, source_repo, citation, pmid, n_samples, modalities_json, is_restricted_holdout, first_seen_exp)
                VALUES (?, ?, ?, 'logged', '', '', ?, ?, FALSE, ?)
                """,
                [cid, cid, cid.split("_")[0], int(n_samples), json.dumps(modalities), eid],
            )

        self.con.execute(
            """
            INSERT OR REPLACE INTO experiments VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, '', 'logged', ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, NULL, ?, ?, '', ?, ?, ?, ?, NULL, '', '', '', '', '', ?, ?
            )
            """,
            [
                eid, exp_num, int(wave), eid.lower(), title, date_str, branch, git_commit,
                oc, oreo.score, oreo.tier, oreo.observed, oreo.reproducible, oreo.evaluated, oreo.open_balanced,
                oreo.is_positive_claim, oreo.is_falsified_or_null,
                json.dumps(cohorts), json.dumps(modalities), json.dumps(methods),
                int(n_samples), headline, opposite_findings,
                delta_vs_baseline, p_boot, random_panel_share_pct, transductive_delta, txt, emb,
            ],
        )

        if delta_vs_baseline is not None:
            self.con.execute(
                """
                INSERT OR REPLACE INTO contrasts VALUES (?, ?, ?, 'primary', 'proposed_method', 'plain_baseline', 'AUROC', NULL, NULL, ?, NULL, NULL, ?, NULL, FALSE, FALSE, ?, ?, 'logged via AureliaDB')
                """,
                [
                    f"{eid}::logged::primary", eid, cohorts[0] if cohorts else "unspecified",
                    delta_vs_baseline, p_boot, random_panel_share_pct, bool(random_panel_share_pct is not None and random_panel_share_pct >= 50.0),
                ],
            )

        rebuild_indexes(self.con)
        self.graph.add_experiment_subgraph(
            exp={"exp_id": eid, "title": title, "wave": wave, "outcome_class": oc, "oreo_tier": oreo.tier, "oreo_score": oreo.score, "date_str": date_str, "git_commit": git_commit, "headline": headline},
            cohort_ids=cohorts,
            modalities=modalities,
            methods=methods,
            lesson_ids=lesson_ids or [],
        )
        return {"status": "LOGGED", "exp_id": eid, "outcome_class": oc, "oreo_tier": oreo.tier, "oreo_score": oreo.score}

    def export_parquet(self, dest_dir: Path | None = None) -> dict[str, str]:
        out = Path(dest_dir) if dest_dir else self.parquet_dir
        out.mkdir(parents=True, exist_ok=True)
        written: dict[str, str] = {}
        for tbl in ("experiments", "cohorts", "contrasts", "metrics_psv", "lessons", "scripts", "experiment_runs", "graph_edges"):
            p = out / f"{tbl}.parquet"
            self.con.execute(f"COPY {tbl} TO '{p.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD);")
            written[tbl] = str(p)
        return written
