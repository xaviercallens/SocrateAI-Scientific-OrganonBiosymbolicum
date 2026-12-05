#!/usr/bin/env python3
"""OrgaBench v2.2 — Zero-Network Anti-Leakage & Conformal Calibration Invariants.

Pure Python 3.11+ standard-library reference implementation of the five core
quantitative safeguards derived across Organon Biosymbolicum review rounds
REV-01 through REV-19:
  1. features_only_within_sample_z (Rule 11-5: zero target-y coupling)
  2. conformal_efficiency_metrics (Rules 13-15, 18-2, 19-2: coverage + width ratios + flat_band + Winkler + over-coverage)
  3. exact_cohort_permutation (Rule 13-16: exact C! Spearman cohort permutation & exact attainable floor)
  4. kish_ess_and_floor_saturation (D128/D132 + Lean Module #43: Kish ESS & floor saturation)
  5. context_baseline_contrast (Rules 15-2, 19-3: wins, complement, worst cell & win-vs-mean check)

Usage:
  python3 -B -P orgabench/invariants.py --selftest
"""

from __future__ import annotations

import argparse
import itertools
import math
import statistics
import sys
from typing import Any, Dict, List, Sequence


def _as_finite_floats(values: Sequence[float], name: str) -> List[float]:
    out: List[float] = []
    for idx, v in enumerate(values):
        f = float(v)
        if not math.isfinite(f):
            raise ValueError(f"{name}[{idx}] must be finite, got {v!r}")
        out.append(f)
    return out


def _linear_quantile(values: Sequence[float], q: float) -> float:
    """Deterministic linear-interpolated empirical quantile matching standard type-7 definition."""
    if not values:
        raise ValueError("values must be non-empty")
    if not (math.isfinite(q) and 0.0 <= q <= 1.0):
        raise ValueError(f"quantile q must be finite and in [0, 1], got {q}")
    xs = sorted(_as_finite_floats(values, "values"))
    n = len(xs)
    if n == 1:
        return xs[0]
    pos = q * (n - 1)
    lo_idx = int(math.floor(pos))
    hi_idx = int(math.ceil(pos))
    if lo_idx == hi_idx:
        return xs[lo_idx]
    frac = pos - lo_idx
    return xs[lo_idx] * (1.0 - frac) + xs[hi_idx] * frac


def _average_ranks(values: Sequence[float]) -> List[float]:
    """Assign 1-based average ranks deterministically (handles ties cleanly)."""
    n = len(values)
    indexed = sorted(enumerate(values), key=lambda kv: (kv[1], kv[0]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i + 1
        while j < n and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[indexed[k][0]] = avg_rank
        i = j
    return ranks


def _pearson(xs: Sequence[float], ys: Sequence[float]) -> float:
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs)
    dy = sum((y - my) ** 2 for y in ys)
    denom = math.sqrt(dx * dy)
    if denom <= 0.0:
        return 0.0
    val = num / denom
    return max(-1.0, min(1.0, val))


def features_only_within_sample_z(X: Sequence[Sequence[float]], eps: float = 1e-12) -> List[List[float]]:
    """Standardize ONLY the feature matrix X row-wise (within each sample).

    By construction, this function never accepts target vector `y`, preventing
    the per-sample target-feature coupling leakage documented in D112 (Rule 11-5).
    Constant rows (std <= eps) are mapped deterministically to all 0.0.
    """
    if not X:
        raise ValueError("X must contain at least one sample row")
    n_cols = len(X[0])
    if n_cols == 0:
        raise ValueError("X must contain at least one feature column")
    if not (math.isfinite(eps) and eps >= 0.0):
        raise ValueError(f"eps must be finite and non-negative, got {eps}")
    out: List[List[float]] = []
    for row_idx, row in enumerate(X):
        if len(row) != n_cols:
            raise ValueError(f"Row {row_idx} has length {len(row)}, expected {n_cols}")
        vals = _as_finite_floats(row, f"X[{row_idx}]")
        mean = sum(vals) / n_cols
        var = sum((v - mean) ** 2 for v in vals) / n_cols
        std = math.sqrt(var)
        if std <= eps:
            out.append([0.0 for _ in vals])
        else:
            out.append([(v - mean) / std for v in vals])
    return out


def conformal_efficiency_metrics(
    y_train: Sequence[float],
    y_test: Sequence[float],
    lo: Sequence[float],
    hi: Sequence[float],
    alpha: float = 0.10,
) -> Dict[str, Any]:
    """Compute honest conformal coverage, width ratios, flat_band span, Winkler score, and over-coverage flags.

    Enforces:
      - Rule 13-15: width_to_marginal_ratio & near_marginal_uninformative (>= 0.90)
      - Rule 13-15 / ml-statistical-invariants: flat_band = q99(y_train) - q01(y_train)
      - Rule 18-2: under_covers (< 1 - alpha) reported beside width
      - Rule 19-2: over_covers_gt_004 (> (1 - alpha) + 0.04) flagged explicitly
    """
    if not (math.isfinite(alpha) and 0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be finite and lie in (0, 1), got {alpha}")
    n = len(y_test)
    if n == 0 or len(lo) != n or len(hi) != n:
        raise ValueError("y_test, lo, and hi must be non-empty and have equal length")
    if not y_train:
        raise ValueError("y_train must be non-empty to compute the no-model marginal interval")

    y_tr = _as_finite_floats(y_train, "y_train")
    y_te = _as_finite_floats(y_test, "y_test")
    lo_f = _as_finite_floats(lo, "lo")
    hi_f = _as_finite_floats(hi, "hi")

    nominal = 1.0 - alpha
    covered = 0
    widths: List[float] = []
    winklers: List[float] = []
    for y_i, l_i, h_i in zip(y_te, lo_f, hi_f):
        if l_i > h_i:
            raise ValueError(f"Invalid interval: lo ({l_i}) > hi ({h_i})")
        w = h_i - l_i
        widths.append(w)
        if l_i <= y_i <= h_i:
            covered += 1
        below = max(0.0, l_i - y_i)
        above = max(0.0, y_i - h_i)
        winklers.append(w + (2.0 / alpha) * (below + above))

    coverage = covered / n
    mean_width = sum(widths) / n
    median_width = statistics.median(widths)

    marg_lo = _linear_quantile(y_tr, alpha / 2.0)
    marg_hi = _linear_quantile(y_tr, 1.0 - alpha / 2.0)
    marginal_width = marg_hi - marg_lo
    if marginal_width <= 0.0:
        raise ValueError("marginal_width on y_train is zero (degenerate constant training target)")
    width_to_marginal_ratio = mean_width / marginal_width

    # Raw training span q99 - q01 (flat_band) matching ml-statistical-invariants.md
    q01_train = _linear_quantile(y_tr, 0.01)
    q99_train = _linear_quantile(y_tr, 0.99)
    flat_band_train = q99_train - q01_train
    if flat_band_train <= 0.0:
        raise ValueError("y_train q99 - q01 flat_band span is zero (degenerate constant training target)")
    width_to_span_ratio = mean_width / flat_band_train

    winkler_score = sum(winklers) / n
    under_covers = coverage < nominal - 1e-12
    over_covers_gt_004 = coverage > (nominal + 0.04) + 1e-12
    near_marginal_uninformative = width_to_marginal_ratio >= 0.90

    return {
        "n_test": n,
        "alpha": alpha,
        "nominal_target": nominal,
        "coverage": coverage,
        "mean_width": mean_width,
        "median_width": median_width,
        "marginal_width": marginal_width,
        "width_to_marginal_ratio": width_to_marginal_ratio,
        "y_train_q01": q01_train,
        "y_train_q99": q99_train,
        "flat_band_train": flat_band_train,
        "width_to_span_ratio": width_to_span_ratio,
        "winkler_score": winkler_score,
        "under_covers": under_covers,
        "over_covers_gt_004": over_covers_gt_004,
        "near_marginal_uninformative": near_marginal_uninformative,
    }


def exact_cohort_permutation(
    cohort_ns: Sequence[float],
    shifts: Sequence[float],
    max_cohorts: int = 8,
) -> Dict[str, Any]:
    """Compute exact C! cohort-level Spearman permutation test and exact attainable floor (Rule 13-16).

    Evaluates Spearman rank correlation rho(cohort_ns, pi(shifts)) over all C!
    permutations of `shifts`. Because Spearman rank correlation is symmetric under
    rank reflection when ranks are untied, every nonzero |rho| appears at least
    twice, yielding an exact attainable two-sided floor of 2 / C! (0.333333 for
    C = 3; 0.083333 for C = 4; 0.016667 for C = 5). Computing the attainable floor
    directly from the enumerated permutation distribution guarantees that
    `p_two_sided >= attainable_floor_two_sided` holds unconditionally even with ties.
    """
    c = len(cohort_ns)
    if c == 0 or len(shifts) != c:
        raise ValueError("cohort_ns and shifts must be non-empty and have equal length")
    if c > max_cohorts:
        raise ValueError(f"Exact C! enumeration capped at max_cohorts={max_cohorts}, got {c}")

    ns = _as_finite_floats(cohort_ns, "cohort_ns")
    sh = _as_finite_floats(shifts, "shifts")
    r_ns = _average_ranks(ns)
    r_sh = _average_ranks(sh)

    n_perms = math.factorial(c)
    obs_rho = _pearson(r_ns, r_sh)
    perm_rhos = [_pearson(r_ns, perm) for perm in itertools.permutations(r_sh)]

    tol = 1e-12
    ge_one_sided = sum(1 for r in perm_rhos if r >= obs_rho - tol)
    ge_two_sided = sum(1 for r in perm_rhos if abs(r) >= abs(obs_rho) - tol)

    p_one_sided = ge_one_sided / n_perms
    p_two_sided = ge_two_sided / n_perms

    # Exact attainable floors computed directly from the permutation distribution
    max_rho = max(perm_rhos)
    max_abs_rho = max(abs(r) for r in perm_rhos)
    attainable_floor_one_sided = sum(1 for r in perm_rhos if r >= max_rho - tol) / n_perms
    attainable_floor_two_sided = sum(1 for r in perm_rhos if abs(r) >= max_abs_rho - tol) / n_perms
    alpha_005_unreachable = attainable_floor_two_sided >= 0.05 - tol

    return {
        "n_cohorts": c,
        "n_permutations": n_perms,
        "observed_spearman_rho": obs_rho,
        "p_one_sided": p_one_sided,
        "p_two_sided": p_two_sided,
        "attainable_floor_one_sided": attainable_floor_one_sided,
        "attainable_floor_two_sided": attainable_floor_two_sided,
        "alpha_005_unreachable": alpha_005_unreachable,
    }


def kish_ess_and_floor_saturation(
    w_cal: Sequence[float],
    lo_clip: float,
    tol: float = 1e-12,
) -> Dict[str, Any]:
    """Compute exact Kish Effective Sample Size and lower-clip floor saturation fraction.

    Directly mirrors empirical diagnostics in D128/D132 and the formal bounded-ratio
    ESS sandwich `(m / M)^2 * |s| <= ESS <= |s|` proven in Lean 4 Module #43 (D129).
    """
    n = len(w_cal)
    if n == 0:
        raise ValueError("w_cal must be non-empty")
    ws = _as_finite_floats(w_cal, "w_cal")
    if any(w <= 0.0 for w in ws):
        raise ValueError("All calibration weights w_cal must be strictly positive")
    lo_c = float(lo_clip)
    if not (math.isfinite(lo_c) and math.isfinite(tol) and tol >= 0.0):
        raise ValueError("lo_clip and tol must be finite (and tol >= 0)")

    sum_w = sum(ws)
    sum_w_sq = sum(w * w for w in ws)
    ess = (sum_w * sum_w) / sum_w_sq
    ess_ratio = ess / n
    floor_saturated = sum(1 for w in ws if w <= lo_c + tol)
    cal_floor_saturated_frac = floor_saturated / n
    min_w = min(ws)
    max_w = max(ws)
    theoretical_ess_floor = ((min_w / max_w) ** 2) * n

    return {
        "n_cal": n,
        "kish_ess": ess,
        "ess_ratio": ess_ratio,
        "lo_clip": lo_c,
        "cal_floor_saturated_count": floor_saturated,
        "cal_floor_saturated_frac": cal_floor_saturated_frac,
        "min_weight": min_w,
        "max_weight": max_w,
        "max_to_min_ratio": max_w / min_w,
        "theoretical_ess_floor": theoretical_ess_floor,
    }


def context_baseline_contrast(
    r2_full: Sequence[float],
    r2_context: Sequence[float],
    labels: Sequence[str],
) -> Dict[str, Any]:
    """Compare full model vs standalone F2_context_only baseline with complement & worst cell.

    Enforces:
      - Rule 15-2: wins, complement (matched/beaten by context-only), median, min, max,
        and explicitly named single worst cell with deterministic tie-breaking.
      - Rule 19-3: explicit flag `win_mean_disagree` whenever win majority and mean delta
        have opposite signs so prose MUST print mean beside win count.
    """
    n = len(r2_full)
    if n == 0 or len(r2_context) != n or len(labels) != n:
        raise ValueError("r2_full, r2_context, and labels must be non-empty and equal length")

    full_vals = _as_finite_floats(r2_full, "r2_full")
    ctx_vals = _as_finite_floats(r2_context, "r2_context")

    rows = [
        (f_val - c_val, str(lbl), f_val, c_val)
        for f_val, c_val, lbl in zip(full_vals, ctx_vals, labels)
    ]

    deltas = [r[0] for r in rows]
    wins = sum(1 for d in deltas if d > 0.0)
    complement = n - wins
    mean_delta = sum(deltas) / n
    median_delta = statistics.median(deltas)
    # Deterministic tie-breaking by (delta, label)
    worst_delta, worst_label, worst_full, worst_ctx = min(rows, key=lambda r: (r[0], r[1]))
    best_delta, best_label, _, _ = max(rows, key=lambda r: (r[0], r[1]))

    win_mean_disagree = (wins > complement and mean_delta < 0.0) or (
        wins < complement and mean_delta > 0.0
    )

    return {
        "n_cells": n,
        "wins": wins,
        "complement": complement,
        "mean_delta": mean_delta,
        "median_delta": median_delta,
        "min_delta": worst_delta,
        "max_delta": best_delta,
        "worst_cell": {
            "label": worst_label,
            "delta": worst_delta,
            "r2_full": worst_full,
            "r2_context": worst_ctx,
        },
        "best_cell": {
            "label": best_label,
            "delta": best_delta,
        },
        "win_mean_disagree": win_mean_disagree,
    }


def _expect_value_error(fn: Any, *args: Any, **kwargs: Any) -> None:
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError from {fn.__name__}")


def run_selftest() -> int:
    # 1. features_only_within_sample_z: zero target coupling & exact row standardization
    X = [[1.0, 2.0, 3.0, 4.0], [10.0, 10.0, 10.0, 10.0], [-2.0, 0.0, 2.0, 4.0]]
    Z1 = features_only_within_sample_z(X)
    Z2 = features_only_within_sample_z(X)
    assert Z1 == Z2, "Non-deterministic standardization"
    assert abs(sum(Z1[0]) / 4.0) < 1e-12
    assert abs(sum(v * v for v in Z1[0]) / 4.0 - 1.0) < 1e-12
    assert Z1[1] == [0.0, 0.0, 0.0, 0.0], "Constant row should map to zeros"
    try:
        features_only_within_sample_z(X, y=[1.0, 2.0, 3.0])  # type: ignore[call-arg]
        raise AssertionError("Should not accept target y")
    except TypeError:
        pass

    # 2. conformal_efficiency_metrics: nominal, under-covering (18-2), over-covering > +0.04 (19-2), train flat_band
    y_tr = [float(i) for i in range(100)]
    y_te = [float(i) for i in range(20)]
    lo_a = [y - 1.0 if i < 18 else y + 1.0 for i, y in enumerate(y_te)]
    hi_a = [y + 1.0 if i < 18 else y + 3.0 for i, y in enumerate(y_te)]
    m_a = conformal_efficiency_metrics(y_tr, y_te, lo_a, hi_a, alpha=0.10)
    assert abs(m_a["coverage"] - 0.90) < 1e-12
    assert abs(m_a["flat_band_train"] - (_linear_quantile(y_tr, 0.99) - _linear_quantile(y_tr, 0.01))) < 1e-12
    assert not m_a["under_covers"]
    assert not m_a["over_covers_gt_004"]
    assert not m_a["near_marginal_uninformative"]

    lo_b = [y - 1.0 if i < 17 else y + 1.0 for i, y in enumerate(y_te)]
    hi_b = [y + 1.0 if i < 17 else y + 3.0 for i, y in enumerate(y_te)]
    m_b = conformal_efficiency_metrics(y_tr, y_te, lo_b, hi_b, alpha=0.10)
    assert m_b["under_covers"] and not m_b["over_covers_gt_004"]

    lo_c = [y - 50.0 for y in y_te]
    hi_c = [y + 50.0 for y in y_te]
    m_c = conformal_efficiency_metrics(y_tr, y_te, lo_c, hi_c, alpha=0.10)
    assert m_c["over_covers_gt_004"] and m_c["near_marginal_uninformative"]
    assert m_c["winkler_score"] == 100.0

    # 3. exact_cohort_permutation: C = 3 skewed, C = 4 skewed, C = 5 — p_two_sided >= floor ALWAYS
    perm3 = exact_cohort_permutation([1900.0, 110.0, 140.0], [0.25, -0.10, -0.05])
    assert perm3["n_permutations"] == 6
    assert abs(perm3["attainable_floor_two_sided"] - (2.0 / 6.0)) < 1e-12
    assert perm3["p_two_sided"] >= perm3["attainable_floor_two_sided"] - 1e-12
    assert perm3["alpha_005_unreachable"] is True

    perm4 = exact_cohort_permutation([1000.0, 1.0, 2.0, 3.0], [10.0, 0.0, 0.1, 0.2])
    assert perm4["n_permutations"] == 24
    assert abs(perm4["attainable_floor_two_sided"] - (2.0 / 24.0)) < 1e-12
    assert perm4["p_two_sided"] >= perm4["attainable_floor_two_sided"] - 1e-12
    assert perm4["alpha_005_unreachable"] is True

    perm5 = exact_cohort_permutation([10, 20, 30, 40, 50], [1.0, 2.0, 3.0, 4.0, 5.0])
    assert perm5["n_permutations"] == 120
    assert perm5["p_two_sided"] >= perm5["attainable_floor_two_sided"] - 1e-12
    assert perm5["alpha_005_unreachable"] is False
    assert abs(perm5["p_one_sided"] - (1.0 / 120.0)) < 1e-12

    # 4. kish_ess_and_floor_saturation: matches Module #43 ESS sandwich
    w_cal = [0.2, 0.2, 0.2, 1.0, 2.0]
    ess_res = kish_ess_and_floor_saturation(w_cal, lo_clip=0.2)
    assert abs(ess_res["cal_floor_saturated_frac"] - 0.6) < 1e-12
    assert ess_res["theoretical_ess_floor"] <= ess_res["kish_ess"] <= len(w_cal) + 1e-12

    # 5. context_baseline_contrast: wins > complement yet mean_delta < 0 triggers Rule 19-3
    contrast = context_baseline_contrast(
        r2_full=[0.20, 0.22, 0.19, -0.80],
        r2_context=[0.18, 0.20, 0.17, 0.10],
        labels=["cell_A", "cell_B", "cell_C", "cell_D_worst"],
    )
    assert contrast["wins"] == 3 and contrast["complement"] == 1
    assert contrast["mean_delta"] < 0.0
    assert contrast["win_mean_disagree"] is True
    assert contrast["worst_cell"]["label"] == "cell_D_worst"
    assert abs(contrast["worst_cell"]["delta"] - (-0.90)) < 1e-12

    # 6. Deterministic tie-breaking on identical worst deltas
    tie = context_baseline_contrast(
        r2_full=[0.0, 0.0],
        r2_context=[0.5, 0.5],
        labels=["z_cell", "a_cell"],
    )
    assert tie["worst_cell"]["label"] == "a_cell"

    # 7. Finite-value & degenerate-target guards reject NaN / inf / constant y_train
    _expect_value_error(conformal_efficiency_metrics, y_tr, [float("nan")], [0.0], [1.0])
    _expect_value_error(conformal_efficiency_metrics, y_tr, [1.0], [float("inf")], [float("inf")])
    _expect_value_error(conformal_efficiency_metrics, [5.0, 5.0, 5.0], [5.0], [4.0], [6.0])
    _expect_value_error(kish_ess_and_floor_saturation, [1.0, float("nan")], 0.2)
    _expect_value_error(features_only_within_sample_z, [[1.0, float("nan")]])

    # 8. Exact cohort permutation with ties preserves p_two_sided >= attainable_floor_two_sided
    perm_ties = exact_cohort_permutation([10.0, 10.0, 20.0, 30.0], [1.0, 2.0, 2.0, 5.0])
    assert perm_ties["p_two_sided"] >= perm_ties["attainable_floor_two_sided"] - 1e-12

    print("ORGABENCH_INVARIANTS_SELFTEST: PASS (8/8 checks verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OrgaBench v2.2 reference invariants.")
    ap.add_argument("--selftest", action="store_true", help="Run deterministic zero-network unit tests.")
    args = ap.parse_args()
    if args.selftest:
        return run_selftest()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
