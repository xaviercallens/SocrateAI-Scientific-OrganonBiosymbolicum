"""Kuzu 0.11 Embedded Cypher Property Graph Engine for AureliaDB.

Models the full biological-research lineage graph:
  Nodes: Experiment, Cohort, Modality, Method, Outcome, Lesson, Script
  Edges: TESTED_ON, USES_MODALITY, APPLIES_METHOD, YIELDED,
         DISTILLED_LESSON, VERIFIED_BY, REFERENCES_EXP

Supports arbitrary safe read-only Cypher traversal plus high-level agent queries
(cohort saturation, falsified-lineage discovery, lesson provenance).
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

import kuzu

WRITE_CYPHER_RE = re.compile(
    r"\b(CREATE|MERGE|SET|DELETE|DETACH|DROP|ALTER|COPY|INSTALL|LOAD|ATTACH|EXPORT|IMPORT)\b",
    re.IGNORECASE,
)

KUZU_SCHEMA_STATEMENTS: tuple[str, ...] = (
    "CREATE NODE TABLE Experiment(id STRING, title STRING, wave INT64, outcome_class STRING, oreo_tier STRING, date_str STRING, git_commit STRING, headline STRING, PRIMARY KEY(id));",
    "CREATE NODE TABLE Cohort(id STRING, name STRING, cancer_type STRING, source_repo STRING, pmid STRING, n_samples INT64, PRIMARY KEY(id));",
    "CREATE NODE TABLE Modality(id STRING, name STRING, PRIMARY KEY(id));",
    "CREATE NODE TABLE Method(id STRING, name STRING, PRIMARY KEY(id));",
    "CREATE NODE TABLE Outcome(id STRING, label STRING, is_positive BOOLEAN, PRIMARY KEY(id));",
    "CREATE NODE TABLE Lesson(id STRING, title STRING, transfer_tier STRING, PRIMARY KEY(id));",
    "CREATE NODE TABLE Script(id STRING, rel_path STRING, kind STRING, sha256 STRING, has_selftest BOOLEAN, PRIMARY KEY(id));",
    "CREATE REL TABLE TESTED_ON(FROM Experiment TO Cohort, n_samples INT64);",
    "CREATE REL TABLE USES_MODALITY(FROM Experiment TO Modality);",
    "CREATE REL TABLE APPLIES_METHOD(FROM Experiment TO Method);",
    "CREATE REL TABLE YIELDED(FROM Experiment TO Outcome, oreo_score INT64);",
    "CREATE REL TABLE DISTILLED_LESSON(FROM Experiment TO Lesson);",
    "CREATE REL TABLE VERIFIED_BY(FROM Experiment TO Script);",
    "CREATE REL TABLE REFERENCES_EXP(FROM Experiment TO Experiment);",
)


class AureliaGraph:
    """Embedded Kuzu Cypher graph manager synced 1:1 with AureliaDB DuckDB."""

    def __init__(self, kuzu_path: Path, read_only: bool = False) -> None:
        self.kuzu_path = Path(kuzu_path)
        self.read_only = read_only
        self._db = kuzu.Database(str(self.kuzu_path), read_only=read_only)
        self._con = kuzu.Connection(self._db)

    def close(self) -> None:
        self._con = None
        self._db = None

    @classmethod
    def recreate(cls, kuzu_path: Path) -> "AureliaGraph":
        """Recreate a clean Kuzu graph directory and initialize all node/edge tables."""
        kp = Path(kuzu_path)
        if kp.exists():
            if kp.is_dir():
                shutil.rmtree(kp)
            else:
                kp.unlink()
        kp.parent.mkdir(parents=True, exist_ok=True)
        g = cls(kp, read_only=False)
        for stmt in KUZU_SCHEMA_STATEMENTS:
            g._con.execute(stmt)
        return g

    def populate(
        self,
        *,
        experiments: list[dict[str, Any]],
        cohorts: list[dict[str, Any]],
        modalities: list[tuple[str, str]],
        methods: list[tuple[str, str]],
        outcomes: list[tuple[str, str, bool]],
        lessons: list[dict[str, Any]],
        scripts: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> dict[str, int]:
        """Bulk-populate nodes and typed edges deterministically via parameterized Cypher."""
        c = self._con
        for e in experiments:
            c.execute(
                "MERGE (x:Experiment {id: $id}) SET x.title=$title, x.wave=$wave, x.outcome_class=$oc, x.oreo_tier=$ot, x.date_str=$dt, x.git_commit=$gc, x.headline=$hl;",
                {
                    "id": str(e["exp_id"]),
                    "title": str(e.get("title") or "")[:240],
                    "wave": int(e.get("wave") or 0),
                    "oc": str(e.get("outcome_class") or "NULL"),
                    "ot": str(e.get("oreo_tier") or "OREO-0"),
                    "dt": str(e.get("date_str") or ""),
                    "gc": str(e.get("git_commit") or "")[:40],
                    "hl": str(e.get("headline") or "")[:360],
                },
            )
        for ch in cohorts:
            c.execute(
                "MERGE (x:Cohort {id: $id}) SET x.name=$name, x.cancer_type=$ct, x.source_repo=$sr, x.pmid=$pm, x.n_samples=$ns;",
                {
                    "id": str(ch["cohort_id"]),
                    "name": str(ch.get("name") or ch["cohort_id"])[:200],
                    "ct": str(ch.get("cancer_type") or "unknown")[:100],
                    "sr": str(ch.get("source_repo") or "public")[:80],
                    "pm": str(ch.get("pmid") or "")[:32],
                    "ns": int(ch.get("n_samples") or 0),
                },
            )
        for mid, mname in modalities:
            c.execute("MERGE (x:Modality {id: $id}) SET x.name=$name;", {"id": mid, "name": mname})
        for mid, mname in methods:
            c.execute("MERGE (x:Method {id: $id}) SET x.name=$name;", {"id": mid, "name": mname})
        for oid, olabel, is_pos in outcomes:
            c.execute(
                "MERGE (x:Outcome {id: $id}) SET x.label=$lbl, x.is_positive=$pos;",
                {"id": oid, "lbl": olabel, "pos": bool(is_pos)},
            )
        for les in lessons:
            c.execute(
                "MERGE (x:Lesson {id: $id}) SET x.title=$title, x.transfer_tier=$tt;",
                {
                    "id": str(les["lesson_id"]),
                    "title": str(les.get("title") or "")[:240],
                    "tt": str(les.get("transfer_tier") or "Universal")[:120],
                },
            )
        for sc in scripts:
            c.execute(
                "MERGE (x:Script {id: $id}) SET x.rel_path=$rp, x.kind=$kd, x.sha256=$sh, x.has_selftest=$hs;",
                {
                    "id": str(sc["script_id"]),
                    "rp": str(sc.get("rel_path") or "")[:240],
                    "kd": str(sc.get("kind") or "sim_script")[:40],
                    "sh": str(sc.get("sha256") or "")[:64],
                    "hs": bool(sc.get("has_selftest", False)),
                },
            )

        edge_counts: dict[str, int] = {}
        seen: set[tuple[str, str, str]] = set()
        for ed in edges:
            rel = str(ed["rel_type"])
            src = str(ed["src_id"])
            dst = str(ed["dst_id"])
            key = (rel, src, dst)
            if key in seen:
                continue
            seen.add(key)
            if rel == "TESTED_ON":
                c.execute(
                    "MATCH (a:Experiment {id:$s}), (b:Cohort {id:$d}) MERGE (a)-[r:TESTED_ON]->(b) SET r.n_samples=$n;",
                    {"s": src, "d": dst, "n": int(ed.get("n_samples") or 0)},
                )
            elif rel == "USES_MODALITY":
                c.execute(
                    "MATCH (a:Experiment {id:$s}), (b:Modality {id:$d}) MERGE (a)-[:USES_MODALITY]->(b);",
                    {"s": src, "d": dst},
                )
            elif rel == "APPLIES_METHOD":
                c.execute(
                    "MATCH (a:Experiment {id:$s}), (b:Method {id:$d}) MERGE (a)-[:APPLIES_METHOD]->(b);",
                    {"s": src, "d": dst},
                )
            elif rel == "YIELDED":
                c.execute(
                    "MATCH (a:Experiment {id:$s}), (b:Outcome {id:$d}) MERGE (a)-[r:YIELDED]->(b) SET r.oreo_score=$sc;",
                    {"s": src, "d": dst, "sc": int(ed.get("oreo_score") or 0)},
                )
            elif rel == "DISTILLED_LESSON":
                c.execute(
                    "MATCH (a:Experiment {id:$s}), (b:Lesson {id:$d}) MERGE (a)-[:DISTILLED_LESSON]->(b);",
                    {"s": src, "d": dst},
                )
            elif rel == "VERIFIED_BY":
                c.execute(
                    "MATCH (a:Experiment {id:$s}), (b:Script {id:$d}) MERGE (a)-[:VERIFIED_BY]->(b);",
                    {"s": src, "d": dst},
                )
            elif rel == "REFERENCES_EXP" and src != dst:
                c.execute(
                    "MATCH (a:Experiment {id:$s}), (b:Experiment {id:$d}) MERGE (a)-[:REFERENCES_EXP]->(b);",
                    {"s": src, "d": dst},
                )
            else:
                continue
            edge_counts[rel] = edge_counts.get(rel, 0) + 1

        return {
            "experiments": len(experiments),
            "cohorts": len(cohorts),
            "lessons": len(lessons),
            "scripts": len(scripts),
            "edges_total": sum(edge_counts.values()),
        }

    def query_cypher(self, cypher: str, params: dict[str, Any] | None = None, *, allow_write: bool = False) -> dict[str, Any]:
        """Execute a Cypher query (strictly read-only by default for agent safety)."""
        if not allow_write and WRITE_CYPHER_RE.search(cypher):
            raise PermissionError("Write Cypher clauses are blocked in read-only mode.")
        res = self._con.execute(cypher, params or {})
        cols = res.get_column_names()
        rows = res.get_all()
        return {"columns": cols, "rows": rows, "row_count": len(rows)}

    def add_experiment_subgraph(
        self,
        *,
        exp: dict[str, Any],
        cohort_ids: list[str],
        modalities: list[str],
        methods: list[str],
        lesson_ids: list[str],
    ) -> None:
        """Incrementally upsert a newly logged experiment into the Kuzu graph."""
        c = self._con
        eid = str(exp["exp_id"])
        oc = str(exp["outcome_class"])
        c.execute(
            "MERGE (x:Experiment {id:$id}) SET x.title=$title, x.wave=$wave, x.outcome_class=$oc, x.oreo_tier=$ot, x.date_str=$dt, x.git_commit=$gc, x.headline=$hl;",
            {
                "id": eid,
                "title": str(exp.get("title") or "")[:240],
                "wave": int(exp.get("wave") or 0),
                "oc": oc,
                "ot": str(exp.get("oreo_tier") or "OREO-0"),
                "dt": str(exp.get("date_str") or ""),
                "gc": str(exp.get("git_commit") or "")[:40],
                "hl": str(exp.get("headline") or "")[:360],
            },
        )
        c.execute(
            "MERGE (o:Outcome {id:$id}) SET o.label=$id, o.is_positive=$pos;",
            {"id": oc, "pos": oc == "POSITIVE"},
        )
        c.execute(
            "MATCH (e:Experiment {id:$e}), (o:Outcome {id:$o}) MERGE (e)-[r:YIELDED]->(o) SET r.oreo_score=$sc;",
            {"e": eid, "o": oc, "sc": int(exp.get("oreo_score") or 0)},
        )
        for cid in cohort_ids:
            c.execute("MERGE (co:Cohort {id:$id}) ON CREATE SET co.name=$id, co.cancer_type='unknown', co.source_repo='user', co.pmid='', co.n_samples=0;", {"id": cid})
            c.execute(
                "MATCH (e:Experiment {id:$e}), (co:Cohort {id:$c}) MERGE (e)-[r:TESTED_ON]->(co) SET r.n_samples=$n;",
                {"e": eid, "c": cid, "n": int(exp.get("n_samples") or 0)},
            )
        for m in modalities:
            c.execute("MERGE (mo:Modality {id:$id}) SET mo.name=$id;", {"id": m})
            c.execute("MATCH (e:Experiment {id:$e}), (mo:Modality {id:$m}) MERGE (e)-[:USES_MODALITY]->(mo);", {"e": eid, "m": m})
        for mt in methods:
            c.execute("MERGE (me:Method {id:$id}) SET me.name=$id;", {"id": mt})
            c.execute("MATCH (e:Experiment {id:$e}), (me:Method {id:$m}) MERGE (e)-[:APPLIES_METHOD]->(me);", {"e": eid, "m": mt})
        for lid in lesson_ids:
            c.execute("MATCH (e:Experiment {id:$e}), (l:Lesson {id:$l}) MERGE (e)-[:DISTILLED_LESSON]->(l);", {"e": eid, "l": lid})

    def neighborhood(self, exp_id: str) -> dict[str, Any]:
        """Return multi-hop biological neighborhood of an experiment."""
        cohorts = self.query_cypher(
            "MATCH (e:Experiment {id:$id})-[r:TESTED_ON]->(c:Cohort) RETURN c.id, c.cancer_type, c.pmid, r.n_samples;",
            {"id": exp_id},
        )["rows"]
        lessons = self.query_cypher(
            "MATCH (e:Experiment {id:$id})-[:DISTILLED_LESSON]->(l:Lesson) RETURN l.id, l.title;",
            {"id": exp_id},
        )["rows"]
        methods = self.query_cypher(
            "MATCH (e:Experiment {id:$id})-[:APPLIES_METHOD]->(m:Method) RETURN m.id;",
            {"id": exp_id},
        )["rows"]
        modalities = self.query_cypher(
            "MATCH (e:Experiment {id:$id})-[:USES_MODALITY]->(m:Modality) RETURN m.id;",
            {"id": exp_id},
        )["rows"]
        scripts = self.query_cypher(
            "MATCH (e:Experiment {id:$id})-[:VERIFIED_BY]->(s:Script) RETURN s.id, s.rel_path, s.kind, s.sha256;",
            {"id": exp_id},
        )["rows"]
        peers = self.query_cypher(
            "MATCH (e:Experiment {id:$id})-[:TESTED_ON]->(c:Cohort)<-[:TESTED_ON]-(other:Experiment) "
            "WHERE other.id <> $id RETURN DISTINCT other.id, other.outcome_class, c.id LIMIT 20;",
            {"id": exp_id},
        )["rows"]
        refs = self.query_cypher(
            "MATCH (e:Experiment {id:$id})-[:REFERENCES_EXP]->(r:Experiment) RETURN DISTINCT r.id, r.outcome_class LIMIT 20;",
            {"id": exp_id},
        )["rows"]
        return {
            "exp_id": exp_id,
            "cohorts": [{"cohort_id": r[0], "cancer_type": r[1], "pmid": r[2], "n_samples": r[3]} for r in cohorts],
            "lessons": [{"lesson_id": r[0], "title": r[1]} for r in lessons],
            "methods": [r[0] for r in methods],
            "modalities": [r[0] for r in modalities],
            "scripts": [{"script_id": r[0], "rel_path": r[1], "kind": r[2], "sha256": r[3]} for r in scripts],
            "shared_cohort_experiments": [{"exp_id": r[0], "outcome_class": r[1], "shared_cohort": r[2]} for r in peers],
            "referenced_experiments": [{"exp_id": r[0], "outcome_class": r[1]} for r in refs],
        }
