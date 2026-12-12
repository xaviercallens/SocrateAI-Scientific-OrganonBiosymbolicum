#!/usr/bin/env python3
"""Similarity probe: does a representation of items (genes, compounds, cells, sequences) carry knowledge of which items
have similar MEASURED effects, beyond chance and beyond a no-model baseline?

Method artifact of the Organon protocol addendum of December 2026 (protocol/ORGANON_PROTOCOL_ADDENDUM_2026-12.md, rule A2:
three mandatory comparisons). Domain-agnostic: it needs only two matrices with the same row order and one text per row.
Written by a language model; not reviewed by a human. Research infrastructure only.

  statistic   Spearman rho between the pairwise cosine of the representations (centred across items) and the pairwise
              Pearson similarity of the measured effect profiles (mean profile over items removed)
  chance      label-permutation null of the representation rows (one-sided empirical p, +1 correction)
  interval    bootstrap over items (pairs of the same item dropped)
  baselines   hashed character-3-gram vector of the item's text (no model) and random vectors
  verdict     per layer: PASS if p <= alpha, the interval is above 0 and rho > 0; NOT_EVALUABLE under MIN_GENES items

    python3 -I -B scripts/similarity_probe.py --selftest
    python3 -I -B scripts/similarity_probe.py --npz IN.npz --out OUT.json
        IN.npz holds: effects (items x features), sentences (items), and one array per representation named in LAYERS
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

import numpy as np

B_PERM = 1000
B_BOOT = 200
SEED = 20261213
ALPHA = 0.025            # two representations, Bonferroni; change LAYERS and ALPHA together, before looking at any result
MIN_GENES = 100          # minimum number of items
LAYERS = ("middle", "last")


def zrank(x: np.ndarray) -> np.ndarray:
    """Rank (average ties not needed for continuous data) then standardise."""
    r = np.empty(len(x), dtype=np.float64)
    r[np.argsort(x, kind="stable")] = np.arange(len(x))
    r -= r.mean()
    return r / (np.linalg.norm(r) + 1e-30)


def cos_matrix(E: np.ndarray) -> np.ndarray:
    E = E - E.mean(axis=0, keepdims=True)          # centre across genes: the shared offset of a language model is not knowledge
    E = E / (np.linalg.norm(E, axis=1, keepdims=True) + 1e-30)
    return E @ E.T


def sig_similarity(D: np.ndarray) -> np.ndarray:
    """Pearson between knockdown signatures after removing the mean signature over all targets (the generic effect)."""
    X = D - D.mean(axis=0, keepdims=True)
    X = X - X.mean(axis=1, keepdims=True)
    X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-30)
    return X @ X.T


def rho(Ce: np.ndarray, Cs: np.ndarray, idx: np.ndarray | None = None) -> float:
    n = Ce.shape[0]
    iu = np.triu_indices(n, 1)
    a, b = Ce[iu], Cs[iu]
    return float(zrank(a) @ zrank(b))


def perm_null(Ce: np.ndarray, Cs: np.ndarray, b: int, seed: int) -> np.ndarray:
    n = Ce.shape[0]
    iu = np.triu_indices(n, 1)
    zs = zrank(Cs[iu])
    rng = np.random.default_rng(seed)
    out = np.empty(b)
    for k in range(b):
        p = rng.permutation(n)
        out[k] = zrank(Ce[np.ix_(p, p)][iu]) @ zs
    return out


def boot_ci(Ce: np.ndarray, Cs: np.ndarray, b: int, seed: int) -> list[float]:
    """Bootstrap over genes; pairs of the same resampled gene are dropped."""
    n = Ce.shape[0]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(b):
        idx = np.unique(rng.integers(0, n, n))          # unique genes of a resample (about 63 %)
        sub = np.ix_(idx, idx)
        vals.append(rho(Ce[sub], Cs[sub]))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def text_embedding(sentences: list[str], dim: int = 512) -> np.ndarray:
    """Baseline with NO model: hashed character 3-gram counts of the same sentence (tf-idf weighted)."""
    X = np.zeros((len(sentences), dim))
    for i, s in enumerate(sentences):
        s = s.lower()
        for j in range(len(s) - 2):
            X[i, int(hashlib.md5(s[j:j + 3].encode()).hexdigest(), 16) % dim] += 1.0
    df = (X > 0).sum(axis=0)
    X = np.log1p(X) * np.log((1 + len(sentences)) / (1 + df))
    return X


def verdict(rho_obs: float, p: float, ci: list[float], n: int) -> str:
    if n < MIN_GENES:
        return "NOT_EVALUABLE"
    return "PASS" if (p <= ALPHA and ci[0] > 0 and rho_obs > 0) else "FAIL"


def analyse_arrays(emb: dict, sentences: list[str], D: np.ndarray, b_perm: int = B_PERM, b_boot: int = B_BOOT) -> dict:
    Cs = sig_similarity(D)
    n = D.shape[0]
    rng = np.random.default_rng(SEED)
    base = {"text_hashed_3gram": cos_matrix(text_embedding(sentences)),
            "random_vectors": cos_matrix(rng.normal(size=(n, 64)))}
    out = {"n_genes": n, "alpha_per_layer": ALPHA, "layers": {}, "baselines": {}}
    for name, C in base.items():
        out["baselines"][name] = {"rho": rho(C, Cs)}
    for layer in LAYERS:
        C = cos_matrix(emb[layer])
        r = rho(C, Cs)
        null = perm_null(C, Cs, b_perm, SEED + 1)
        p = float((1 + (null >= r).sum()) / (len(null) + 1))
        ci = boot_ci(C, Cs, b_boot, SEED + 2)
        diff = {nm: r - rho(base[nm], Cs) for nm in base}
        out["layers"][layer] = {"rho": r, "perm_p_one_sided": p, "perm_null_mean": float(null.mean()),
                                "perm_null_sd": float(null.std(ddof=1)), "boot_ci95_over_genes": ci,
                                "verdict": verdict(r, p, ci, n), "rho_minus_baseline": {k: float(v) for k, v in diff.items()}}
    out["verdict"] = "PASS" if any(v["verdict"] == "PASS" for v in out["layers"].values()) else (
        "NOT_EVALUABLE" if n < MIN_GENES else "FAIL")
    return out


def selftest() -> int:
    ok = []

    def ck(name, cond, detail=""):
        ok.append(bool(cond))
        print(f"{'PASS' if cond else 'FAIL'}  {name:78s} {detail}")

    rng = np.random.default_rng(0)
    n, m = 150, 40
    latent = rng.normal(size=(n, 6))
    D = latent @ rng.normal(size=(6, m)) + 0.5 * rng.normal(size=(n, m))
    sents = [f"gene {i} is a regulator of process {int(latent[i, 0] > 0)}" for i in range(n)]
    good = latent @ rng.normal(size=(6, 32)) + 0.5 * rng.normal(size=(n, 32))
    emb_good = {"middle": good, "last": rng.normal(size=(n, 32))}
    r = analyse_arrays(emb_good, sents, D, b_perm=200, b_boot=40)
    ck("planted knowledge: the informative layer passes", r["layers"]["middle"]["verdict"] == "PASS", f"rho {r['layers']['middle']['rho']:.3f}")
    ck("random layer in the same run does not pass", r["layers"]["last"]["verdict"] == "FAIL", f"p {r['layers']['last']['perm_p_one_sided']:.3f}")
    ck("overall verdict is PASS when one layer passes", r["verdict"] == "PASS")
    r2 = analyse_arrays({"middle": rng.normal(size=(n, 32)), "last": rng.normal(size=(n, 32))}, sents, D, b_perm=200, b_boot=40)
    ck("pure noise: both layers fail, overall FAIL", r2["verdict"] == "FAIL")
    r3 = analyse_arrays({k: v[:50] for k, v in emb_good.items()}, sents[:50], D[:50], b_perm=20, b_boot=5)
    ck("under 100 genes is NOT_EVALUABLE", r3["verdict"] == "NOT_EVALUABLE")
    ck("the generic mean effect is removed: adding a constant to all signatures changes nothing",
       np.allclose(sig_similarity(D), sig_similarity(D + 5.0)))
    ck("the shared embedding offset is removed: adding a constant vector changes nothing",
       np.allclose(cos_matrix(good), cos_matrix(good + 3.0)))
    ck("deterministic", analyse_arrays(emb_good, sents, D, 50, 10)["layers"]["middle"]["rho"] == analyse_arrays(emb_good, sents, D, 50, 10)["layers"]["middle"]["rho"])
    print(f"\nSIMILARITY PROBE SELF-TEST: {sum(ok)}/{len(ok)} pass\nsha256: {hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()).hexdigest()}")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--npz")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.npz:
        ap.error("--npz is required")
    z = np.load(a.npz, allow_pickle=False)
    res = analyse_arrays({k: z[k] for k in LAYERS}, [str(s) for s in z["sentences"]], z["effects"])
    res["input_sha256"] = hashlib.sha256(open(a.npz, "rb").read()).hexdigest()
    text = json.dumps(res, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
