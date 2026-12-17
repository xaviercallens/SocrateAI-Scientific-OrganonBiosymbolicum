#!/usr/bin/env python3
"""Organon Protocol Addendum (December 2026) — Executable Auditor for Rules A1–A10.

Pure Python 3.11+ standard-library implementation enforcing the ten rules of
`protocol/ORGANON_PROTOCOL_ADDENDUM_2026-12.md`:
  - A1: Canonical SHA-256 frozen bench slot fingerprinting.
  - A2: Mandatory three-comparison audit (matched chance shuffle + 50% flag, wrong-object shift, no-model baseline).
  - A3: Seen-vs-unseen provenance partition refusing silent pooling.
  - A4: Power-before-GPU-hours minimum detectable effect (MDE) admission gate.
  - A5: Fail-closed launcher integrity (pinned hash match + memory-floor guard).
  - A6: Validation-gated weak-prior shrinkage weight `w* in [0, 1]` (may be 0).
  - A10: Runtime dynamic-simulation invariant check flagging solver/transcription error (never model property).

Usage:
  python3 -B -P orgabench/addendum_auditor.py --selftest
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import random
from typing import Any, Mapping, Sequence


def _finite_list(xs: Sequence[float], name: str) -> list[float]:
    out: list[float] = []
    for idx, val in enumerate(xs):
        f = float(val)
        if not math.isfinite(f):
            raise ValueError(f"{name}[{idx}] must be finite, got {val!r}")
        out.append(f)
    return out


def _pearson(xs: Sequence[float], ys: Sequence[float]) -> float:
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("Pearson requires equal-length sequences of length >= 2")
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0.0 or dy == 0.0:
        return 0.0
    return num / (dx * dy)


# --- Rule A1: Frozen Bench Slot ---
def freeze_bench_slot(
    *,
    slot_id: str,
    data_hashes: Mapping[str, str],
    split_sha256: str,
    scorer_sha256: str,
    decision_rule: str,
    run_command: str,
) -> dict[str, Any]:
    """Return a canonical SHA-256-sealed frozen bench slot descriptor (Rule A1)."""
    if not slot_id.strip():
        raise ValueError("slot_id must be non-empty")
    payload = {
        "slot_id": slot_id.strip(),
        "data_hashes": dict(sorted((str(k), str(v)) for k, v in data_hashes.items())),
        "split_sha256": str(split_sha256),
        "scorer_sha256": str(scorer_sha256),
        "decision_rule": str(decision_rule),
        "run_command": str(run_command),
    }
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    payload["slot_sha256"] = hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return payload


# --- Rule A2: Three Mandatory Comparisons ---
def three_comparison_audit(
    y_true: Sequence[float],
    y_pred: Sequence[float],
    y_baseline: Sequence[float],
    *,
    n_shuffles: int = 200,
    seed: int = 42,
) -> dict[str, Any]:
    """Evaluate a model against matched chance, cyclic wrong-object shift, and no-model baseline (Rule A2)."""
    yt = _finite_list(y_true, "y_true")
    yp = _finite_list(y_pred, "y_pred")
    yb = _finite_list(y_baseline, "y_baseline")
    if not (len(yt) == len(yp) == len(yb)) or len(yt) < 3:
        raise ValueError("y_true, y_pred, y_baseline must share equal length >= 3")
    if n_shuffles < 10:
        raise ValueError("n_shuffles must be >= 10")

    r_model = _pearson(yt, yp)
    r_baseline = _pearson(yt, yb)
    r_wrong = _pearson(yt, yp[1:] + yp[:1])

    rng = random.Random(int(seed))
    null_vals: list[float] = []
    buf = list(yp)
    for _ in range(n_shuffles):
        rng.shuffle(buf)
        null_vals.append(_pearson(yt, buf))
    r_null_mean = sum(null_vals) / len(null_vals)
    null_share = (r_null_mean / r_model) if r_model > 0.0 else 1.0
    null_reproduces_half = bool(r_model > 0.0 and r_null_mean >= 0.5 * r_model)
    beats_all_three = bool(r_model > r_null_mean and r_model > r_wrong and r_model > r_baseline and not null_reproduces_half)
    return {
        "r_model": round(r_model, 6),
        "r_baseline": round(r_baseline, 6),
        "r_wrong_object": round(r_wrong, 6),
        "r_null_mean": round(r_null_mean, 6),
        "null_gain_share": round(null_share, 6),
        "null_reproduces_half_gain": null_reproduces_half,
        "beats_all_three": beats_all_three,
    }


# --- Rule A3: Seen vs Unseen Provenance Partition ---
@dataclass(frozen=True)
class EvaluationSetProvenance:
    dataset_id: str
    public_deposit_date: str  # ISO YYYY-MM-DD
    model_release_date: str   # ISO YYYY-MM-DD
    named_in_training_data: bool
    score: float


def partition_seen_vs_unseen(records: Sequence[EvaluationSetProvenance]) -> dict[str, Any]:
    """Partition evaluation cohorts into `probably_seen` vs `not_named_unseen` without silent pooling (Rule A3)."""
    probably_seen: list[dict[str, Any]] = []
    not_named: list[dict[str, Any]] = []
    for rec in records:
        entry = {
            "dataset_id": rec.dataset_id,
            "public_deposit_date": rec.public_deposit_date,
            "model_release_date": rec.model_release_date,
            "named_in_training_data": rec.named_in_training_data,
            "score": float(rec.score),
        }
        if rec.named_in_training_data or (rec.public_deposit_date <= rec.model_release_date):
            probably_seen.append(entry)
        else:
            not_named.append(entry)
    return {
        "probably_seen_count": len(probably_seen),
        "not_named_unseen_count": len(not_named),
        "probably_seen_mean": round(sum(x["score"] for x in probably_seen) / len(probably_seen), 6) if probably_seen else None,
        "not_named_unseen_mean": round(sum(x["score"] for x in not_named) / len(not_named), 6) if not_named else None,
        "silent_pooling_forbidden": True,
        "probably_seen": probably_seen,
        "not_named_unseen": not_named,
    }


# --- Rule A4: Power Before GPU Hours ---
def min_detectable_effect(
    item_std: float,
    n_items: int,
    *,
    z_alpha: float = 1.96,
    z_beta: float = 0.8416,
) -> float:
    """Two-sided minimum detectable effect `(z_alpha + z_beta) * sigma / sqrt(N)` (Rule A4)."""
    if not math.isfinite(item_std) or item_std <= 0.0:
        raise ValueError("item_std must be finite and > 0")
    if n_items < 2:
        raise ValueError("n_items must be >= 2")
    return (z_alpha + z_beta) * item_std / math.sqrt(float(n_items))


def power_gate_admit(item_std: float, n_items: int, target_gain: float) -> dict[str, Any]:
    """Refuse GPU launch if target_gain < minimum detectable effect (Rule A4)."""
    if not math.isfinite(target_gain) or target_gain <= 0.0:
        raise ValueError("target_gain must be finite and > 0")
    mde = min_detectable_effect(item_std, n_items)
    return {
        "admitted": bool(target_gain >= mde),
        "mde": round(mde, 6),
        "target_gain": round(target_gain, 6),
        "min_required_n": int(math.ceil((((1.96 + 0.8416) * item_std) / target_gain) ** 2)),
    }


# --- Rule A5: Fail-Closed One-Run Launcher Check ---
def launcher_preflight_check(
    *,
    expected_slot_sha256: str,
    observed_slot_sha256: str,
    free_memory_mib: int,
    min_memory_floor_mib: int,
) -> tuple[bool, str]:
    """Fail-closed preflight enforcing pinned hash match and memory floor without resume (Rule A5)."""
    if expected_slot_sha256 != observed_slot_sha256:
        return (False, "HASH_MISMATCH_AMENDMENT_REQUIRED")
    if free_memory_mib < min_memory_floor_mib:
        return (False, "MEMORY_FLOOR_BREACHED_NO_RESUME")
    return (True, "ADMITTED")


# --- Rule A6: Validation-Gated Weak Prior ---
def validation_gated_blend_weight(
    y_val: Sequence[float],
    ref_val: Sequence[float],
    prior_val: Sequence[float],
) -> float:
    """Exact MSE-optimal shrinkage weight `w* in [0, 1]` on validation split (may be 0.0, Rule A6)."""
    yv = _finite_list(y_val, "y_val")
    rv = _finite_list(ref_val, "ref_val")
    pv = _finite_list(prior_val, "prior_val")
    if not (len(yv) == len(rv) == len(pv)) or not yv:
        raise ValueError("y_val, ref_val, prior_val must be non-empty and equal length")
    d = [p - r for p, r in zip(pv, rv)]
    res = [y - r for y, r in zip(yv, rv)]
    denom = sum(di * di for di in d)
    if denom == 0.0:
        return 0.0
    w_raw = sum(ri * di for ri, di in zip(res, d)) / denom
    return max(0.0, min(1.0, w_raw))


# --- Rule A10: Runtime Simulation Invariant Check ---
def a10_runtime_trajectory_check(
    *,
    states: Sequence[float],
    velocities: Sequence[float],
    domain_bounds: tuple[float, float],
    max_velocity_abs: float,
    failed_tolerances: Sequence[str] = (),
) -> dict[str, Any]:
    """Check runtime trajectory invariants backed by proved statements; flag solver error on violation (Rule A10)."""
    lo, hi = domain_bounds
    if lo >= hi or max_velocity_abs <= 0.0:
        raise ValueError("Invalid domain_bounds or max_velocity_abs")
    st = _finite_list(states, "states")
    vel = _finite_list(velocities, "velocities")
    boundary_ok = all(lo <= s <= hi for s in st)
    velocity_ok = all(abs(v) <= max_velocity_abs for v in vel)
    verdict = "OK" if (boundary_ok and velocity_ok) else "SOLVER_OR_TRANSCRIPTION_ERROR"
    return {
        "verdict": verdict,
        "boundary_ok": boundary_ok,
        "velocity_ok": velocity_ok,
        "failed_tolerances_reported": list(failed_tolerances),
        "is_model_property_claim": False,
    }


def _selftest() -> int:
    s1 = freeze_bench_slot(
        slot_id="slot_demo_v1",
        data_hashes={"matrix.tsv": "aaa111"},
        split_sha256="bbb222",
        scorer_sha256="ccc333",
        decision_rule="r_model > max(r_null, r_wrong, r_base)",
        run_command="python3 run.py --seed 0",
    )
    assert len(s1["slot_sha256"]) == 64

    y = [float(i) for i in range(1, 21)]
    good = [v + (0.05 if i % 2 == 0 else -0.05) for i, v in enumerate(y)]
    base = [1.0 if i % 3 == 0 else -1.0 for i in range(20)]
    a2_ok = three_comparison_audit(y, good, base, n_shuffles=100, seed=7)
    assert a2_ok["beats_all_three"] is True
    a2_bad = three_comparison_audit(y, base, good, n_shuffles=100, seed=7)
    assert a2_bad["beats_all_three"] is False

    part = partition_seen_vs_unseen(
        [
            EvaluationSetProvenance("seen_line", "2023-01-01", "2025-06-01", True, 0.42),
            EvaluationSetProvenance("unseen_line", "2026-08-01", "2025-06-01", False, 0.01),
        ]
    )
    assert part["probably_seen_count"] == 1 and part["not_named_unseen_count"] == 1

    assert power_gate_admit(0.10, 100, 0.05)["admitted"] is True
    assert power_gate_admit(0.10, 25, 0.01)["admitted"] is False
    assert launcher_preflight_check(
        expected_slot_sha256="abc", observed_slot_sha256="xyz", free_memory_mib=8000, min_memory_floor_mib=4300
    )[0] is False
    assert validation_gated_blend_weight([1.0, 2.0], [1.0, 2.0], [2.0, 1.0]) == 0.0
    assert abs(validation_gated_blend_weight([1.5, 1.5], [1.0, 2.0], [2.0, 1.0]) - 0.5) < 1e-12
    assert a10_runtime_trajectory_check(states=[0.1, 0.9], velocities=[0.2, -0.3], domain_bounds=(0.0, 1.0), max_velocity_abs=1.0)["verdict"] == "OK"
    assert a10_runtime_trajectory_check(states=[0.1, 1.2], velocities=[0.2, -0.3], domain_bounds=(0.0, 1.0), max_velocity_abs=1.0)["verdict"] == "SOLVER_OR_TRANSCRIPTION_ERROR"
    print("ADDENDUM_AUDITOR_SELFTEST_PASS")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    ns = parser.parse_args()
    if ns.selftest:
        raise SystemExit(_selftest())
