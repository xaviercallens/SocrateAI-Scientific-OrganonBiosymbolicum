"""Deterministic Experiment Retrieval & Rerun Engine for AureliaDB.

Allows any agent to retrieve an experiment's stored verifier_script or standalone
sim/ runner from AureliaDB, verify its cryptographic SHA-256 hash against the
recorded ledger, execute it safely in an isolated temporary workspace, and log
an immutable audit receipt into ``experiment_runs``.

Enforces ``04-2`` / ``LL-37`` hold-out protection: refuses any held-out execution
flag (``--run-holdout``, ``--run-registered``) through the automated agent runner.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

import duckdb

FORBIDDEN_RUNNER_MODES = {"run_holdout", "run_registered", "--run-holdout", "--run-registered"}
MAX_DIFF_RE = re.compile(r"max_diff=([0-9eE.+\-]+)")


class HoldoutGuardError(PermissionError):
    """Raised when an agent attempts to execute a locked hold-out mode."""


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _materialize_artifact(
    con: duckdb.DuckDBPyConnection,
    eid: str,
    repo_path: Path | None,
    branch: str,
    rel_path: str,
    dest: Path,
) -> bool:
    """Materialize an exact immutable file from bundled DB artifact_blobs OR git."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fname = Path(rel_path).name
    # 1. Try self-contained artifact_blobs inside AureliaDB first (zero git checkout needed!)
    try:
        b_row = con.execute(
            "SELECT sha256, content FROM artifact_blobs WHERE exp_id = ? AND filename = ? LIMIT 1",
            [eid, fname],
        ).fetchone()
        if b_row and b_row[1]:
            if _sha256_text(b_row[1]) == b_row[0]:
                dest.write_text(b_row[1], encoding="utf-8")
                return True
    except Exception:
        pass

    # 2. Fall back to local git repository if provided via --repo or AURELIADB_SOURCE_REPO
    if repo_path is not None and repo_path.exists():
        return _materialize_repo_artifact(repo_path, branch, rel_path, dest)
    return False


def _materialize_repo_artifact(repo_path: Path, branch: str, rel_path: str, dest: Path) -> bool:
    """Extract an exact immutable file from git (branch or origin/main) into dest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    refs = []
    if branch:
        refs.extend([f"origin/{branch}", branch])
    refs.append("origin/main")
    for ref in refs:
        r = subprocess.run(
            ["git", "-C", str(repo_path), "show", f"{ref}:{rel_path}"],
            capture_output=True,
        )
        if r.returncode == 0:
            dest.write_bytes(r.stdout)
            return True
    p_local = repo_path / rel_path
    if p_local.is_file():
        dest.write_bytes(p_local.read_bytes())
        return True
    return False


def rerun_experiment(
    con: duckdb.DuckDBPyConnection,
    exp_id: str,
    *,
    mode: str = "offline_verifier",
    repo_path: Path | None = None,
    timeout_s: int = 120,
    agent_actor: str = "lia-runner",
) -> dict[str, Any]:
    """Retrieve and deterministically rerun an experiment's verifier or selftest.

    Supported safe modes:
      - ``offline_verifier``: run stored embedded ``verifier_script`` with ``--offline``
      - ``live_verifier``: run stored embedded ``verifier_script`` live against public APIs
      - ``selftest``: run stored ``sim/*.py`` script with ``--selftest`` (offline, zero hold-out)
    """
    if mode in FORBIDDEN_RUNNER_MODES or "holdout" in mode.lower():
        raise HoldoutGuardError(
            f"Refused mode '{mode}': automated AureliaDB reruns enforce 04-2 / LL-37 hold-out isolation."
        )

    exp_norm = exp_id.strip().upper()
    row_exp = con.execute(
        "SELECT exp_id, branch, json_path, psv_path, facts_path, verifier_sha256 FROM experiments WHERE UPPER(exp_id) = ?",
        [exp_norm],
    ).fetchone()
    if row_exp is None:
        raise KeyError(f"Experiment '{exp_id}' not found in AureliaDB.")
    eid, branch, json_path, psv_path, facts_path, expected_vsha = row_exp

    if mode in ("offline_verifier", "live_verifier"):
        sc_row = con.execute(
            "SELECT script_id, sha256, source_code FROM scripts WHERE exp_id = ? AND kind = 'embedded_verifier' LIMIT 1",
            [eid],
        ).fetchone()
        if sc_row is None:
            raise LookupError(f"Experiment '{eid}' has no embedded verifier_script stored in AureliaDB.")
        script_id, stored_sha, source_code = sc_row
        actual_sha = _sha256_text(source_code)
        sha_ok = (actual_sha == stored_sha) and (not expected_vsha or actual_sha == expected_vsha)

        if repo_path is None:
            env_repo = os.environ.get("AURELIADB_SOURCE_REPO", "").strip()
            if env_repo:
                repo_path = Path(env_repo)
            else:
                meta_r = con.execute("SELECT value FROM aurelia_meta WHERE key = 'source_repo_path'").fetchone()
                if meta_r and meta_r[0] and not str(meta_r[0]).startswith("http"):
                    repo_path = Path(meta_r[0])

        with tempfile.TemporaryDirectory(prefix=f"lia_rerun_{eid}_") as td:
            tdp = Path(td)
            vfile = tdp / f"verify_{eid.lower()}.py"
            vfile.write_text(source_code, encoding="utf-8")

            js_local = tdp / Path(json_path).name if json_path else None
            psv_local = tdp / Path(psv_path).name if psv_path else None
            if json_path and js_local is not None:
                ok_j = _materialize_artifact(con, eid, repo_path, branch or "", json_path, js_local)
                if not ok_j:
                    raise FileNotFoundError(
                        f"Could not materialize {json_path} from bundled blobs or --repo / AURELIADB_SOURCE_REPO."
                    )
            if psv_path and psv_local is not None:
                _materialize_artifact(con, eid, repo_path, branch or "", psv_path, psv_local)
            if facts_path:
                _materialize_artifact(con, eid, repo_path, branch or "", facts_path, tdp / Path(facts_path).name)

            # Inspect CLI signature from verifier source so we pass exact flags (--json/--psv vs --results-dir)
            cmd = [sys.executable, str(vfile)]
            if "--json" in source_code and js_local is not None:
                cmd.extend(["--json", str(js_local)])
            if "--psv" in source_code and psv_local is not None and psv_local.exists():
                cmd.extend(["--psv", str(psv_local)])
            if "--results-dir" in source_code:
                cmd.extend(["--results-dir", str(tdp)])
            if "--repo" in source_code and repo_path is not None and repo_path.exists():
                cmd.extend(["--repo", str(repo_path)])
            if mode == "offline_verifier" and "--offline" in source_code:
                cmd.append("--offline")

            t0 = time.perf_counter()
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s, cwd=str(tdp))
            dur_ms = (time.perf_counter() - t0) * 1000.0

    elif mode == "selftest":
        sc_row = con.execute(
            """
            SELECT script_id, rel_path, branch, sha256, source_code
            FROM scripts
            WHERE (exp_id = ? OR UPPER(script_id) = ? OR UPPER(rel_path) LIKE ?)
              AND has_selftest = TRUE
            ORDER BY CASE WHEN kind = 'registered_runner' THEN 0 ELSE 1 END
            LIMIT 1
            """,
            [eid, exp_norm, f"%{exp_norm.lower()}%"],
        ).fetchone()
        if sc_row is None:
            raise LookupError(f"No --selftest runnable script linked to '{eid}'.")
        script_id, rel_path, sc_branch, stored_sha, source_code = sc_row
        actual_sha = _sha256_text(source_code)
        sha_ok = actual_sha == stored_sha

        env_repo = os.environ.get("AURELIADB_SOURCE_REPO", "").strip()
        repo_p = repo_path or (Path(env_repo) if env_repo else None)
        if repo_p is None:
            meta_r = con.execute("SELECT value FROM aurelia_meta WHERE key = 'source_repo_path'").fetchone()
            if meta_r and meta_r[0] and not str(meta_r[0]).startswith("http"):
                repo_p = Path(meta_r[0])

        with tempfile.TemporaryDirectory(prefix=f"lia_selftest_{eid}_") as td:
            tdp = Path(td)
            # Materialize helper sim/*.py modules directly from AureliaDB so reruns are self-contained
            sim_dir = tdp / "sim"
            sim_dir.mkdir(parents=True, exist_ok=True)
            for h_rel, h_src in con.execute(
                "SELECT rel_path, source_code FROM scripts WHERE rel_path LIKE 'sim/%.py' AND kind IN ('sim_script', 'registered_runner')"
            ).fetchall():
                if h_rel and h_src:
                    (sim_dir / Path(h_rel).name).write_text(h_src, encoding="utf-8")
            sfile = sim_dir / Path(rel_path).name
            sfile.write_text(source_code, encoding="utf-8")
            env = dict(os.environ)
            env["PYTHONPATH"] = f"{sim_dir}{os.pathsep}{tdp}" + (
                f"{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else ""
            )
            env_cwd = str(repo_p) if (repo_p and repo_p.exists()) else str(tdp)
            t0 = time.perf_counter()
            proc = subprocess.run(
                [sys.executable, str(sfile), "--selftest"],
                capture_output=True,
                text=True,
                timeout=timeout_s,
                cwd=env_cwd,
                env=env,
            )
            dur_ms = (time.perf_counter() - t0) * 1000.0
    else:
        raise ValueError(f"Unsupported rerun mode '{mode}'. Use offline_verifier, live_verifier, or selftest.")

    stdout = (proc.stdout or "").strip()
    stderr = (proc.stderr or "").strip()
    m_diff = MAX_DIFF_RE.search(stdout)
    max_diff = float(m_diff.group(1)) if m_diff else None
    passed = proc.returncode == 0 and sha_ok

    run_id = f"run_{uuid.uuid4().hex[:12]}"
    con.execute(
        """
        INSERT INTO experiment_runs (
            run_id, exp_id, script_id, mode, exit_code, passed, duration_ms,
            sha256_verified, max_diff, stdout_excerpt, stderr_excerpt, agent_actor
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            run_id,
            eid,
            script_id,
            mode,
            int(proc.returncode),
            bool(passed),
            round(float(dur_ms), 2),
            bool(sha_ok),
            max_diff,
            stdout[:1500],
            stderr[:1000],
            agent_actor,
        ],
    )
    return {
        "run_id": run_id,
        "exp_id": eid,
        "script_id": script_id,
        "mode": mode,
        "exit_code": int(proc.returncode),
        "passed": bool(passed),
        "sha256_verified": bool(sha_ok),
        "duration_ms": round(float(dur_ms), 2),
        "max_diff": max_diff,
        "stdout": stdout[:1000],
        "stderr": stderr[:500],
    }
