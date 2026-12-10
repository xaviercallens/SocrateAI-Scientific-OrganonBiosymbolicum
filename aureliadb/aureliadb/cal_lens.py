"""cal_lens — Calibration Lens statistical & meta-analysis engine for AureliaDB.

A discreet tribute to Aurelia Callens (cal_lens = Calibration Lens).
Provides reproducible statistical analyses directly over stored DuckDB tables:
  - Benjamini-Hochberg step-up FDR (bh_fdr)
  - 10,000-draw paired/study-level bootstrap meta-analysis
  - DerSimonian-Laird random-effects meta-analysis with I^2 heterogeneity
  - Plain-baseline illusion audit across all stored contrasts
  - #335 matched random-panel share distribution audit
  - Inductive vs transductive transfer shift audit (03-1 / LL-39)
  - Exact cov=0.900 conformal width-ratio calibration audit (24-4)
"""
from __future__ import annotations

import math
from typing import Any

import duckdb
import numpy as np
from scipy import stats

DEFAULT_SEED = 20261210


def bh_fdr(p_values: list[float]) -> list[float]:
    """Exact Benjamini-Hochberg step-up adjusted q-values."""
    m = len(p_values)
    if m == 0:
        return []
    arr = np.asarray(p_values, dtype=np.float64)
    order = np.argsort(arr)
    q = np.empty(m, dtype=np.float64)
    prev = 1.0
    for rank_idx in range(m - 1, -1, -1):
        i = order[rank_idx]
        val = min(prev, float(arr[i]) * m / (rank_idx + 1))
        prev = val
        q[i] = min(1.0, max(0.0, val))
    return [float(x) for x in q]


def paired_bootstrap_summary(
    deltas: list[float] | np.ndarray,
    *,
    n_boot: int = 10000,
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    """Non-parametric 10,000-draw bootstrap CI and two-sided p-value around 0."""
    x = np.asarray([float(v) for v in deltas if v is not None and math.isfinite(float(v))], dtype=np.float64)
    n = len(x)
    if n == 0:
        return {"n": 0, "mean": None, "median": None, "ci95": [None, None], "p_boot_two_sided": None}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = x[idx].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    p_le = float(np.mean(means <= 0.0))
    p_ge = float(np.mean(means >= 0.0))
    p_two = min(1.0, 2.0 * min(p_le, p_ge))
    return {
        "n": int(n),
        "mean": round(float(np.mean(x)), 6),
        "median": round(float(np.median(x)), 6),
        "sd": round(float(np.std(x, ddof=1)) if n > 1 else 0.0, 6),
        "ci95": [round(float(lo), 6), round(float(hi), 6)],
        "p_boot_two_sided": round(max(p_two, 1.0 / (n_boot + 1)), 6),
        "n_positive": int(np.sum(x > 0.0)),
        "n_negative": int(np.sum(x < 0.0)),
        "n_zero": int(np.sum(x == 0.0)),
        "n_boot": int(n_boot),
    }


def random_effects_meta(effects: list[float], ses: list[float]) -> dict[str, Any]:
    """DerSimonian-Laird random-effects meta-analysis with Cochran Q and I^2."""
    pairs = [
        (float(e), float(s))
        for e, s in zip(effects, ses)
        if e is not None and s is not None and math.isfinite(float(e)) and math.isfinite(float(s)) and float(s) > 0
    ]
    k = len(pairs)
    if k == 0:
        return {"k": 0, "pooled": None, "se": None, "ci95": [None, None], "p_two_sided": None, "i2_pct": None}
    y = np.array([p[0] for p in pairs], dtype=np.float64)
    v = np.array([p[1] ** 2 for p in pairs], dtype=np.float64)
    w_fe = 1.0 / v
    mu_fe = float(np.sum(w_fe * y) / np.sum(w_fe))
    q_stat = float(np.sum(w_fe * (y - mu_fe) ** 2))
    df = max(k - 1, 1)
    c_denom = float(np.sum(w_fe) - np.sum(w_fe ** 2) / np.sum(w_fe))
    tau2 = max(0.0, (q_stat - (k - 1)) / c_denom) if k > 1 and c_denom > 0 else 0.0
    w_re = 1.0 / (v + tau2)
    mu_re = float(np.sum(w_re * y) / np.sum(w_re))
    se_re = math.sqrt(1.0 / float(np.sum(w_re)))
    z = mu_re / se_re if se_re > 0 else 0.0
    p_val = float(2.0 * stats.norm.sf(abs(z)))
    i2 = max(0.0, 100.0 * (q_stat - (k - 1)) / q_stat) if k > 1 and q_stat > 0 else 0.0
    return {
        "k": k,
        "pooled": round(mu_re, 6),
        "se": round(se_re, 6),
        "ci95": [round(mu_re - 1.959964 * se_re, 6), round(mu_re + 1.959964 * se_re, 6)],
        "z": round(z, 4),
        "p_two_sided": round(p_val, 6),
        "cochran_q": round(q_stat, 4),
        "tau2": round(tau2, 6),
        "i2_pct": round(i2, 2),
    }


def baseline_illusion_audit(con: duckdb.DuckDBPyConnection, *, n_boot: int = 10000) -> dict[str, Any]:
    """Audit all method-vs-plain-baseline contrasts stored in AureliaDB."""
    rows = con.execute(
        """
        SELECT exp_id, cohort_id, endpoint, arm_name, baseline_name, metric_name, delta, ci_low, ci_high, p_boot
        FROM contrasts
        WHERE is_control = FALSE AND is_transductive = FALSE AND delta IS NOT NULL
        ORDER BY exp_id, endpoint
        """
    ).fetchall()
    deltas = [float(r[6]) for r in rows]
    pvals = [float(r[9]) for r in rows if r[9] is not None]
    qvals = bh_fdr(pvals) if pvals else []

    # Approximate SEs from 95% CIs where available for random-effects meta-analysis
    effs, ses = [], []
    for r in rows:
        if r[7] is not None and r[8] is not None and float(r[8]) > float(r[7]):
            effs.append(float(r[6]))
            ses.append((float(r[8]) - float(r[7])) / (2.0 * 1.959964))

    beats = sum(1 for r in rows if float(r[6]) > 0 and r[9] is not None and float(r[9]) < 0.05)
    worse = sum(1 for r in rows if float(r[6]) < 0 and r[9] is not None and float(r[9]) < 0.05)
    ties = len(rows) - beats - worse
    bh_sig = sum(1 for q in qvals if q < 0.05)

    return {
        "audit": "cal_lens.baseline_illusion_audit",
        "n_contrasts": len(rows),
        "beats_baseline_p05": beats,
        "worse_than_baseline_p05": worse,
        "null_or_tie": ties,
        "bh_fdr_q05_count": bh_sig,
        "bootstrap_across_contrasts": paired_bootstrap_summary(deltas, n_boot=n_boot),
        "random_effects_meta": random_effects_meta(effs, ses),
        "worst_contrast": (
            {
                "exp_id": min(rows, key=lambda r: float(r[6]))[0],
                "cohort_id": min(rows, key=lambda r: float(r[6]))[1],
                "endpoint": min(rows, key=lambda r: float(r[6]))[2],
                "arm": min(rows, key=lambda r: float(r[6]))[3],
                "delta": round(float(min(rows, key=lambda r: float(r[6]))[6]), 4),
            }
            if rows
            else None
        ),
        "best_contrast": (
            {
                "exp_id": max(rows, key=lambda r: float(r[6]))[0],
                "cohort_id": max(rows, key=lambda r: float(r[6]))[1],
                "endpoint": max(rows, key=lambda r: float(r[6]))[2],
                "arm": max(rows, key=lambda r: float(r[6]))[3],
                "delta": round(float(max(rows, key=lambda r: float(r[6]))[6]), 4),
            }
            if rows
            else None
        ),
    }


def random_panel_illusion_audit(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Audit #335 matched random-panel share across all stored panel tests."""
    rows = con.execute(
        """
        SELECT exp_id, cohort_id, endpoint, arm_name, random_share_pct, flagged_335, p_boot
        FROM contrasts
        WHERE random_share_pct IS NOT NULL
        ORDER BY random_share_pct DESC
        """
    ).fetchall()
    shares = [float(r[4]) for r in rows]
    flagged = sum(1 for r in rows if float(r[4]) >= 50.0)
    about_half = sum(1 for r in rows if 35.0 <= float(r[4]) < 50.0)
    specific = sum(1 for r in rows if float(r[4]) < 35.0)
    return {
        "audit": "cal_lens.random_panel_illusion_audit",
        "n_panels_audited": len(rows),
        "flagged_ge_50pct": flagged,
        "about_half_35_to_50pct": about_half,
        "specific_lt_35pct": specific,
        "median_random_share_pct": round(float(np.median(shares)), 2) if shares else None,
        "mean_random_share_pct": round(float(np.mean(shares)), 2) if shares else None,
        "top_most_specific": [
            {"exp_id": r[0], "cohort_id": r[1], "endpoint": r[2], "panel": r[3], "random_share_pct": round(float(r[4]), 2)}
            for r in sorted(rows, key=lambda x: float(x[4]))[:5]
        ],
        "top_most_illusory": [
            {"exp_id": r[0], "cohort_id": r[1], "endpoint": r[2], "panel": r[3], "random_share_pct": round(float(r[4]), 2)}
            for r in rows[:5]
        ],
    }


def transductive_vs_inductive_audit(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Audit 03-1 / LL-39 inductive vs transductive cross-domain shifts."""
    rows = con.execute(
        """
        SELECT exp_id, cohort_id, endpoint, arm_name, arm_value, baseline_value, delta, p_boot, note
        FROM contrasts
        WHERE is_transductive = TRUE AND delta IS NOT NULL
        ORDER BY ABS(delta) DESC
        """
    ).fetchall()
    deltas = [float(r[6]) for r in rows]
    return {
        "audit": "cal_lens.transductive_vs_inductive_audit",
        "n_shifts": len(rows),
        "lifts_transfer_p05": sum(1 for r in rows if float(r[6]) > 0 and r[7] is not None and float(r[7]) < 0.05),
        "hurts_transfer_p05": sum(1 for r in rows if float(r[6]) < 0 and r[7] is not None and float(r[7]) < 0.05),
        "ties_transfer": sum(1 for r in rows if r[7] is None or float(r[7]) >= 0.05),
        "bootstrap_shift": paired_bootstrap_summary(deltas, n_boot=5000),
        "shifts": [
            {
                "exp_id": r[0],
                "cohort_id": r[1],
                "endpoint": r[2],
                "arm": r[3],
                "transductive": round(float(r[4]), 4) if r[4] is not None else None,
                "inductive": round(float(r[5]), 4) if r[5] is not None else None,
                "delta": round(float(r[6]), 4),
                "p_boot": round(float(r[7]), 4) if r[7] is not None else None,
                "note": r[8],
            }
            for r in rows[:15]
        ],
    }


def conformal_calibration_audit(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Summarize exact cov=0.900 matched-coverage conformal ratios across experiments."""
    rows = con.execute(
        """
        SELECT exp_id, scope, arm, value_num
        FROM metrics_psv
        WHERE is_control = FALSE
          AND LOWER(metric) IN ('matched_w_over_marg', 'matched_w_over_c0', 'matched_set_size_ratio')
          AND value_num IS NOT NULL
          AND value_num > 0
          AND LOWER(arm) NOT LIKE 'c0%'
        ORDER BY value_num ASC
        """
    ).fetchall()
    vals = [float(r[3]) for r in rows]
    return {
        "audit": "cal_lens.conformal_calibration_audit",
        "n_conformal_arms": len(rows),
        "n_improves_over_c0": sum(1 for v in vals if v < 1.0),
        "n_worsens_vs_c0": sum(1 for v in vals if v > 1.0),
        "median_w_over_c0": round(float(np.median(vals)), 4) if vals else None,
        "min_w_over_c0": round(float(min(vals)), 4) if vals else None,
        "max_w_over_c0": round(float(max(vals)), 4) if vals else None,
        "best_arms": [{"exp_id": r[0], "scope": r[1], "arm": r[2], "ratio": round(float(r[3]), 4)} for r in rows[:5]],
        "worst_arms": [{"exp_id": r[0], "scope": r[1], "arm": r[2], "ratio": round(float(r[3]), 4)} for r in rows[-5:]],
    }


def full_cal_lens_report(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Run all 4 Calibration Lens statistical audits in one pass."""
    return {
        "baseline_illusion": baseline_illusion_audit(con),
        "random_panel_illusion": random_panel_illusion_audit(con),
        "transductive_vs_inductive": transductive_vs_inductive_audit(con),
        "conformal_calibration": conformal_calibration_audit(con),
    }
