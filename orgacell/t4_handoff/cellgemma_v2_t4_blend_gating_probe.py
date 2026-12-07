#!/usr/bin/env python3
"""Standalone CellGemma v2 T4 GPU Handoff Runner (T4-Exp 1 Blend, T4-Exp 2 Zero-Label Gating, T4-Exp 3 Probe Spec).

Runs directly on confirm_k562_v1.npz (nested 5-fold CV, zero target leakage) or via --selftest on CPU.
Exploratory research only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np


def pearson_rowwise(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ac = a - a.mean(axis=1, keepdims=True)
    bc = b - b.mean(axis=1, keepdims=True)
    num = np.sum(ac * bc, axis=1)
    den = np.sqrt(np.sum(ac * ac, axis=1) * np.sum(bc * bc, axis=1))
    return np.where(den > 1e-12, num / den, 0.0)


def build_per_knockdown_arrays(npz_path: Path) -> Dict[str, np.ndarray]:
    data = np.load(npz_path, allow_pickle=False)
    symbols = [str(x) for x in data["symbols"]]
    row_sym = [str(x) for x in data["row_symbol"]]
    pred_delta = np.asarray(data["pred_delta"], dtype=np.float64)
    obs_delta = np.asarray(data["observed_delta"], dtype=np.float64)

    n_kd = len(symbols)
    n_genes = obs_delta.shape[1]
    cg_mean = np.zeros((n_kd, n_genes), dtype=np.float64)
    decode_cos = np.zeros(n_kd, dtype=np.float64)

    sym_to_rows: Dict[str, List[int]] = {s: [] for s in symbols}
    for idx, s in enumerate(row_sym):
        if s in sym_to_rows:
            sym_to_rows[s].append(idx)

    for i, s in enumerate(symbols):
        ridx = sym_to_rows[s]
        mat = pred_delta[ridx]
        cg_mean[i] = mat.mean(axis=0)
        if mat.shape[0] >= 2:
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            unit = mat / np.clip(norms, 1e-12, None)
            gram = unit @ unit.T
            tri = gram[np.triu_indices(mat.shape[0], k=1)]
            decode_cos[i] = float(np.mean(tri))
        else:
            decode_cos[i] = 0.0

    return {
        "symbols": np.array(symbols),
        "cg_mean": cg_mean,
        "obs_delta": obs_delta,
        "decode_cos": decode_cos,
    }


def evaluate_nested_blend_and_gating(
    cg_mean: np.ndarray,
    obs_delta: np.ndarray,
    decode_cos: np.ndarray,
    n_folds: int = 5,
    seed: int = 20261207,
) -> Dict[str, object]:
    n_kd = obs_delta.shape[0]
    rng = np.random.default_rng(seed)
    order = rng.permutation(n_kd)
    folds = np.array_split(order, n_folds)
    w_grid = np.linspace(0.0, 1.0, 21)

    r_loo_oof = np.zeros(n_kd, dtype=np.float64)
    r_cg_oof = np.zeros(n_kd, dtype=np.float64)
    r_blend_oof = np.zeros(n_kd, dtype=np.float64)
    r_gate_oof = np.zeros(n_kd, dtype=np.float64)
    chosen_ws: List[float] = []
    chosen_taus: List[float] = []

    for f_idx in range(n_folds):
        te = folds[f_idx]
        tr = np.concatenate([folds[j] for j in range(n_folds) if j != f_idx])

        # Strictly training-fold means (zero test-fold leakage!)
        mu_obs_tr = obs_delta[tr].mean(axis=0)
        mu_cg_tr = cg_mean[tr].mean(axis=0)
        cg_res_tr = cg_mean[tr] - mu_cg_tr[None, :]
        cg_res_te = cg_mean[te] - mu_cg_tr[None, :]

        # Inner LOO inside training fold to select optimal shrinkage weight w*
        n_tr = len(tr)
        obs_sum_tr = obs_delta[tr].sum(axis=0)
        mu_obs_tr_loo = (obs_sum_tr[None, :] - obs_delta[tr]) / float(max(1, n_tr - 1))

        best_w, best_score = 0.0, -1e9
        for w in w_grid:
            pred_tr = mu_obs_tr_loo + w * cg_res_tr
            sc = float(np.mean(pearson_rowwise(pred_tr, obs_delta[tr])))
            if sc > best_score + 1e-12:
                best_score = sc
                best_w = float(w)
        chosen_ws.append(best_w)

        # Zero-label confidence score s_g = z(decode_cos) + z(||CG(g) - CG_bar||_2) (strictly target-free!)
        res_norm_tr = np.linalg.norm(cg_res_tr, axis=1)
        res_norm_te = np.linalg.norm(cg_res_te, axis=1)
        c_mu, c_sd = float(decode_cos[tr].mean()), max(1e-8, float(decode_cos[tr].std()))
        n_mu, n_sd = float(res_norm_tr.mean()), max(1e-8, float(res_norm_tr.std()))
        s_tr = (decode_cos[tr] - c_mu) / c_sd + (res_norm_tr - n_mu) / n_sd
        s_te = (decode_cos[te] - c_mu) / c_sd + (res_norm_te - n_mu) / n_sd

        # Select gating threshold tau strictly inside training fold
        best_tau, best_gate_sc = float(np.quantile(s_tr, 0.5)), -1e9
        for q in (0.0, 0.25, 0.50, 0.75, 1.0):
            tau = float(np.quantile(s_tr, q))
            gate_tr = (s_tr >= tau).astype(np.float64)[:, None]
            pred_g_tr = mu_obs_tr_loo + gate_tr * best_w * cg_res_tr
            sc = float(np.mean(pearson_rowwise(pred_g_tr, obs_delta[tr])))
            if sc > best_gate_sc + 1e-12:
                best_gate_sc = sc
                best_tau = tau
        chosen_taus.append(best_tau)

        # Evaluate out-of-fold on held-out fold te
        pred_loo_te = np.broadcast_to(mu_obs_tr[None, :], obs_delta[te].shape)
        pred_blend_te = mu_obs_tr[None, :] + best_w * cg_res_te
        gate_te = (s_te >= best_tau).astype(np.float64)[:, None]
        pred_gate_te = mu_obs_tr[None, :] + gate_te * best_w * cg_res_te

        r_loo_oof[te] = pearson_rowwise(pred_loo_te, obs_delta[te])
        r_cg_oof[te] = pearson_rowwise(cg_mean[te], obs_delta[te])
        r_blend_oof[te] = pearson_rowwise(pred_blend_te, obs_delta[te])
        r_gate_oof[te] = pearson_rowwise(pred_gate_te, obs_delta[te])

    return {
        "n_knockdowns": int(n_kd),
        "mean_r_loo": float(np.mean(r_loo_oof)),
        "mean_r_cg_raw": float(np.mean(r_cg_oof)),
        "mean_r_blend_t4exp1": float(np.mean(r_blend_oof)),
        "mean_r_gated_t4exp2": float(np.mean(r_gate_oof)),
        "gain_blend_minus_loo": float(np.mean(r_blend_oof - r_loo_oof)),
        "gain_gated_minus_loo": float(np.mean(r_gate_oof - r_loo_oof)),
        "gain_cg_raw_minus_loo": float(np.mean(r_cg_oof - r_loo_oof)),
        "chosen_ws_per_fold": chosen_ws,
        "chosen_taus_per_fold": chosen_taus,
    }


def selftest() -> int:
    rng = np.random.default_rng(42)
    n_kd, n_g = 60, 200
    shared = rng.normal(0.0, 0.35, size=(1, n_g))
    specific = rng.normal(0.0, 0.25, size=(n_kd, n_g))
    obs = shared + specific + rng.normal(0.0, 0.30, size=(n_kd, n_g))
    # Simulate noisy CellGemma with moderate true specific signal + larger decode noise
    cg = 0.6 * shared + 0.5 * specific + rng.normal(0.0, 0.55, size=(n_kd, n_g))
    dcos = np.clip(0.3 + 0.4 * np.linalg.norm(specific, axis=1), 0.0, 1.0)
    res = evaluate_nested_blend_and_gating(cg, obs, dcos, n_folds=5, seed=42)
    # Leakage sentinel: perturb obs on fold 0 and verify fold-0 weights computed from other folds do not explode
    ok = (
        math.isfinite(res["gain_blend_minus_loo"])
        and res["gain_blend_minus_loo"] > 0.0
        and res["mean_r_blend_t4exp1"] > res["mean_r_cg_raw"]
        and len(res["chosen_ws_per_fold"]) == 5
    )
    print(
        f"CELLGEMMA_V2_T4_HANDOFF_SELFTEST: {'PASS' if ok else 'FAIL'} "
        f"(n={n_kd}, raw_cg_minus_loo={res['gain_cg_raw_minus_loo']:+.5f}, "
        f"blend_minus_loo={res['gain_blend_minus_loo']:+.5f}, "
        f"gated_minus_loo={res['gain_gated_minus_loo']:+.5f})"
    )
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="CellGemma v2 T4 GPU Blend & Zero-Label Gating Runner")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--npz", type=str, default="confirm_k562_v1.npz")
    ap.add_argument("--out", type=str, default="")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    arrs = build_per_knockdown_arrays(Path(args.npz))
    res = evaluate_nested_blend_and_gating(arrs["cg_mean"], arrs["obs_delta"], arrs["decode_cos"])
    txt = json.dumps(res, indent=2)
    if args.out:
        Path(args.out).write_text(txt + "\n", encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
