"""Unit and negative-control tests for Organon Protocol Addendum Auditor (Rules A1–A10)."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orgabench.addendum_auditor import (
    EvaluationSetProvenance,
    a10_runtime_trajectory_check,
    freeze_bench_slot,
    launcher_preflight_check,
    min_detectable_effect,
    partition_seen_vs_unseen,
    power_gate_admit,
    three_comparison_audit,
    validation_gated_blend_weight,
)


def test_a1_frozen_bench_slot_determinism_and_tamper_detection() -> None:
    s1 = freeze_bench_slot(
        slot_id="pert_slot_1",
        data_hashes={"b.csv": "222", "a.csv": "111"},
        split_sha256="split1",
        scorer_sha256="score1",
        decision_rule="r > max(null, wrong, base)",
        run_command="python3 eval.py",
    )
    s2 = freeze_bench_slot(
        slot_id="pert_slot_1",
        data_hashes={"a.csv": "111", "b.csv": "222"},
        split_sha256="split1",
        scorer_sha256="score1",
        decision_rule="r > max(null, wrong, base)",
        run_command="python3 eval.py",
    )
    assert s1["slot_sha256"] == s2["slot_sha256"]
    s3 = freeze_bench_slot(
        slot_id="pert_slot_1",
        data_hashes={"a.csv": "111", "b.csv": "TAMPERED"},
        split_sha256="split1",
        scorer_sha256="score1",
        decision_rule="r > max(null, wrong, base)",
        run_command="python3 eval.py",
    )
    assert s3["slot_sha256"] != s1["slot_sha256"]


def test_a2_three_comparisons_planted_structure_vs_text_baseline() -> None:
    y = [float(i) for i in range(1, 25)]
    pred = [v + (0.04 if i % 2 == 0 else -0.04) for i, v in enumerate(y)]
    weak_base = [1.0 if i % 3 == 0 else -1.0 for i in range(24)]
    res = three_comparison_audit(y, pred, weak_base, n_shuffles=150, seed=11)
    assert res["beats_all_three"] is True
    assert res["null_reproduces_half_gain"] is False

    # Negative control: strong no-model baseline defeats weak model
    res_fail = three_comparison_audit(y, weak_base, pred, n_shuffles=150, seed=11)
    assert res_fail["beats_all_three"] is False


def test_a3_seen_vs_unseen_partition_no_silent_pooling() -> None:
    out = partition_seen_vs_unseen(
        [
            EvaluationSetProvenance("ccle_2019", "2019-05-01", "2025-01-01", True, 0.35),
            EvaluationSetProvenance("pre_release_unnamed", "2024-06-01", "2025-01-01", False, 0.25),
            EvaluationSetProvenance("post_release_2026", "2026-09-01", "2025-01-01", False, -0.01),
        ]
    )
    assert out["probably_seen_count"] == 2
    assert out["not_named_unseen_count"] == 1
    assert out["silent_pooling_forbidden"] is True


def test_a4_a5_a6_power_launcher_and_zero_sum_diff_edge_case() -> None:
    assert abs(min_detectable_effect(0.1, 100) - 0.028016) < 1e-4
    assert power_gate_admit(0.1, 100, 0.03)["admitted"] is True
    assert power_gate_admit(0.1, 100, 0.01)["admitted"] is False
    assert launcher_preflight_check(
        expected_slot_sha256="h1", observed_slot_sha256="h1", free_memory_mib=4299, min_memory_floor_mib=4300
    ) == (False, "MEMORY_FLOOR_BREACHED_NO_RESUME")

    # Edge case that catches sum(d)==0 bug: d = [+1.0, -1.0] has sum(d)==0 yet sum(d^2)==2.0 > 0!
    w = validation_gated_blend_weight([1.5, 1.5], [1.0, 2.0], [2.0, 1.0])
    assert abs(w - 0.5) < 1e-12
    # Harmful prior must clamp cleanly to 0.0
    assert validation_gated_blend_weight([1.0, 2.0], [1.0, 2.0], [10.0, -5.0]) == 0.0

    with pytest.raises(ValueError):
        min_detectable_effect(0.1, 1)


def test_a10_runtime_trajectory_check() -> None:
    ok = a10_runtime_trajectory_check(
        states=[0.0, 0.5, 1.0], velocities=[0.1, -0.2, 0.0], domain_bounds=(0.0, 1.0), max_velocity_abs=0.5
    )
    assert ok["verdict"] == "OK"
    bad = a10_runtime_trajectory_check(
        states=[0.0, 1.05], velocities=[0.1, 0.1], domain_bounds=(0.0, 1.0), max_velocity_abs=0.5, failed_tolerances=["1e-8"]
    )
    assert bad["verdict"] == "SOLVER_OR_TRANSCRIPTION_ERROR"
    assert bad["is_model_property_claim"] is False
    assert bad["failed_tolerances_reported"] == ["1e-8"]
