#!/usr/bin/env python3
"""OrgaCell — Zero-Network Spatial Graph, Restriction Energy, FGW Guard & LODO Reference.

Pure Python 3.11+ standard-library reference harness implementing the core
deterministic primitives of the OrgaCell spatial transcriptomics stack:
  1. build_spatial_knn_graph: deterministic symmetric Gaussian kNN spatial graph
  2. normalized_laplacian_smoothing: symmetric normalized graph Laplacian L_sym
  3. edge_restriction_dirichlet_energy: finite-sum edge restriction-map energy
     (exact algebraic counterpart to Lean 4 Module #44 OrganonBio.FiniteEdgeRestrictionEnergy)
  4. verify_fgw_warmstart_envelope: POT FGW warm-start (G0 = pi_ref) upper-envelope guard
  5. assert_lodo_lopo_disjoint: strict Leave-One-Donor/Patient-Out leakage guard

Usage:
  python3 -B -P orgacell/spatial_pipeline_spec.py --selftest
"""

from __future__ import annotations

import argparse
import math
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

_MIN_GAUSSIAN_WEIGHT = 1e-300


def _euclid_sq(p: Sequence[float], q: Sequence[float]) -> float:
    dx = float(p[0]) - float(q[0])
    dy = float(p[1]) - float(q[1])
    return dx * dx + dy * dy


def build_spatial_knn_graph(
    coords: Sequence[Sequence[float]],
    k: int = 6,
    sigma: Optional[float] = None,
) -> Tuple[List[List[float]], List[Tuple[int, int, float]]]:
    """Construct a deterministic symmetric Gaussian-weighted kNN spatial graph.

    Ties in Euclidean distance are broken strictly by neighbor index `(dist_sq, j)`.
    Gaussian weights are floored at `1e-300` so selected kNN edges never silently
    vanish by floating-point underflow.
    Returns:
      - adj: N x N symmetric adjacency matrix with zero diagonal
      - edges: sorted list of undirected edges `(u, v, weight)` with `u < v`
    """
    n = len(coords)
    if n < 2:
        raise ValueError("coords must contain at least 2 spatial spots")
    if k < 1 or k >= n:
        raise ValueError(f"k must satisfy 1 <= k < n (n={n}), got k={k}")

    clean_coords: List[Tuple[float, float]] = []
    for idx, pt in enumerate(coords):
        if len(pt) != 2:
            raise ValueError(f"coords[{idx}] must have length 2, got {len(pt)}")
        x, y = float(pt[0]), float(pt[1])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError(f"coords[{idx}] must contain finite numbers, got {pt!r}")
        clean_coords.append((x, y))

    # Deterministic kNN search with explicit tie-breaking by node index
    directed_pairs: List[Tuple[int, int, float]] = []
    knn_dists: List[float] = []
    for i in range(n):
        dists = [(_euclid_sq(clean_coords[i], clean_coords[j]), j) for j in range(n) if j != i]
        dists.sort(key=lambda item: (item[0], item[1]))
        for d_sq, j in dists[:k]:
            directed_pairs.append((i, j, d_sq))
            knn_dists.append(math.sqrt(d_sq))

    if sigma is None:
        knn_dists_sorted = sorted(knn_dists)
        mid = len(knn_dists_sorted) // 2
        med = (
            knn_dists_sorted[mid]
            if len(knn_dists_sorted) % 2 == 1
            else 0.5 * (knn_dists_sorted[mid - 1] + knn_dists_sorted[mid])
        )
        sigma_val = med if med > 1e-12 else 1.0
    else:
        sigma_val = float(sigma)
        if not (math.isfinite(sigma_val) and sigma_val > 0.0):
            raise ValueError(f"sigma must be finite and strictly positive, got {sigma_val}")

    two_sigma_sq = 2.0 * sigma_val * sigma_val
    adj = [[0.0 for _ in range(n)] for _ in range(n)]
    for i, j, d_sq in directed_pairs:
        w = max(_MIN_GAUSSIAN_WEIGHT, math.exp(-d_sq / two_sigma_sq))
        # Symmetrize deterministically by max weight (union kNN)
        if w > adj[i][j]:
            adj[i][j] = w
            adj[j][i] = w

    edges: List[Tuple[int, int, float]] = []
    for u in range(n):
        for v in range(u + 1, n):
            if adj[u][v] > 0.0:
                edges.append((u, v, adj[u][v]))
    return adj, edges


def normalized_laplacian_smoothing(
    adj: Sequence[Sequence[float]],
    signal: Sequence[float],
    step: float = 0.5,
) -> Dict[str, List[float]]:
    """Apply symmetric normalized graph Laplacian `L_sym = I - D^{-1/2} A D^{-1/2}`.

    Returns both `laplacian_action` (`L_sym @ x`) and smoothed signal `x - step * (L_sym @ x)`.
    Isolated vertices (degree == 0) have `L_sym @ x = 0` so signal is preserved cleanly.
    """
    n = len(adj)
    if n == 0 or len(signal) != n:
        raise ValueError("adj must be non-empty square matrix matching signal length")
    if not (math.isfinite(step) and 0.0 <= step <= 1.0):
        raise ValueError(f"smoothing step must be finite and lie in [0, 1], got {step}")

    clean_adj: List[List[float]] = []
    for i, row in enumerate(adj):
        if len(row) != n:
            raise ValueError(f"adj row {i} has length {len(row)}, expected square {n}x{n}")
        clean_row: List[float] = []
        for j, w in enumerate(row):
            wf = float(w)
            if not (math.isfinite(wf) and wf >= 0.0):
                raise ValueError(f"adj[{i}][{j}] must be finite and non-negative, got {w!r}")
            clean_row.append(wf)
        clean_adj.append(clean_row)

    x: List[float] = []
    for idx, v in enumerate(signal):
        vf = float(v)
        if not math.isfinite(vf):
            raise ValueError(f"signal[{idx}] must be finite, got {v!r}")
        x.append(vf)

    deg = [sum(row) for row in clean_adj]
    inv_sqrt_deg = [1.0 / math.sqrt(d) if d > 1e-15 else 0.0 for d in deg]

    lap_x: List[float] = []
    for i in range(n):
        if deg[i] <= 1e-15:
            lap_x.append(0.0)
            continue
        acc = 0.0
        for j in range(n):
            w_ij = clean_adj[i][j]
            if w_ij != 0.0:
                acc += w_ij * inv_sqrt_deg[j] * x[j]
        lap_x.append(x[i] - inv_sqrt_deg[i] * acc)

    smoothed = [x[i] - step * lap_x[i] for i in range(n)]
    return {"laplacian_action": lap_x, "smoothed": smoothed}


def edge_restriction_dirichlet_energy(
    edges: Sequence[Tuple[int, int, float]],
    r_u: Sequence[float],
    r_v: Sequence[float],
    signal: Sequence[float],
) -> float:
    """Compute finite-sum edge-weighted restriction-map discrepancy energy.

    E = sum_{idx, (u, v, w) in enumerate(edges)} w * (r_u[idx] * signal[u] - r_v[idx] * signal[v])^2

    Exact algebraic counterpart to `OrganonBio.FiniteEdgeRestrictionEnergy.edgeRestrEnergy`
    (Lean 4 Module #44, D133).
    """
    m = len(edges)
    if len(r_u) != m or len(r_v) != m:
        raise ValueError("r_u and r_v must match the number of edges")
    n_nodes = len(signal)
    if n_nodes == 0 and m > 0:
        raise ValueError("signal must be non-empty when edges are present")

    sig: List[float] = []
    for idx, s in enumerate(signal):
        sf = float(s)
        if not math.isfinite(sf):
            raise ValueError(f"signal[{idx}] must be finite, got {s!r}")
        sig.append(sf)

    total = 0.0
    for idx, (u, v, w) in enumerate(edges):
        if not (isinstance(u, int) and isinstance(v, int)):
            raise ValueError(f"Edge {idx} endpoints must be integer node indices")
        if not (0 <= u < n_nodes and 0 <= v < n_nodes):
            raise ValueError(f"Edge {idx} endpoint out of range [0, {n_nodes}): ({u}, {v})")
        wf = float(w)
        ruf = float(r_u[idx])
        rvf = float(r_v[idx])
        if not (math.isfinite(wf) and wf >= 0.0):
            raise ValueError(f"Edge weight must be finite and non-negative, got {w!r} at edge {idx}")
        if not (math.isfinite(ruf) and math.isfinite(rvf)):
            raise ValueError(f"Restriction maps must be finite at edge {idx}")
        diff = ruf * sig[u] - rvf * sig[v]
        total += wf * (diff * diff)
    return total


def verify_fgw_warmstart_envelope(
    fgw_cost_warm: float,
    fgw_cost_ref: float,
    tol: float = 1e-9,
) -> Dict[str, object]:
    """Verify the POT FGW warm-start (G0 = pi_ref) upper-envelope invariant.

    Starting FGW from `G0 = pi_ref` must never produce a final objective worse
    than the reference transport coupling `pi_ref` beyond numerical tolerance `tol`.
    """
    warm = float(fgw_cost_warm)
    ref = float(fgw_cost_ref)
    t = float(tol)
    if not (math.isfinite(warm) and math.isfinite(ref) and math.isfinite(t) and t >= 0.0):
        raise ValueError("FGW costs and non-negative tol must be finite real numbers")
    delta = warm - ref
    passed = delta <= t
    return {
        "fgw_cost_warm": warm,
        "fgw_cost_ref": ref,
        "delta": delta,
        "tol": t,
        "envelope_ok": passed,
    }


def assert_lodo_lopo_disjoint(
    train_donors: Iterable[str],
    test_donors: Iterable[str],
) -> Dict[str, object]:
    """Assert zero donor/patient overlap between train and test splits (LODO/LOPO)."""
    tr = {str(d) for d in train_donors}
    te = {str(d) for d in test_donors}
    if not tr or not te:
        raise ValueError("Both train_donors and test_donors must be non-empty")
    overlap = sorted(tr.intersection(te))
    if overlap:
        raise AssertionError(f"LODO/LOPO leakage detected: overlapping donors {overlap}")
    return {
        "n_train_donors": len(tr),
        "n_test_donors": len(te),
        "outer_group_overlap": 0,
        "disjoint_verified": True,
    }


def _expect_value_error(fn: Any, *args: Any, **kwargs: Any) -> None:
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError from {fn.__name__}")


def run_selftest() -> int:
    # 1. Deterministic spatial kNN graph on a 2x2 unit square
    coords = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    adj, edges = build_spatial_knn_graph(coords, k=2)
    assert len(edges) == 4, f"Expected 4 perimeter edges on unit square, got {len(edges)}"
    for i in range(4):
        assert adj[i][i] == 0.0
        for j in range(4):
            assert abs(adj[i][j] - adj[j][i]) < 1e-15

    # 2. Normalized Laplacian annihilates sqrt(deg) constant mode
    const_res = normalized_laplacian_smoothing(adj, [5.0, 5.0, 5.0, 5.0], step=0.5)
    assert all(abs(v) < 1e-12 for v in const_res["laplacian_action"])
    assert all(abs(v - 5.0) < 1e-12 for v in const_res["smoothed"])

    # 3. Smoothing reduces total variation on alternating signal
    alt_sig = [1.0, -1.0, -1.0, 1.0]
    alt_res = normalized_laplacian_smoothing(adj, alt_sig, step=0.25)
    assert max(abs(v) for v in alt_res["smoothed"]) < max(abs(v) for v in alt_sig)

    # 4. Edge restriction-map Dirichlet energy: zero iff consistent + edgewise rescaling invariance
    r_u = [1.0] * len(edges)
    r_v = [1.0] * len(edges)
    e_zero = edge_restriction_dirichlet_energy(edges, r_u, r_v, [3.0, 3.0, 3.0, 3.0])
    assert abs(e_zero) < 1e-15
    e_pos = edge_restriction_dirichlet_energy(edges, r_u, r_v, alt_sig)
    assert e_pos > 0.0
    scale = 2.5
    edges_scaled = [(u, v, w / (scale * scale)) for (u, v, w) in edges]
    e_scaled = edge_restriction_dirichlet_energy(
        edges_scaled,
        [scale * r for r in r_u],
        [scale * r for r in r_v],
        alt_sig,
    )
    assert abs(e_scaled - e_pos) < 1e-12

    # 5. Warm-start POT FGW upper-envelope guard
    ok_env = verify_fgw_warmstart_envelope(fgw_cost_warm=0.412, fgw_cost_ref=0.450)
    bad_env = verify_fgw_warmstart_envelope(fgw_cost_warm=0.490, fgw_cost_ref=0.450)
    assert ok_env["envelope_ok"] is True
    assert bad_env["envelope_ok"] is False

    # 6. Strict LODO/LOPO leakage guard
    lodo_ok = assert_lodo_lopo_disjoint(["Donor_A", "Donor_B", "Donor_C"], ["Donor_D"])
    assert lodo_ok["outer_group_overlap"] == 0 and lodo_ok["disjoint_verified"] is True
    try:
        assert_lodo_lopo_disjoint(["Donor_A", "Donor_B"], ["Donor_B", "Donor_C"])
        raise AssertionError("Should have raised AssertionError on overlapping donor")
    except AssertionError as exc:
        assert "leakage detected" in str(exc)

    # 7. Strict input-validation guards (non-square adj, negative index, NaN weight, bad coords)
    _expect_value_error(normalized_laplacian_smoothing, [[0.0, 1.0, 5.0], [1.0, 0.0, 5.0]], [1.0, 2.0])
    _expect_value_error(edge_restriction_dirichlet_energy, [(0, -1, 1.0)], [1.0], [1.0], [1.0, 2.0])
    _expect_value_error(edge_restriction_dirichlet_energy, [(0, 1, float("nan"))], [1.0], [1.0], [1.0, 2.0])
    _expect_value_error(build_spatial_knn_graph, [(0.0, 0.0, 0.0), (1.0, 0.0)], k=1)

    # 8. Far-apart kNN underflow guard retains selected kNN edge with positive weight
    far_adj, far_edges = build_spatial_knn_graph([(0.0, 0.0), (1e6, 0.0)], k=1, sigma=1.0)
    assert len(far_edges) == 1 and far_adj[0][1] >= _MIN_GAUSSIAN_WEIGHT

    print("ORGACELL_SPATIAL_SELFTEST: PASS (8/8 checks verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OrgaCell spatial pipeline reference primitives.")
    ap.add_argument("--selftest", action="store_true", help="Run deterministic zero-network unit tests.")
    args = ap.parse_args()
    if args.selftest:
        return run_selftest()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
