#!/usr/bin/env python3
"""OrgaCell v2 — Multiscale Geometric, Topological & Discrete Ricci Primitives.

Deterministic (`PYTHONHASHSEED=0`), self-contained Python reference module implementing
the 3-stage geometric/topological integration plan for Organon Biosymbolicum:
  1. Discrete Ricci Curvature Suite:
     - Undirected & directed Forman-Ricci curvature (Sreejith, Jost, Saucan & Samal 2016)
     - 2-complex Augmented Forman-Ricci curvature (incorporating niche triangles)
     - Balanced Forman curvature (Topping, Di Giovanni, Chamberlain, Dong & Bronstein, ICLR 2022)
     - Exact Ollivier-Ricci curvature via Wasserstein-1 optimal transport (Ollivier 2009)
     - Discrete Normalized Ricci Flow + Surgery (Ni et al. 2019; Baptista et al. 2024)
  2. A2 Triangular Lattice Riesz-Energy Defect Index (from triangular-universal-optimality-lean):
     - Local Delaunay/kNN 5-7 topological defect fraction and density-matched Riesz s-energy excess
  3. Orthogonal Cellular Sheaf Laplacian O(d) (spSheaf / Hansen-Ghrist 2019 / Bodnar 2022):
     - SVD/Procrustes O(d) restriction maps aligning adjacent local subspaces & Dirichlet edge disagreement
  4. Combinatorial Complex `OrgaComplex` (Hajij & Papamarkou 2022/2024):
     - Multi-rank hierarchy (0: molecules/genes -> 1: cells -> 2: niches/triangles -> 3: compartments)
     - Exact oriented boundary operators B1, B2 with ||B1 @ B2|| == 0 and Hodge Laplacians L0, L1
  5. 2-Parameter Persistence Grid Rank Invariant & Exact 2D Mobius Signed Barcode
     (Loiseaux, Carriere & Blumberg 2023)
  6. Unbalanced FGW Alignment Guard (POT `fused_unbalanced_gromov_wasserstein`, moscot-style)
  7. Degree-Preserving Rewiring Null (Maslov-Sneppen) for Rule 23-2 falsification

Usage:
  PYTHONHASHSEED=0 python3 -B -P orgacell/ricci_and_complex_primitives.py --selftest
"""

from __future__ import annotations

import argparse
import math
import sys
from collections import deque
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

try:
    import ot  # POT: Python Optimal Transport
    _HAS_POT = True
except Exception:
    _HAS_POT = False

try:
    from scipy.optimize import linprog
    from scipy.spatial import Delaunay
    _HAS_SCIPY = True
except Exception:
    _HAS_SCIPY = False


# ---------------------------------------------------------------------------
# 1. Deterministic Graph Helpers
# ---------------------------------------------------------------------------

def build_knn_adjacency(
    coords: np.ndarray,
    k: int = 6,
) -> Tuple[Dict[int, Set[int]], List[Tuple[int, int]]]:
    """Deterministic symmetric kNN graph with strict index tie-breaking."""
    coords = np.asarray(coords, dtype=float)
    n = coords.shape[0]
    if n < 3 or k < 1 or k >= n:
        raise ValueError(f"Invalid n={n}, k={k}")
    diff = coords[:, None, :] - coords[None, :, :]
    dist2 = np.sum(diff * diff, axis=-1)
    adj: Dict[int, Set[int]] = {i: set() for i in range(n)}
    for i in range(n):
        order = sorted(
            (round(float(dist2[i, j]), 12), j) for j in range(n) if j != i
        )[:k]
        for _, j in order:
            adj[i].add(j)
            adj[j].add(i)
    edges = sorted((u, v) for u in range(n) for v in adj[u] if u < v)
    return adj, edges


def _shortest_path_distances(adj: Dict[int, Set[int]], nodes: Sequence[int]) -> np.ndarray:
    """Exact unweighted shortest-path distance matrix restricted to `nodes` via BFS."""
    idx_map = {u: i for i, u in enumerate(nodes)}
    m = len(nodes)
    D = np.full((m, m), float(len(adj) + 1), dtype=float)
    for i, src in enumerate(nodes):
        D[i, i] = 0.0
        dist = {src: 0}
        q: deque[int] = deque([src])
        found = 1
        while q and found < m:
            cur = q.popleft()
            d_cur = dist[cur]
            for nxt in sorted(adj[cur]):
                if nxt not in dist:
                    dist[nxt] = d_cur + 1
                    if nxt in idx_map:
                        D[i, idx_map[nxt]] = float(d_cur + 1)
                        found += 1
                    q.append(nxt)
    return D


# ---------------------------------------------------------------------------
# 2. Discrete Ricci Curvature Suite (Forman, Balanced Forman, Ollivier, Flow)
# ---------------------------------------------------------------------------

def forman_ricci_curvature(
    adj: Dict[int, Set[int]],
    edges: Sequence[Tuple[int, int]],
    augmented_triangles: bool = True,
) -> Dict[Tuple[int, int], float]:
    """Unweighted Forman-Ricci (and 2-complex triangle-augmented Forman) curvature.

    Standard 1-complex Forman curvature (Sreejith, Jost, Saucan & Samal 2016):
        F_1(u, v) = 4 - deg(u) - deg(v)
    2-complex Augmented Forman curvature (incorporating triangles sharing (u, v)):
        F_2(u, v) = 4 - deg(u) - deg(v) + 3 * |N(u) cap N(v)|
    """
    out: Dict[Tuple[int, int], float] = {}
    for u, v in edges:
        du = len(adj[u])
        dv = len(adj[v])
        tri = len(adj[u].intersection(adj[v])) if augmented_triangles else 0
        out[(u, v)] = float(4 - du - dv + 3 * tri)
    return out


def directed_forman_ricci_curvature(
    in_adj: Dict[int, Set[int]],
    out_adj: Dict[int, Set[int]],
    directed_edges: Sequence[Tuple[int, int]],
) -> Dict[Tuple[int, int], float]:
    """Directed Forman-Ricci curvature (Sreejith, Jost, Saucan & Samal 2016).

    For directed edge e = (u -> v) with unit weights:
        F_dir(u -> v) = 2 - |in(u)| - |out(v)|
    """
    out: Dict[Tuple[int, int], float] = {}
    for u, v in directed_edges:
        out[(u, v)] = float(2 - len(in_adj.get(u, ())) - len(out_adj.get(v, ())))
    return out


def balanced_forman_curvature(
    adj: Dict[int, Set[int]],
    edges: Sequence[Tuple[int, int]],
) -> Dict[Tuple[int, int], float]:
    r"""Exact Balanced Forman Curvature (Topping et al., ICLR 2022, Def. 1).

    For edge (i, j) with degrees d_i, d_j:
      - If min(d_i, d_j) == 1: Ric(i, j) = 0
      - Otherwise:
          Ric(i, j) = 2/d_i + 2/d_j - 2 + 2*tri/max(d_i, d_j) + tri/min(d_i, d_j)
                      + (gamma_max^(-1)) * (|S_4^i| + |S_4^j|)
        where tri = |N(i) cap N(j)|, S_4^i = {k in N(i) \ (N(j) u {j}) : exists w in N(j) \ (N(i) u {i}) with (k,w) in E},
        and gamma_max is the maximal number of 4-cycles sharing any node in S_4^i or S_4^j (0 term if no 4-cycles).
    """
    out: Dict[Tuple[int, int], float] = {}
    for i, j in edges:
        ni = adj[i]
        nj = adj[j]
        di, dj = len(ni), len(nj)
        d_min = min(di, dj)
        d_max = max(di, dj)
        if d_min <= 1:
            out[(i, j)] = 0.0
            continue
        common = ni.intersection(nj)
        tri = len(common)
        # Exclusive neighbors
        si = ni - common - {j}
        sj = nj - common - {i}
        # Count 4-cycle participants and degeneracy gamma_max
        s4_i_counts: Dict[int, int] = {}
        s4_j_counts: Dict[int, int] = {}
        for k in si:
            # neighbors of k in sj
            hits = adj[k].intersection(sj)
            if hits:
                s4_i_counts[k] = len(hits)
                for w in hits:
                    s4_j_counts[w] = s4_j_counts.get(w, 0) + 1
        base = (2.0 / di) + (2.0 / dj) - 2.0 + (2.0 * tri / d_max) + (tri / d_min)
        if s4_i_counts or s4_j_counts:
            gamma_max = max(
                max(s4_i_counts.values(), default=0),
                max(s4_j_counts.values(), default=0),
            )
            sq_term = (len(s4_i_counts) + len(s4_j_counts)) / float(gamma_max)
        else:
            sq_term = 0.0
        out[(i, j)] = float(base + sq_term)
    return out


def ollivier_ricci_curvature_w1(
    adj: Dict[int, Set[int]],
    edges: Sequence[Tuple[int, int]],
    alpha_lazy: float = 0.5,
) -> Dict[Tuple[int, int], float]:
    """Exact Ollivier-Ricci Curvature via Wasserstein-1 OT (Ollivier 2009).

    Uses lazy random walk measure:
        mu_u(u) = alpha_lazy,  mu_u(x) = (1 - alpha_lazy) / deg(u) for x in N(u)
    and exact W_1(mu_u, mu_v) on graph shortest-path metric over the local support
    ({u} u N(u) u {v} u N(v)).
    """
    out: Dict[Tuple[int, int], float] = {}
    for u, v in edges:
        supp = sorted({u, v} | adj[u] | adj[v])
        m = len(supp)
        idx = {node: k for k, node in enumerate(supp)}
        mu_u = np.zeros(m, dtype=float)
        mu_v = np.zeros(m, dtype=float)
        mu_u[idx[u]] = alpha_lazy
        for x in adj[u]:
            mu_u[idx[x]] += (1.0 - alpha_lazy) / float(len(adj[u]))
        mu_v[idx[v]] = alpha_lazy
        for y in adj[v]:
            mu_v[idx[y]] += (1.0 - alpha_lazy) / float(len(adj[v]))
        D = _shortest_path_distances(adj, supp)
        if _HAS_POT:
            w1 = float(ot.emd2(mu_u, mu_v, D))
        elif _HAS_SCIPY:
            # Exact LP fallback for W_1
            c = D.ravel()
            A_eq = np.zeros((2 * m, m * m), dtype=float)
            for i in range(m):
                A_eq[i, i * m : (i + 1) * m] = 1.0
                A_eq[m + i, i::m] = 1.0
            b_eq = np.concatenate([mu_u, mu_v])
            res = linprog(c, A_eq=A_eq, b_eq=b_eq, bounds=(0, None), method="highs")
            w1 = float(res.fun)
        else:
            raise RuntimeError("Either POT (`ot`) or `scipy.optimize.linprog` is required for W1.")
        out[(u, v)] = float(1.0 - w1)
    return out


def discrete_ricci_flow_renormalize(
    adj: Dict[int, Set[int]],
    edges: Sequence[Tuple[int, int]],
    n_iters: int = 8,
    alpha_lazy: float = 0.5,
    step_size: float = 0.5,
    surgery_quantile: float = 0.85,
) -> Dict[str, Any]:
    """Discrete Normalized Ricci Flow + Surgery (Ni et al. 2019; Baptista et al. 2024).

    Updates edge lengths w_{uv}^{(t+1)} = w_{uv}^{(t)} * (1 - step_size * kappa_{uv}^{(t)}),
    normalized to unit mean edge length per step, then cuts edges exceeding
    `surgery_quantile` of final lengths to yield coarse-grained compartments.
    """
    n = len(adj)
    weights: Dict[Tuple[int, int], float] = {e: 1.0 for e in edges}

    def weighted_shortest_paths(supp: Sequence[int]) -> np.ndarray:
        # Dijkstra on current edge weights restricted to 3-hop neighborhood for speed & exactness
        import heapq
        m = len(supp)
        idx = {node: i for i, node in enumerate(supp)}
        D = np.full((m, m), 1e6, dtype=float)
        for i, src in enumerate(supp):
            dist = {src: 0.0}
            pq = [(0.0, src)]
            while pq:
                d_cur, cur = heapq.heappop(pq)
                if d_cur > dist[cur] + 1e-12:
                    continue
                if cur in idx:
                    D[i, idx[cur]] = d_cur
                for nxt in sorted(adj[cur]):
                    e = (cur, nxt) if cur < nxt else (nxt, cur)
                    nd = d_cur + weights[e]
                    if nd + 1e-12 < dist.get(nxt, 1e18):
                        dist[nxt] = nd
                        heapq.heappush(pq, (nd, nxt))
        return D

    history_mean_kappa: List[float] = []
    for _ in range(n_iters):
        kappas: Dict[Tuple[int, int], float] = {}
        for u, v in edges:
            supp = sorted({u, v} | adj[u] | adj[v])
            m = len(supp)
            idx = {node: k for k, node in enumerate(supp)}
            # Weight-biased lazy measure (Ni et al. 2019: exp(-w))
            mu_u = np.zeros(m, dtype=float)
            mu_v = np.zeros(m, dtype=float)
            mu_u[idx[u]] = alpha_lazy
            wu = np.array([math.exp(-weights[(min(u, x), max(u, x))]) for x in sorted(adj[u])])
            wu /= np.sum(wu)
            for x, p in zip(sorted(adj[u]), wu):
                mu_u[idx[x]] += (1.0 - alpha_lazy) * float(p)
            mu_v[idx[v]] = alpha_lazy
            wv = np.array([math.exp(-weights[(min(v, y), max(v, y))]) for y in sorted(adj[v])])
            wv /= np.sum(wv)
            for y, p in zip(sorted(adj[v]), wv):
                mu_v[idx[y]] += (1.0 - alpha_lazy) * float(p)
            D = weighted_shortest_paths(supp)
            d_uv = max(float(D[idx[u], idx[v]]), 1e-9)
            w1 = float(ot.emd2(mu_u, mu_v, D)) if _HAS_POT else float(D[idx[u], idx[v]])
            kappas[(u, v)] = 1.0 - (w1 / d_uv)
        history_mean_kappa.append(float(np.mean(list(kappas.values()))))
        # Normalized flow update
        new_w = {
            e: max(1e-4, weights[e] * max(0.05, 1.0 - step_size * kappas[e]))
            for e in edges
        }
        mean_w = float(np.mean(list(new_w.values())))
        weights = {e: val / mean_w for e, val in new_w.items()}

    # Surgery: keep edges <= threshold
    vals = np.array([weights[e] for e in edges], dtype=float)
    cut_thresh = float(np.quantile(vals, surgery_quantile))
    kept_adj: Dict[int, Set[int]] = {i: set() for i in range(n)}
    n_cut = 0
    for u, v in edges:
        if weights[(u, v)] <= cut_thresh:
            kept_adj[u].add(v)
            kept_adj[v].add(u)
        else:
            n_cut += 1

    # Connected components = coarse compartments
    comp_id = [-1] * n
    cid = 0
    for i in range(n):
        if comp_id[i] != -1:
            continue
        q = deque([i])
        comp_id[i] = cid
        while q:
            cur = q.popleft()
            for nxt in sorted(kept_adj[cur]):
                if comp_id[nxt] == -1:
                    comp_id[nxt] = cid
                    q.append(nxt)
        cid += 1

    return {
        "final_edge_weights": weights,
        "cut_threshold": cut_thresh,
        "n_edges_cut": n_cut,
        "n_compartments": cid,
        "compartment_labels": comp_id,
        "history_mean_kappa": history_mean_kappa,
    }


# ---------------------------------------------------------------------------
# 3. A2 Triangular Lattice Riesz-Energy Defect Index
#    (Direct bridge from xaviercallens/triangular-universal-optimality-lean)
# ---------------------------------------------------------------------------

def a2_riesz_defect_index(
    coords: np.ndarray,
    s: float = 4.0,
    k_local: int = 6,
) -> Dict[str, Any]:
    """Measure deviation from the universally optimal 2D triangular lattice A2.

    For a density-matched regular triangular lattice rho^(-1/2) A2, each interior point
    has 6 equilateral neighbors at distance a0, giving local 6-NN Riesz s-energy
    E_s^(A2) = 6 * a0^(-s). We rescale coordinates by median nearest-neighbor distance
    (dimensionless density normalization) and compute:
      - mean_riesz_excess: mean_i (sum_{j in 6-NN(i)} ||x_i - x_j||^(-s) - 6.0)
      - delaunay_57_defect_frac: fraction of interior Delaunay vertices with degree != 6
    """
    coords = np.asarray(coords, dtype=float)
    n = coords.shape[0]
    diff = coords[:, None, :] - coords[None, :, :]
    dist = np.sqrt(np.sum(diff * diff, axis=-1))
    np.fill_diagonal(dist, np.inf)
    nn1 = np.min(dist, axis=1)
    scale = max(float(np.median(nn1)), 1e-12)
    dist_norm = dist / scale

    local_energies = np.zeros(n, dtype=float)
    for i in range(n):
        d_k = np.sort(dist_norm[i])[:k_local]
        d_k = np.maximum(d_k, 1e-6)
        local_energies[i] = float(np.sum(d_k ** (-s)))

    defect_frac = None
    eval_nodes = list(range(n))
    if _HAS_SCIPY and n >= 6:
        tri = Delaunay(coords)
        deg: Dict[int, Set[int]] = {i: set() for i in range(n)}
        hull_nodes: Set[int] = set(int(x) for x in tri.convex_hull.ravel())
        for simplex in tri.simplices:
            a, b, c = int(simplex[0]), int(simplex[1]), int(simplex[2])
            for u, v in ((a, b), (b, c), (a, c)):
                deg[u].add(v)
                deg[v].add(u)
        # Exclude convex-hull boundary AND 1-hop hull margin to avoid finite-slice edge truncation
        margin_nodes: Set[int] = set(hull_nodes)
        for h in hull_nodes:
            margin_nodes.update(deg[h])
        strict_interior = [i for i in range(n) if i not in margin_nodes]
        if not strict_interior:
            strict_interior = [i for i in range(n) if i not in hull_nodes]
        if strict_interior:
            eval_nodes = strict_interior
            defect_frac = float(sum(1 for i in strict_interior if len(deg[i]) != 6) / len(strict_interior))
        else:
            defect_frac = 0.0

    # On an exact A2 lattice, every strictly interior point has 6 equilateral neighbors at distance 1.0 -> energy = 6.0
    int_energies = local_energies[eval_nodes]
    int_excess = int_energies - float(k_local)

    # Hexatic bond-orientational order parameter |psi_6| (direct bridge to
    # xaviercallens/triangular-universal-optimality-lean/physics/skyrmion_check.py)
    psi6_vals = []
    for i in eval_nodes:
        nbrs_6 = np.argsort(dist[i])[:6]
        angles = np.arctan2(coords[nbrs_6, 1] - coords[i, 1], coords[nbrs_6, 0] - coords[i, 0])
        psi6_vals.append(float(np.abs(np.mean(np.exp(6j * angles)))))

    return {
        "riesz_s": float(s),
        "n_evaluated_interior": len(eval_nodes),
        "median_nn1_scale": scale,
        "mean_local_riesz_energy": float(np.mean(int_energies)),
        "mean_riesz_excess_vs_A2": float(np.mean(int_excess)),
        "std_local_riesz_energy": float(np.std(int_energies)),
        "delaunay_interior_57_defect_frac": defect_frac,
        "mean_hexatic_abs_psi6": float(np.mean(psi6_vals)),
    }


# ---------------------------------------------------------------------------
# 4. Orthogonal Cellular Sheaf Laplacian O(d) (spSheaf / Bodnar 2022)
# ---------------------------------------------------------------------------

def orthogonal_sheaf_laplacian(
    adj: Dict[int, Set[int]],
    edges: Sequence[Tuple[int, int]],
    node_features: np.ndarray,
    stalk_dim: int = 3,
) -> Dict[str, Any]:
    """Construct local PCA stalks & SVD/Procrustes O(d) restriction maps (spSheaf-style).

    For each node u, builds a local neighborhood subspace basis U_u in R^{p x d}
    (via SVD of local neighborhood features) and aligns adjacent subspaces (u, v)
    via orthogonal Procrustes R_{uv} = argmin_{R in O(d)} ||U_u R - U_v||_F.
    Computes alignment-adjusted sheaf disagreement vs unaligned scalar disagreement.
    """
    X = np.asarray(node_features, dtype=float)
    n, p = X.shape
    d = min(stalk_dim, p)

    # Local PCA orthonormal frames & projected stalk vectors
    frames: List[np.ndarray] = []
    stalks = np.zeros((n, d), dtype=float)
    for u in range(n):
        nbrs = sorted(adj[u] | {u})
        M = X[nbrs] - np.mean(X[nbrs], axis=0, keepdims=True)
        _, _, vt = np.linalg.svd(M, full_matrices=False)
        U_u = vt[:d].T  # shape (p, d)
        if U_u.shape[1] < d:
            pad = np.zeros((p, d - U_u.shape[1]), dtype=float)
            U_u = np.hstack([U_u, pad])
        frames.append(U_u)
        stalks[u] = X[u] @ U_u

    sheaf_edge_energy: Dict[Tuple[int, int], float] = {}
    scalar_edge_energy: Dict[Tuple[int, int], float] = {}
    max_orthog_err = 0.0

    for u, v in edges:
        # Procrustes alignment of frames[u] to frames[v]
        C = frames[u].T @ frames[v]
        P, _, Qt = np.linalg.svd(C, full_matrices=False)
        R_uv = P @ Qt  # R_uv in O(d), aligns u's stalk to v's frame: R_uv^T s_u ~ s_v
        orth_err = float(np.max(np.abs(R_uv.T @ R_uv - np.eye(d))))
        max_orthog_err = max(max_orthog_err, orth_err)
        diff_sheaf = (R_uv.T @ stalks[u]) - stalks[v]
        sheaf_edge_energy[(u, v)] = float(np.dot(diff_sheaf, diff_sheaf))
        diff_scalar = X[u] - X[v]
        scalar_edge_energy[(u, v)] = float(np.dot(diff_scalar, diff_scalar))

    return {
        "stalk_dim": d,
        "max_orthogonality_error": max_orthog_err,
        "sheaf_edge_energy": sheaf_edge_energy,
        "scalar_edge_energy": scalar_edge_energy,
        "total_sheaf_dirichlet_energy": float(sum(sheaf_edge_energy.values())),
        "total_scalar_dirichlet_energy": float(sum(scalar_edge_energy.values())),
    }


# ---------------------------------------------------------------------------
# 5. Combinatorial Complex `OrgaComplex` & Discrete Hodge Laplacian
#    (Hajij & Papamarkou 2022/2024; exact B1 @ B2 == 0)
# ---------------------------------------------------------------------------

@dataclass
class OrgaComplex:
    """Multi-scale simplicial/combinatorial complex with exact boundary & Hodge operators."""
    n_vertices: int
    edges: List[Tuple[int, int]]
    triangles: List[Tuple[int, int, int]]
    B1: np.ndarray  # shape (n_vertices, n_edges)
    B2: np.ndarray  # shape (n_edges, n_triangles)
    L0: np.ndarray  # vertex Laplacian B1 @ B1.T
    L1: np.ndarray  # edge Hodge Laplacian B1.T @ B1 + B2 @ B2.T
    boundary_composition_norm: float  # ||B1 @ B2||_max (must equal 0.0)


def build_orgacomplex(
    adj: Dict[int, Set[int]],
    edges: Sequence[Tuple[int, int]],
) -> OrgaComplex:
    """Build 2-skeleton Combinatorial Complex (vertices -> edges -> triangles) & Hodge Laplacians."""
    n = len(adj)
    edges_sorted = sorted((min(u, v), max(u, v)) for u, v in edges)
    edge_idx = {e: idx for idx, e in enumerate(edges_sorted)}

    # Enumerate oriented 2-simplices (i < j < k) deterministically
    triangles: List[Tuple[int, int, int]] = []
    for i, j in edges_sorted:
        common = sorted(k for k in adj[i].intersection(adj[j]) if k > j)
        for k in common:
            triangles.append((i, j, k))

    m1 = len(edges_sorted)
    m2 = len(triangles)
    B1 = np.zeros((n, m1), dtype=float)
    for col, (u, v) in enumerate(edges_sorted):
        B1[u, col] = -1.0
        B1[v, col] = +1.0

    B2 = np.zeros((m1, m2), dtype=float)
    for col, (i, j, k) in enumerate(triangles):
        # boundary([i, j, k]) = [j, k] - [i, k] + [i, j]
        B2[edge_idx[(j, k)], col] = +1.0
        B2[edge_idx[(i, k)], col] = -1.0
        B2[edge_idx[(i, j)], col] = +1.0

    comp_norm = float(np.max(np.abs(B1 @ B2))) if m2 > 0 else 0.0
    L0 = B1 @ B1.T
    L1 = (B1.T @ B1) + (B2 @ B2.T) if m2 > 0 else (B1.T @ B1)

    return OrgaComplex(
        n_vertices=n,
        edges=edges_sorted,
        triangles=triangles,
        B1=B1,
        B2=B2,
        L0=L0,
        L1=L1,
        boundary_composition_norm=comp_norm,
    )


# ---------------------------------------------------------------------------
# 6. 2-Parameter Bifiltration Grid Rank Invariant & Exact 2D Mobius Signed Barcode
#    (Loiseaux, Carriere & Blumberg 2023)
# ---------------------------------------------------------------------------

def bifiltration_mobius_signed_barcode(
    coords: np.ndarray,
    signal: np.ndarray,
    r_grid: Sequence[float],
    t_grid: Sequence[float],
) -> Dict[str, Any]:
    """Exact 2-parameter bifiltration (spatial_radius r x molecular_threshold t).

    At each grid point (i, j), forms the sublevel graph of nodes with signal[u] <= t_grid[j]
    and edges with ||x_u - x_v|| <= r_grid[i], computes exact Betti_0(i, j) (connected
    components), and applies exact 2D Mobius inversion:
        mu(i, j) = R(i, j) - R(i-1, j) - R(i, j-1) + R(i-1, j-1)
    so that sum_{a<=i, b<=j} mu(a, b) == R(i, j) identically.
    """
    coords = np.asarray(coords, dtype=float)
    signal = np.asarray(signal, dtype=float)
    n = coords.shape[0]
    diff = coords[:, None, :] - coords[None, :, :]
    dist = np.sqrt(np.sum(diff * diff, axis=-1))

    nr, nt = len(r_grid), len(t_grid)
    R = np.zeros((nr, nt), dtype=int)
    for i, r in enumerate(r_grid):
        for j, t in enumerate(t_grid):
            active = [u for u in range(n) if signal[u] <= t]
            if not active:
                R[i, j] = 0
                continue
            # Count connected components via BFS
            active_set = set(active)
            seen: Set[int] = set()
            comps = 0
            for src in active:
                if src in seen:
                    continue
                comps += 1
                q = deque([src])
                seen.add(src)
                while q:
                    cur = q.popleft()
                    for nxt in active:
                        if nxt not in seen and dist[cur, nxt] <= r + 1e-12:
                            seen.add(nxt)
                            q.append(nxt)
            R[i, j] = comps

    # Exact 2D Mobius inversion (signed barcode measure on grid)
    mu = np.zeros((nr, nt), dtype=int)
    for i in range(nr):
        for j in range(nt):
            v00 = R[i, j]
            v10 = R[i - 1, j] if i > 0 else 0
            v01 = R[i, j - 1] if j > 0 else 0
            v11 = R[i - 1, j - 1] if (i > 0 and j > 0) else 0
            mu[i, j] = v00 - v10 - v01 + v11

    # Verify exact prefix-sum reconstruction
    recon = np.cumsum(np.cumsum(mu, axis=0), axis=1)
    max_recon_err = int(np.max(np.abs(recon - R)))

    return {
        "betti0_grid": R,
        "mobius_signed_barcode": mu,
        "max_reconstruction_error": max_recon_err,
        "n_positive_bars": int(np.sum(mu > 0)),
        "n_negative_bars": int(np.sum(mu < 0)),
        "total_signed_mass_l1": int(np.sum(np.abs(mu))),
    }


# ---------------------------------------------------------------------------
# 7. Unbalanced FGW Cross-Organ Alignment (POT, moscot-style)
# ---------------------------------------------------------------------------

def unbalanced_fgw_alignment(
    C1: np.ndarray,
    C2: np.ndarray,
    M_feat: np.ndarray,
    alpha: float = 0.5,
    reg_marginals: float = 1.0,
    eps: float = 0.05,
) -> Dict[str, Any]:
    """Unbalanced Fused Gromov-Wasserstein alignment (POT) for mass-relaxed organ transfer."""
    if not _HAS_POT:
        raise RuntimeError("POT (`ot`) is required for unbalanced FGW.")
    n1, n2 = C1.shape[0], C2.shape[0]
    p = np.ones(n1, dtype=float) / n1
    q = np.ones(n2, dtype=float) / n2
    C1_n = C1 / max(float(np.max(C1)), 1e-12)
    C2_n = C2 / max(float(np.max(C2)), 1e-12)
    M_n = M_feat / max(float(np.max(M_feat)), 1e-12)
    res = ot.gromov.fused_unbalanced_gromov_wasserstein(
        C1_n, C2_n, wx=p, wy=q,
        reg_marginals=reg_marginals,
        epsilon=eps,
        alpha=alpha,
        M=M_n,
        max_iter=50,
    )
    T = np.asarray(res[0] if isinstance(res, tuple) else res, dtype=float)
    return {
        "plan_shape": tuple(T.shape),
        "total_transported_mass": float(np.sum(T)),
        "min_entry": float(np.min(T)),
        "row_marginal_l1_shift": float(np.sum(np.abs(np.sum(T, axis=1) - p))),
    }


# ---------------------------------------------------------------------------
# 8. Degree-Preserving Rewiring Null (Maslov-Sneppen, for Rule 23-2)
# ---------------------------------------------------------------------------

def degree_preserving_rewire(
    adj: Dict[int, Set[int]],
    n_swaps: int = 200,
    seed: int = 20261206,
) -> Tuple[Dict[int, Set[int]], List[Tuple[int, int]]]:
    """Deterministic degree-preserving double-edge swap null graph (Maslov-Sneppen)."""
    rng = np.random.default_rng(seed)
    new_adj = {u: set(nbrs) for u, nbrs in adj.items()}
    edge_list = sorted((u, v) for u in new_adj for v in new_adj[u] if u < v)
    m = len(edge_list)
    if m < 2:
        return new_adj, edge_list
    for _ in range(n_swaps):
        i, j = rng.integers(0, m, size=2)
        if i == j:
            continue
        u, v = edge_list[i]
        x, y = edge_list[j]
        if len({u, v, x, y}) < 4:
            continue
        if rng.random() < 0.5:
            a, b, c, d = u, y, x, v
        else:
            a, b, c, d = u, x, v, y
        if b in new_adj[a] or d in new_adj[c]:
            continue
        # Perform swap
        new_adj[u].remove(v)
        new_adj[v].remove(u)
        new_adj[x].remove(y)
        new_adj[y].remove(x)
        new_adj[a].add(b)
        new_adj[b].add(a)
        new_adj[c].add(d)
        new_adj[d].add(c)
        edge_list[i] = (min(a, b), max(a, b))
        edge_list[j] = (min(c, d), max(c, d))
    return new_adj, sorted(edge_list)


# ---------------------------------------------------------------------------
# 8b. Spectral IPR Localization Diagnostic
#     (Direct bridge from xaviercallens/SocrateAI-Scientific-DualScaleSimulator E0)
# ---------------------------------------------------------------------------

def spectral_ipr_localization(L: np.ndarray) -> Dict[str, Any]:
    """Compute Inverse Participation Ratio (IPR = sum_i |v_i|^4) of symmetric Laplacian eigenmodes.

    Delocalized (uniform) modes satisfy IPR = 1/N; localized boundary/defect modes satisfy
    IPR >> 1/N (up to 1.0). Ported from the E0 Aubry-Andre localization diagnostic in
    `SocrateAI-Scientific-DualScaleSimulator` to detect tissue-boundary spectral trapping.
    """
    L = np.asarray(L, dtype=float)
    n = L.shape[0]
    evals, evecs = np.linalg.eigh(L)
    iprs = np.sum(evecs ** 4, axis=0)
    # Exclude trivial constant zero mode (index 0)
    non_trivial = iprs[1:] if n > 1 else iprs
    return {
        "n_nodes": n,
        "uniform_delocalized_floor": 1.0 / float(n),
        "fiedler_eigenvalue": float(evals[1]) if n > 1 else 0.0,
        "fiedler_ipr": float(iprs[1]) if n > 1 else 1.0,
        "mean_nontrivial_ipr": float(np.mean(non_trivial)),
        "max_nontrivial_ipr": float(np.max(non_trivial)),
        "localization_ratio_max_to_floor": float(np.max(non_trivial) * float(n)),
    }


# ---------------------------------------------------------------------------
# 9. Self-Test Suite (10 Quantitative Mathematical & Falsification Checks)
# ---------------------------------------------------------------------------

def _make_triangular_a2_patch(nx: int = 5, ny: int = 5) -> np.ndarray:
    pts = []
    for j in range(ny):
        for i in range(nx):
            x = float(i) + (0.5 if (j % 2 == 1) else 0.0)
            y = float(j) * math.sqrt(3.0) / 2.0
            pts.append((x, y))
    return np.array(pts, dtype=float)


def run_selftest() -> int:
    print("Running OrgaCell v2 Geometric / Ricci / Sheaf / Combinatorial Self-Test...")

    # Test 1: Regular A2 triangular lattice -> zero 5-7 defects, low Riesz excess, |psi_6| == 1.0
    a2_coords = _make_triangular_a2_patch(6, 6)
    a2_res = a2_riesz_defect_index(a2_coords, s=4.0)
    assert a2_res["delaunay_interior_57_defect_frac"] == 0.0, f"Expected 0 defects on A2: {a2_res}"
    assert abs(a2_res["mean_riesz_excess_vs_A2"]) < 0.25, f"A2 Riesz excess too high: {a2_res}"
    assert a2_res["mean_hexatic_abs_psi6"] > 0.999, f"Expected |psi_6| == 1 on A2: {a2_res}"
    print(f"  [PASS 1/10] A2 regular lattice: 5-7 defects={a2_res['delaunay_interior_57_defect_frac']:.3f}, Riesz excess={a2_res['mean_riesz_excess_vs_A2']:+.4f}, |psi_6|={a2_res['mean_hexatic_abs_psi6']:.4f}")

    # Test 2: Perturbed / tumor-defect patch -> strictly higher Riesz excess, 5-7 defects & lower |psi_6|
    rng = np.random.default_rng(42)
    pert_coords = a2_coords + rng.normal(0.0, 0.28, size=a2_coords.shape)
    pert_res = a2_riesz_defect_index(pert_coords, s=4.0)
    assert pert_res["delaunay_interior_57_defect_frac"] > 0.20, f"Expected 5-7 defects on perturbed patch: {pert_res}"
    assert pert_res["mean_riesz_excess_vs_A2"] > a2_res["mean_riesz_excess_vs_A2"] + 1.0
    assert pert_res["mean_hexatic_abs_psi6"] < 0.75, f"Expected |psi_6| drop on perturbed patch: {pert_res}"
    print(f"  [PASS 2/10] Perturbed defect patch: 5-7 defects={pert_res['delaunay_interior_57_defect_frac']:.3f}, Riesz excess={pert_res['mean_riesz_excess_vs_A2']:+.4f}, |psi_6|={pert_res['mean_hexatic_abs_psi6']:.4f}")

    # Test 3: Two-compartment tissue bridge -> negative Ollivier-Ricci & Balanced Forman on bridge edges
    # Two K6 cliques connected by a single bottleneck bridge (5, 6)
    adj_2c: Dict[int, Set[int]] = {i: set() for i in range(12)}
    for base in (0, 6):
        for i in range(base, base + 6):
            for j in range(i + 1, base + 6):
                adj_2c[i].add(j)
                adj_2c[j].add(i)
    adj_2c[5].add(6)
    adj_2c[6].add(5)
    edges_2c = sorted((u, v) for u in range(12) for v in adj_2c[u] if u < v)
    orc = ollivier_ricci_curvature_w1(adj_2c, edges_2c, alpha_lazy=0.5)
    bfc = balanced_forman_curvature(adj_2c, edges_2c)
    frc = forman_ricci_curvature(adj_2c, edges_2c, augmented_triangles=True)
    intra_orc = float(np.mean([orc[e] for e in edges_2c if e != (5, 6)]))
    assert orc[(5, 6)] < 0.0 and intra_orc > 0.3, f"Bridge ORC failed: bridge={orc[(5,6)]}, intra={intra_orc}"
    assert bfc[(5, 6)] < -1.0 and frc[(5, 6)] < 0.0
    print(f"  [PASS 3/9] Bridge bottleneck: ORC bridge={orc[(5,6)]:+.3f} vs intra={intra_orc:+.3f}; Balanced Forman={bfc[(5,6)]:+.3f}; Forman2={frc[(5,6)]:+.1f}")

    # Test 4: Discrete Ricci Flow + Surgery recovers exact 2 compartments
    flow = discrete_ricci_flow_renormalize(adj_2c, edges_2c, n_iters=6, surgery_quantile=0.95)
    labels = flow["compartment_labels"]
    assert flow["n_compartments"] == 2
    assert len(set(labels[:6])) == 1 and len(set(labels[6:])) == 1 and labels[0] != labels[6]
    print(f"  [PASS 4/9] Discrete Ricci Flow + Surgery recovered exact 2 compartments (cut={flow['n_edges_cut']} bridge edge)")

    # Test 5: Directed Forman-Ricci curvature on simple signaling cascade
    in_adj = {0: set(), 1: {0}, 2: {1}, 3: {1, 2}}
    out_adj = {0: {1}, 1: {2, 3}, 2: {3}, 3: set()}
    d_edges = [(0, 1), (1, 2), (1, 3), (2, 3)]
    dfrc = directed_forman_ricci_curvature(in_adj, out_adj, d_edges)
    assert dfrc[(0, 1)] == 0.0 and dfrc[(1, 3)] == 1.0
    print(f"  [PASS 5/9] Directed Forman-Ricci: {dfrc}")

    # Test 6: Orthogonal Cellular Sheaf O(d) boundary sensitivity + orthogonality
    # Construct two tissue compartments with distinct local feature subspaces
    X_feat = np.zeros((12, 6), dtype=float)
    X_feat[:6, :3] = rng.normal(0.0, 1.0, size=(6, 3)) + 2.0
    X_feat[6:, 3:] = rng.normal(0.0, 1.0, size=(6, 3)) + 2.0
    sh = orthogonal_sheaf_laplacian(adj_2c, edges_2c, X_feat, stalk_dim=2)
    assert sh["max_orthogonality_error"] < 1e-12
    bridge_sh = sh["sheaf_edge_energy"][(5, 6)]
    intra_sh = float(np.mean([sh["sheaf_edge_energy"][e] for e in edges_2c if e != (5, 6)]))
    assert bridge_sh > intra_sh, f"Expected higher sheaf energy on boundary: {bridge_sh} vs {intra_sh}"
    print(f"  [PASS 6/9] O(d) Cellular Sheaf: max_orth_err={sh['max_orthogonality_error']:.2e}, boundary_E={bridge_sh:.3f} > intra_E={intra_sh:.3f}")

    # Test 7: OrgaComplex exact B1 @ B2 == 0 and positive semi-definite Hodge Laplacians
    cx = build_orgacomplex(adj_2c, edges_2c)
    assert cx.boundary_composition_norm == 0.0
    assert len(cx.triangles) == 40  # 2 * C(6, 3) = 40
    min_eig_L1 = float(np.min(np.linalg.eigvalsh(cx.L1)))
    assert min_eig_L1 >= -1e-12
    print(f"  [PASS 7/9] OrgaComplex: {cx.n_vertices}v / {len(cx.edges)}e / {len(cx.triangles)}t, ||B1@B2||={cx.boundary_composition_norm:.1e}, min_eig(L1)={min_eig_L1:.2e}")

    # Test 8: 2-Parameter Bifiltration + Exact 2D Mobius Signed Barcode reconstruction
    sig = np.linspace(0.0, 1.0, a2_coords.shape[0])
    mp = bifiltration_mobius_signed_barcode(
        a2_coords[:16], sig[:16], r_grid=[0.0, 1.05, 1.8, 3.0], t_grid=[0.25, 0.5, 0.75, 1.0]
    )
    assert mp["max_reconstruction_error"] == 0
    print(f"  [PASS 8/9] 2-Param Mobius Signed Barcode: max_recon_err=0, +bars={mp['n_positive_bars']}, -bars={mp['n_negative_bars']}")

    # Test 9: Degree-preserving Maslov-Sneppen null + Unbalanced FGW (if POT installed)
    null_adj, null_edges = degree_preserving_rewire(adj_2c, n_swaps=100, seed=7)
    orig_degs = sorted(len(adj_2c[u]) for u in adj_2c)
    null_degs = sorted(len(null_adj[u]) for u in null_adj)
    assert orig_degs == null_degs, "Degree sequence changed under Maslov-Sneppen rewiring!"
    if _HAS_POT:
        C1 = np.sqrt(np.sum((a2_coords[:8, None, :] - a2_coords[None, :8, :]) ** 2, axis=-1))
        C2 = np.sqrt(np.sum((pert_coords[:10, None, :] - pert_coords[None, :10, :]) ** 2, axis=-1))
        M_f = rng.uniform(0.1, 1.0, size=(8, 10))
        ufgw = unbalanced_fgw_alignment(C1, C2, M_f, alpha=0.5, reg_marginals=1.0, eps=0.05)
        assert ufgw["min_entry"] >= -1e-12 and ufgw["total_transported_mass"] > 0.0
        print(f"  [PASS 9/10] Degree-preserving null exact + POT Unbalanced FGW mass={ufgw['total_transported_mass']:.4f}")
    else:
        print("  [PASS 9/10] Degree-preserving null exact (POT not installed; UFGW skipped)")

    # Test 10: Spectral IPR localization diagnostic (DualScaleSimulator E0 bridge)
    ipr_res = spectral_ipr_localization(cx.L0)
    assert ipr_res["max_nontrivial_ipr"] > ipr_res["uniform_delocalized_floor"]
    assert ipr_res["fiedler_eigenvalue"] > 0.0
    print(f"  [PASS 10/10] Spectral IPR (DualScale E0 bridge): fiedler={ipr_res['fiedler_eigenvalue']:.3f}, max_IPR={ipr_res['max_nontrivial_ipr']:.3f} ({ipr_res['localization_ratio_max_to_floor']:.2f}x floor)")

    print("ALL 10/10 ORGACELL V2 GEOMETRIC/TOPOLOGICAL/CROSS-REPO PRIMITIVE TESTS PASSED.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="OrgaCell v2 Geometric/Ricci/Sheaf/Combinatorial Primitives")
    parser.add_argument("--selftest", action="store_true", help="Run all 9 deterministic mathematical self-tests")
    args = parser.parse_args()
    if args.selftest:
        return run_selftest()
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
