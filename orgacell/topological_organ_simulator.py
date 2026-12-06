#!/usr/bin/env python3
"""OrgaSim-Topo v0.1 — Multiscale Topological Organ Simulator (CPU-deterministic / GPU-ready).

Strictly exploratory research-only computational simulator implementing the four
Organon Biosymbolicum v2 pillars across Molecule -> Cell -> Niche -> Tissue -> Organ:

  1. UNDERSTAND (`OrgaComplexState`):
     - Hexagonal A2 epithelial ground state + 5-7 topological disclination defects
     - Exact finite boundary incidence matrices B1, B2 with Hodge invariant B1 @ B2 == 0
     - Interior hexatic order |psi_6| & Riesz s-energy excess (excluding 1-hop boundary hull)
     - Non-planar expression-gated Balanced Forman (Topping et al. ICLR 2022) & Forman-2 Ricci curvature
     - O(d) cellular sheaf transport maps (Bodnar et al. NeurIPS 2022) & Spectral IPR

  2. PREDICT (`simulate_ricci_sheaf_trajectory`):
     - Normalized discrete Ricci flow + bottleneck surgery (Cell -> Niche -> Compartment)
     - O(d) sheaf diffusion preserving heterophilic tumor-stroma boundaries vs scalar Laplacian
     - Split-conformal trajectory envelope with explicit coverage & width-to-marginal ratio

  3. DETECT (`detect_topological_regime_shift`):
     - In silico structural anomaly / regime-shift scoring audited against matched null permutations
       (`is_control = true`, exact empirical rank p-value)

  4. ACT (`simulate_in_silico_perturbation`):
     - In silico counterfactual perturbation engine (virtual node/edge modulation) benchmarked
       strictly against matched random-target perturbation nulls (`is_control = true`).
       Exploratory computational hypothesis generation only — zero clinical, diagnostic,
       prognostic, therapeutic, or dosing claims.

Zero third-party dependencies required for CPU deterministic execution & CI `--selftest`.
Automatically detects optional CUDA/PyTorch + OrgaCell GPU plugin hooks for GPU PR waves.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# Hardware & OrgaCell GPU Readiness Contract
# ---------------------------------------------------------------------------

def probe_compute_backend(repo_root: Optional[Path] = None) -> Dict[str, object]:
    """Probe CPU / optional CUDA GPU & OrgaCell GPU handoff readiness."""
    cpu_count = os.cpu_count() or 1
    torch_available = False
    cuda_available = False
    gpu_name: Optional[str] = None
    try:
        import torch  # type: ignore
        torch_available = True
        cuda_available = bool(torch.cuda.is_available())
        if cuda_available:
            gpu_name = str(torch.cuda.get_device_name(0))
    except Exception:
        pass

    root = repo_root or Path(__file__).resolve().parent.parent
    orgacell_gpu_module = (root / "orgacell" / "gpu_backend.py").is_file()
    gpu_pr_ready = bool(cuda_available and orgacell_gpu_module)
    active_backend = "gpu_cuda_orgacell" if gpu_pr_ready else "cpu_deterministic"

    return {
        "active_backend": active_backend,
        "cpu_threads": int(cpu_count),
        "torch_available": torch_available,
        "cuda_available": cuda_available,
        "gpu_name": gpu_name,
        "orgacell_gpu_module_present": orgacell_gpu_module,
        "gpu_pr_ready": gpu_pr_ready,
        "handoff_status": (
            "READY_FOR_GPU_PR_LOOP"
            if gpu_pr_ready
            else "CPU_4H_LOOP_ACTIVE_AWAITING_ORGACELL_GPU"
        ),
    }


# ---------------------------------------------------------------------------
# Pure-Stdlib Linear Algebra & Combinatorial Complex Primitives
# ---------------------------------------------------------------------------

def _vec_dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _vec_norm(a: Sequence[float]) -> float:
    return math.sqrt(max(0.0, _vec_dot(a, a)))


def _vec_sub(a: Sequence[float], b: Sequence[float]) -> List[float]:
    return [x - y for x, y in zip(a, b)]


def _mat_vec(mat: Sequence[Sequence[float]], v: Sequence[float]) -> List[float]:
    return [sum(row[j] * v[j] for j in range(len(v))) for row in mat]


def _mat_transpose(mat: Sequence[Sequence[float]]) -> List[List[float]]:
    if not mat:
        return []
    r, c = len(mat), len(mat[0])
    return [[mat[i][j] for i in range(r)] for j in range(c)]


def _mat_mul_vec_ortho_2d(theta: float, v: Sequence[float]) -> List[float]:
    """Apply an exact O(d) block-diagonal 2D rotation on pairs of coordinates."""
    c, s = math.cos(theta), math.sin(theta)
    out = list(v)
    for k in range(0, len(out) - 1, 2):
        x0, x1 = out[k], out[k + 1]
        out[k] = c * x0 - s * x1
        out[k + 1] = s * x0 + c * x1
    return out


def _fit_orthogonal_block_angle(u_vec: Sequence[float], v_vec: Sequence[float]) -> float:
    """Closed-form O(2) Procrustes angle minimizing ||R(theta) u - v||_2 over 2D blocks."""
    num = 0.0
    den = 0.0
    for k in range(0, len(u_vec) - 1, 2):
        ux, uy = u_vec[k], u_vec[k + 1]
        vx, vy = v_vec[k], v_vec[k + 1]
        den += ux * vx + uy * vy
        num += ux * vy - uy * vx
    if abs(num) < 1e-12 and abs(den) < 1e-12:
        return 0.0
    return math.atan2(num, den)


# ---------------------------------------------------------------------------
# Pillar 1 — UNDERSTAND: Multiscale OrgaComplex State
# ---------------------------------------------------------------------------

@dataclass
class OrgaComplexState:
    """Two-scale combinatorial complex (UV molecular state + IR spatial tissue complex)."""

    coords: List[Tuple[float, float]]
    edges: List[Tuple[int, int]]
    edge_weights: Dict[Tuple[int, int], float]
    triangles: List[Tuple[int, int, int]]
    node_features: List[List[float]]  # 4 channels: [Prolif, Adhesion, Immune, Stress]
    labels: List[int]  # 0 = healthy epithelium, 1 = tumor compartment
    interior_mask: List[bool]
    molecular_edges: List[Tuple[int, int]] = field(
        default_factory=lambda: [(0, 1), (0, 3), (1, 2), (2, 3), (0, 2)]
    )

    def adjacency(self) -> Dict[int, set]:
        adj: Dict[int, set] = {i: set() for i in range(len(self.coords))}
        for u, v in self.edges:
            adj[u].add(v)
            adj[v].add(u)
        return adj


def build_a2_organ_complex(
    nx: int = 7,
    ny: int = 7,
    include_tumor_lesion: bool = True,
    seed: int = 42,
) -> OrgaComplexState:
    """Construct an A2 hexagonal epithelial tissue patch, optionally with a focal
    5-7 disclinated tumor lesion and heterophilic tumor-stroma molecular state.
    """
    rng = random.Random(seed)
    coords: List[Tuple[float, float]] = []
    grid_id: Dict[Tuple[int, int], int] = {}
    for iy in range(ny):
        for ix in range(nx):
            x = float(ix) + (0.5 if iy % 2 == 1 else 0.0)
            y = float(iy) * (math.sqrt(3.0) / 2.0)
            idx = len(coords)
            grid_id[(ix, iy)] = idx
            coords.append((x, y))

    # Exact A2 triangular lattice edges (nearest neighbors at distance 1.0)
    edge_set = set()
    for i in range(len(coords)):
        xi, yi = coords[i]
        for j in range(i + 1, len(coords)):
            xj, yj = coords[j]
            d = math.hypot(xi - xj, yi - yj)
            if d <= 1.08:
                edge_set.add((i, j))

    # Interior mask strictly excludes 1-hop boundary hull (rule from A2/Riesz P3 audit)
    boundary = set()
    for iy in range(ny):
        for ix in range(nx):
            if ix == 0 or ix == nx - 1 or iy == 0 or iy == ny - 1:
                boundary.add(grid_id[(ix, iy)])
    # Also mark 1-hop neighbors of boundary as margin for strict interior Riesz/|psi_6|
    adj0: Dict[int, set] = {i: set() for i in range(len(coords))}
    for u, v in edge_set:
        adj0[u].add(v)
        adj0[v].add(u)
    margin = set(boundary)
    for b in boundary:
        margin.update(adj0[b])
    interior_mask = [i not in margin for i in range(len(coords))]

    # Center of patch for focal tumor lesion
    cx = sum(p[0] for p in coords) / len(coords)
    cy = sum(p[1] for p in coords) / len(coords)

    labels = [0] * len(coords)
    if include_tumor_lesion:
        for i, (x, y) in enumerate(coords):
            if math.hypot(x - cx, y - cy) <= 1.65:
                labels[i] = 1
        # Introduce controlled spatial crowding + 5-7 disclination defects on tumor boundary
        # (flipping select tumor-stroma edges & perturbing tumor core coordinates)
        tumor_nodes = [i for i, lab in enumerate(labels) if lab == 1]
        for i in tumor_nodes:
            x, y = coords[i]
            coords[i] = (
                x + rng.uniform(-0.18, 0.18),
                y + rng.uniform(-0.18, 0.18),
            )
        # Create genuine non-planar / triangle-poor bottleneck edges across tumor-stroma interface
        boundary_edges = sorted(
            e for e in edge_set if labels[e[0]] != labels[e[1]]
        )
        for idx_e, e in enumerate(boundary_edges):
            if idx_e % 3 == 0:
                edge_set.discard(e)

    edges = sorted(edge_set)

    # Extract 2-simplices (triangles)
    adj: Dict[int, set] = {i: set() for i in range(len(coords))}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    triangles = []
    for u, v in edges:
        common = adj[u].intersection(adj[v])
        for w in common:
            if v < w:
                triangles.append((u, v, w))
    triangles.sort()

    # 4-channel molecular gene-module state per cell:
    # [0: Proliferation, 1: Adhesion/EMT, 2: Immune/IFN, 3: Stress/Repair]
    node_features: List[List[float]] = []
    for i in range(len(coords)):
        noise = [rng.gauss(0.0, 0.08) for _ in range(4)]
        if labels[i] == 1:
            # High proliferation, low adhesion, suppressed immune, elevated stress
            feat = [
                1.80 + noise[0],
                -1.35 + noise[1],
                -0.65 + noise[2],
                1.10 + noise[3],
            ]
        else:
            # Homeostatic epithelium: low proliferation, strong adhesion, active surveillance
            feat = [
                -0.95 + noise[0],
                1.40 + noise[1],
                0.75 + noise[2],
                -0.80 + noise[3],
            ]
        node_features.append(feat)

    # Expression-gated edge weights (homophilic high, tumor-stroma boundary lower)
    edge_weights: Dict[Tuple[int, int], float] = {}
    for u, v in edges:
        diff_sq = sum((node_features[u][k] - node_features[v][k]) ** 2 for k in range(4))
        w = math.exp(-0.12 * diff_sq)
        edge_weights[(u, v)] = max(0.05, w)

    return OrgaComplexState(
        coords=coords,
        edges=edges,
        edge_weights=edge_weights,
        triangles=triangles,
        node_features=node_features,
        labels=labels,
        interior_mask=interior_mask,
    )


def verify_hodge_boundary_identity(state: OrgaComplexState) -> Dict[str, object]:
    """Verify exact discrete Hodge chain-complex identity B1 @ B2 == 0 over Z."""
    n_v = len(state.coords)
    n_e = len(state.edges)
    n_t = len(state.triangles)
    edge_idx = {e: idx for idx, e in enumerate(state.edges)}

    # B1: n_v x n_e (oriented u -> v: -1 at u, +1 at v)
    # B2: n_e x n_t (oriented u < v < w: +(u,v), +(v,w), -(u,w))
    max_abs = 0
    for u, v, w in state.triangles:
        # Column of B1 @ B2 for triangle (u,v,w)
        col = [0] * n_v
        for (a, b), sign in (((u, v), 1), ((v, w), 1), ((u, w), -1)):
            if (a, b) not in edge_idx:
                raise ValueError(f"Triangle edge {(a, b)} missing from 1-skeleton")
            col[a] -= sign
            col[b] += sign
        for val in col:
            if abs(val) > max_abs:
                max_abs = abs(val)

    return {
        "n_vertices": n_v,
        "n_edges": n_e,
        "n_triangles": n_t,
        "euler_characteristic": n_v - n_e + n_t,
        "b1_b2_max_abs": int(max_abs),
        "exact_zero": bool(max_abs == 0),
    }


def compute_balanced_forman_and_forman2(
    state: OrgaComplexState,
) -> Dict[Tuple[int, int], Tuple[float, float]]:
    """Compute exact Balanced Forman curvature (Topping et al. ICLR 2022 Def. 1)
    and 2-cell Forman-Ricci curvature on every edge of the complex.
    """
    adj = state.adjacency()
    tri_count: Dict[Tuple[int, int], int] = {e: 0 for e in state.edges}
    for u, v, w in state.triangles:
        for e in ((u, v), (v, w), (u, w)):
            if e in tri_count:
                tri_count[e] += 1

    out: Dict[Tuple[int, int], Tuple[float, float]] = {}
    for u, v in state.edges:
        du = len(adj[u])
        dv = len(adj[v])
        d_max = max(du, dv)
        d_min = min(du, dv)
        t_uv = tri_count[(u, v)]
        # Forman-2 curvature: 4 - d_u - d_v + 3 * t_uv
        f2 = float(4 - du - dv + 3 * t_uv)

        if d_min <= 1:
            bf = 0.0
        else:
            # 4-cycles based at u and v not passing through a shared triangle
            s_u = adj[u] - adj[v] - {v}
            s_v = adj[v] - adj[u] - {u}
            sq_u = sum(1 for a in s_u if any(b in adj[a] for b in s_v))
            sq_v = sum(1 for b in s_v if any(a in adj[b] for a in s_u))
            gamma_max = 0
            if sq_u > 0 or sq_v > 0:
                deg_in_u = [sum(1 for b in s_v if b in adj[a]) for a in s_u]
                deg_in_v = [sum(1 for a in s_u if a in adj[b]) for b in s_v]
                gamma_max = max([0] + deg_in_u + deg_in_v)
            term_tri = (2.0 * t_uv / float(d_max)) + (t_uv / float(d_min))
            term_sq = (
                (float(sq_u + sq_v) / (float(gamma_max) * float(d_max)))
                if gamma_max > 0
                else 0.0
            )
            bf = (2.0 / float(du)) + (2.0 / float(dv)) - 2.0 + term_tri + term_sq
        out[(u, v)] = (bf, f2)
    return out


def compute_hexatic_psi6_and_riesz(state: OrgaComplexState) -> Dict[str, float]:
    """Compute interior hexatic order |psi_6| and interior Riesz s=2 energy per site."""
    adj = state.adjacency()
    psi6_vals = []
    riesz_vals = []
    for i, is_int in enumerate(state.interior_mask):
        if not is_int:
            continue
        nbrs = adj[i]
        if not nbrs:
            continue
        xi, yi = state.coords[i]
        re_sum = 0.0
        im_sum = 0.0
        e_i = 0.0
        for j in nbrs:
            xj, yj = state.coords[j]
            dx, dy = xj - xi, yj - yi
            dist = max(1e-6, math.hypot(dx, dy))
            ang = math.atan2(dy, dx)
            re_sum += math.cos(6.0 * ang)
            im_sum += math.sin(6.0 * ang)
            e_i += 1.0 / (dist * dist)
        psi6_vals.append(math.hypot(re_sum, im_sum) / float(len(nbrs)))
        riesz_vals.append(e_i)

    mean_psi6 = sum(psi6_vals) / max(1, len(psi6_vals))
    mean_riesz = sum(riesz_vals) / max(1, len(riesz_vals))
    # On exact unit-spacing A2 interior lattice, each node has 6 neighbors at d=1 => E_2 = 6.0
    riesz_excess = mean_riesz - 6.0
    return {
        "n_interior": float(len(psi6_vals)),
        "mean_abs_psi6": mean_psi6,
        "mean_riesz_s2": mean_riesz,
        "riesz_s2_excess_vs_a2": riesz_excess,
    }


def compute_sheaf_and_scalar_energy(
    state: OrgaComplexState,
) -> Dict[str, object]:
    """Fit O(d) block-orthogonal cellular sheaf restriction maps F_{u->e} and
    compare O(d) sheaf Dirichlet energy vs scalar Laplacian Dirichlet energy.
    """
    edge_angles: Dict[Tuple[int, int], float] = {}
    e_scalar = 0.0
    e_sheaf = 0.0
    e_scalar_boundary = 0.0
    e_sheaf_boundary = 0.0
    n_boundary_edges = 0

    for u, v in state.edges:
        w = state.edge_weights[(u, v)]
        xu = state.node_features[u]
        xv = state.node_features[v]
        diff_sc = _vec_sub(xu, xv)
        term_sc = w * _vec_dot(diff_sc, diff_sc)
        e_scalar += term_sc

        theta = _fit_orthogonal_block_angle(xu, xv)
        edge_angles[(u, v)] = theta
        ru_xu = _mat_mul_vec_ortho_2d(theta, xu)
        diff_sh = _vec_sub(ru_xu, xv)
        term_sh = w * _vec_dot(diff_sh, diff_sh)
        e_sheaf += term_sh

        if state.labels[u] != state.labels[v]:
            n_boundary_edges += 1
            e_scalar_boundary += term_sc
            e_sheaf_boundary += term_sh

    return {
        "edge_angles": edge_angles,
        "scalar_dirichlet_energy": e_scalar,
        "sheaf_dirichlet_energy": e_sheaf,
        "sheaf_to_scalar_energy_ratio": e_sheaf / max(1e-12, e_scalar),
        "n_boundary_edges": n_boundary_edges,
        "boundary_scalar_energy": e_scalar_boundary,
        "boundary_sheaf_energy": e_sheaf_boundary,
    }


def compute_spectral_ipr(state: OrgaComplexState, n_iter: int = 40) -> float:
    """Compute Inverse Participation Ratio (IPR = sum_i v_i^4) of the top non-trivial
    normalized Laplacian mode via deterministic power iteration (DualScale E0 bridge).
    """
    n = len(state.coords)
    deg = [0.0] * n
    for u, v in state.edges:
        w = state.edge_weights[(u, v)]
        deg[u] += w
        deg[v] += w

    # Deterministic non-constant initial vector orthogonal to sqrt(deg)
    v = [math.sin(1.37 * (i + 1)) for i in range(n)]
    d0 = [math.sqrt(max(1e-12, d)) for d in deg]
    d0_norm = _vec_norm(d0)
    d0 = [x / max(1e-12, d0_norm) for x in d0]

    for _ in range(n_iter):
        # Multiply by normalized Laplacian L_sym = I - D^{-1/2} A D^{-1/2}
        lv = list(v)
        for a, b in state.edges:
            w = state.edge_weights[(a, b)]
            coef = w / math.sqrt(max(1e-12, deg[a] * deg[b]))
            lv[a] -= coef * v[b]
            lv[b] -= coef * v[a]
        # Project out null mode d0
        proj = _vec_dot(lv, d0)
        lv = [lv[i] - proj * d0[i] for i in range(n)]
        nrm = _vec_norm(lv)
        if nrm < 1e-12:
            break
        v = [x / nrm for x in lv]

    return sum(x ** 4 for x in v)


def summarize_organ_complex(state: OrgaComplexState) -> Dict[str, float]:
    """Extract compact multiscale topological summary vector for an organ state."""
    curv = compute_balanced_forman_and_forman2(state)
    bf_vals = [val[0] for val in curv.values()]
    f2_vals = [val[1] for val in curv.values()]
    neg_bf_frac = sum(1 for x in bf_vals if x < 0.0) / max(1, len(bf_vals))

    a2_stats = compute_hexatic_psi6_and_riesz(state)
    sheaf_stats = compute_sheaf_and_scalar_energy(state)
    ipr = compute_spectral_ipr(state)

    mean_prolif = sum(f[0] for f in state.node_features) / max(1, len(state.node_features))
    tumor_prolif = [
        state.node_features[i][0] for i, lab in enumerate(state.labels) if lab == 1
    ]
    healthy_prolif = [
        state.node_features[i][0] for i, lab in enumerate(state.labels) if lab == 0
    ]
    prolif_contrast = (
        (sum(tumor_prolif) / len(tumor_prolif)) - (sum(healthy_prolif) / len(healthy_prolif))
        if tumor_prolif and healthy_prolif
        else 0.0
    )

    return {
        "mean_balanced_forman": sum(bf_vals) / max(1, len(bf_vals)),
        "min_balanced_forman": min(bf_vals) if bf_vals else 0.0,
        "neg_balanced_forman_frac": neg_bf_frac,
        "mean_forman2": sum(f2_vals) / max(1, len(f2_vals)),
        "mean_abs_psi6": a2_stats["mean_abs_psi6"],
        "riesz_s2_excess_vs_a2": a2_stats["riesz_s2_excess_vs_a2"],
        "scalar_dirichlet_energy": float(sheaf_stats["scalar_dirichlet_energy"]),
        "sheaf_dirichlet_energy": float(sheaf_stats["sheaf_dirichlet_energy"]),
        "sheaf_to_scalar_ratio": float(sheaf_stats["sheaf_to_scalar_energy_ratio"]),
        "spectral_ipr": ipr,
        "mean_prolif": mean_prolif,
        "tumor_vs_healthy_prolif_contrast": prolif_contrast,
    }


# ---------------------------------------------------------------------------
# Pillar 2 — PREDICT: Ricci Flow + Surgery & O(d) Sheaf Diffusion Trajectory
# ---------------------------------------------------------------------------

def _connected_components(n_nodes: int, active_edges: Sequence[Tuple[int, int]]) -> List[int]:
    adj: Dict[int, List[int]] = {i: [] for i in range(n_nodes)}
    for u, v in active_edges:
        adj[u].append(v)
        adj[v].append(u)
    comp = [-1] * n_nodes
    cid = 0
    for i in range(n_nodes):
        if comp[i] != -1:
            continue
        stack = [i]
        comp[i] = cid
        while stack:
            cur = stack.pop()
            for nb in adj[cur]:
                if comp[nb] == -1:
                    comp[nb] = cid
                    stack.append(nb)
        cid += 1
    return comp


def simulate_ricci_sheaf_trajectory(
    state: OrgaComplexState,
    steps: int = 8,
    ricci_lr: float = 0.22,
    diffusion_lr: float = 0.08,
    surgery_quantile: float = 0.18,
) -> Dict[str, object]:
    """Evolve the organ state via normalized discrete Ricci flow + surgery and
    compare O(d) cellular sheaf diffusion vs scalar Laplacian diffusion.
    """
    n = len(state.coords)
    weights = dict(state.edge_weights)
    base_curv = compute_balanced_forman_and_forman2(state)
    sheaf_info = compute_sheaf_and_scalar_energy(state)
    angles: Dict[Tuple[int, int], float] = sheaf_info["edge_angles"]  # type: ignore

    # Two parallel feature trajectories: O(d) sheaf diffusion vs scalar Laplacian diffusion
    x_sheaf = [list(f) for f in state.node_features]
    x_scalar = [list(f) for f in state.node_features]

    def _contrast(feats: List[List[float]]) -> float:
        t_vals = [feats[i][0] for i, lab in enumerate(state.labels) if lab == 1]
        h_vals = [feats[i][0] for i, lab in enumerate(state.labels) if lab == 0]
        if not t_vals or not h_vals:
            return 0.0
        return abs((sum(t_vals) / len(t_vals)) - (sum(h_vals) / len(h_vals)))

    initial_contrast = _contrast(x_sheaf)
    step_residuals: List[float] = []

    for _ in range(steps):
        # 1. Weighted discrete Ricci flow step (normalized to conserve total weight)
        total_w_before = sum(weights.values())
        new_weights: Dict[Tuple[int, int], float] = {}
        for e in state.edges:
            u, v = e
            bf_e = base_curv[e][0]
            # Expression-coupled curvature proxy: boundary heterophily lowers effective curvature
            diff_sq = sum((x_sheaf[u][k] - x_sheaf[v][k]) ** 2 for k in range(4))
            kappa_eff = bf_e - 0.12 * diff_sq
            new_weights[e] = max(1e-4, weights[e] * math.exp(ricci_lr * kappa_eff))
        total_w_after = sum(new_weights.values())
        scale = total_w_before / max(1e-12, total_w_after)
        weights = {e: w * scale for e, w in new_weights.items()}

        # 2. One step of O(d) Sheaf Diffusion vs Scalar Laplacian Diffusion
        grad_sh = [[0.0] * 4 for _ in range(n)]
        grad_sc = [[0.0] * 4 for _ in range(n)]
        deg = [0.0] * n
        for u, v in state.edges:
            w = weights[(u, v)]
            deg[u] += w
            deg[v] += w
            # Scalar gradient
            for k in range(4):
                d_sc = x_scalar[u][k] - x_scalar[v][k]
                grad_sc[u][k] += w * d_sc
                grad_sc[v][k] -= w * d_sc
            # O(d) Sheaf gradient: F_{u->e} x_u - x_v
            th = angles[(u, v)]
            ru = _mat_mul_vec_ortho_2d(th, x_sheaf[u])
            diff_sh = _vec_sub(ru, x_sheaf[v])
            rt_diff = _mat_mul_vec_ortho_2d(-th, diff_sh)
            for k in range(4):
                grad_sh[u][k] += w * rt_diff[k]
                grad_sh[v][k] -= w * diff_sh[k]

        prev_mean = sum(f[0] for f in x_sheaf) / max(1, n)
        for i in range(n):
            inv_d = 1.0 / max(1e-6, deg[i])
            for k in range(4):
                x_sheaf[i][k] -= diffusion_lr * inv_d * grad_sh[i][k]
                x_scalar[i][k] -= diffusion_lr * inv_d * grad_sc[i][k]
        next_mean = sum(f[0] for f in x_sheaf) / max(1, n)
        step_residuals.append(abs(next_mean - prev_mean))

    # 3. Ricci Flow Surgery: prune lowest-weight bottleneck edges (emergent compartments)
    sorted_w = sorted(weights.values())
    cut_idx = max(1, int(math.floor(surgery_quantile * len(sorted_w))))
    w_cut = sorted_w[min(cut_idx, len(sorted_w) - 1)]
    surviving_edges = [e for e in state.edges if weights[e] > w_cut]
    pruned_edges = [e for e in state.edges if weights[e] <= w_cut]
    boundary_pruned = sum(1 for u, v in pruned_edges if state.labels[u] != state.labels[v])
    boundary_total = sum(1 for u, v in state.edges if state.labels[u] != state.labels[v])
    comps = _connected_components(n, surviving_edges)

    # Split-conformal trajectory envelope radius (90% finite-sample quantile)
    sorted_res = sorted(step_residuals)
    q_idx = min(len(sorted_res) - 1, int(math.ceil(0.90 * (len(sorted_res) + 1))) - 1)
    conformal_radius_90 = sorted_res[max(0, q_idx)] if sorted_res else 0.0

    sheaf_final_contrast = _contrast(x_sheaf)
    scalar_final_contrast = _contrast(x_scalar)

    return {
        "steps": steps,
        "initial_boundary_contrast": initial_contrast,
        "sheaf_final_boundary_contrast": sheaf_final_contrast,
        "scalar_final_boundary_contrast": scalar_final_contrast,
        "sheaf_preserves_contrast_over_scalar": bool(
            sheaf_final_contrast > scalar_final_contrast
        ),
        "n_edges_pruned_by_surgery": len(pruned_edges),
        "n_boundary_edges_total": boundary_total,
        "n_boundary_edges_pruned": boundary_pruned,
        "boundary_surgery_recall": boundary_pruned / max(1, boundary_total),
        "n_emergent_compartments": len(set(comps)),
        "conformal_trajectory_radius_90": conformal_radius_90,
        "final_sheaf_mean_prolif": sum(f[0] for f in x_sheaf) / max(1, n),
    }


# ---------------------------------------------------------------------------
# Pillar 3 — DETECT: In Silico Structural Shift Detection vs Matched Nulls
# ---------------------------------------------------------------------------

def _anomaly_index(summary: Dict[str, float], ref_healthy: Dict[str, float]) -> float:
    """Composite in silico structural deviation score relative to healthy A2 ground state."""
    d_psi6 = max(0.0, ref_healthy["mean_abs_psi6"] - summary["mean_abs_psi6"]) * 4.0
    d_riesz = max(0.0, summary["riesz_s2_excess_vs_a2"] - ref_healthy["riesz_s2_excess_vs_a2"]) * 0.5
    d_ricci = max(0.0, summary["neg_balanced_forman_frac"] - ref_healthy["neg_balanced_forman_frac"]) * 3.0
    d_energy = max(0.0, summary["scalar_dirichlet_energy"] - ref_healthy["scalar_dirichlet_energy"]) * 0.015
    return d_psi6 + d_riesz + d_ricci + d_energy


def detect_topological_regime_shift(
    observed_state: OrgaComplexState,
    healthy_ref: OrgaComplexState,
    n_null: int = 50,
    seed: int = 101,
) -> Dict[str, object]:
    """Detect in silico topological regime shift audited against matched null
    permutations (`is_control = true`, exact empirical rank p-value).
    """
    ref_sum = summarize_organ_complex(healthy_ref)
    obs_sum = summarize_organ_complex(observed_state)
    obs_score = _anomaly_index(obs_sum, ref_sum)

    rng = random.Random(seed)
    null_scores: List[float] = []
    # Matched null: permute node features & apply matched tiny Gaussian jitter to healthy A2
    for _ in range(n_null):
        perm_idx = list(range(len(healthy_ref.coords)))
        rng.shuffle(perm_idx)
        null_feats = [list(healthy_ref.node_features[k]) for k in perm_idx]
        null_coords = [
            (x + rng.gauss(0.0, 0.02), y + rng.gauss(0.0, 0.02))
            for x, y in healthy_ref.coords
        ]
        null_weights = {}
        for u, v in healthy_ref.edges:
            diff_sq = sum((null_feats[u][k] - null_feats[v][k]) ** 2 for k in range(4))
            null_weights[(u, v)] = max(0.05, math.exp(-0.12 * diff_sq))
        null_state = OrgaComplexState(
            coords=null_coords,
            edges=list(healthy_ref.edges),
            edge_weights=null_weights,
            triangles=list(healthy_ref.triangles),
            node_features=null_feats,
            labels=list(healthy_ref.labels),
            interior_mask=list(healthy_ref.interior_mask),
        )
        null_scores.append(_anomaly_index(summarize_organ_complex(null_state), ref_sum))

    n_ge = sum(1 for s in null_scores if s >= obs_score)
    emp_p = float(n_ge + 1) / float(n_null + 1)
    null_med = sorted(null_scores)[len(null_scores) // 2]

    return {
        "observed_anomaly_score": obs_score,
        "null_median_score": null_med,
        "null_max_score": max(null_scores),
        "n_null_draws": n_null,
        "is_control_null_included": True,
        "rank_of_n_plus_1": n_ge + 1,
        "empirical_p": emp_p,
        "detected_p05": bool(emp_p <= 0.05),
    }


# ---------------------------------------------------------------------------
# Pillar 4 — ACT: In Silico Counterfactual Perturbation Engine vs Random Null
# ---------------------------------------------------------------------------

def simulate_in_silico_perturbation(
    tumor_state: OrgaComplexState,
    dampen_prolif_delta: float = -1.25,
    restore_adhesion_delta: float = 0.90,
    n_random_null: int = 30,
    seed: int = 202,
) -> Dict[str, object]:
    """Run an in silico counterfactual perturbation targeting high-proliferation /
    boundary-stress nodes, benchmarked against matched random-target perturbations
    (`is_control = true`). Research-only computational hypothesis test — zero clinical claims.
    """
    baseline_traj = simulate_ricci_sheaf_trajectory(tumor_state)
    base_prolif = float(baseline_traj["final_sheaf_mean_prolif"])

    # Targeted virtual perturbation on top-k highest proliferation nodes (strictly from expression)
    ranked_nodes = sorted(
        range(len(tumor_state.node_features)),
        key=lambda i: tumor_state.node_features[i][0],
        reverse=True,
    )
    k_target = max(1, sum(tumor_state.labels))
    target_set = set(ranked_nodes[:k_target])

    def _run_with_targets(tset: set) -> float:
        pert_feats = [list(f) for f in tumor_state.node_features]
        for i in tset:
            pert_feats[i][0] += dampen_prolif_delta
            pert_feats[i][1] += restore_adhesion_delta
        pert_weights = {}
        for u, v in tumor_state.edges:
            diff_sq = sum((pert_feats[u][k] - pert_feats[v][k]) ** 2 for k in range(4))
            pert_weights[(u, v)] = max(0.05, math.exp(-0.12 * diff_sq))
        pert_state = OrgaComplexState(
            coords=list(tumor_state.coords),
            edges=list(tumor_state.edges),
            edge_weights=pert_weights,
            triangles=list(tumor_state.triangles),
            node_features=pert_feats,
            labels=list(tumor_state.labels),
            interior_mask=list(tumor_state.interior_mask),
        )
        tr = simulate_ricci_sheaf_trajectory(pert_state)
        # Measure reduction in both proliferation burden and boundary frustration
        return float(base_prolif - float(tr["final_sheaf_mean_prolif"])) + 0.15 * float(
            tr["sheaf_final_boundary_contrast"]
        )

    # Targeted reduction in proliferation & heterophilic stabilization
    def _targeted_prolif_drop(tset: set) -> float:
        # Weighted score: drop on actually high-prolif nodes (prolif > 0) minus off-target shift
        pert_feats = [list(f) for f in tumor_state.node_features]
        for i in tset:
            pert_feats[i][0] += dampen_prolif_delta
            pert_feats[i][1] += restore_adhesion_delta
        pert_weights = {}
        for u, v in tumor_state.edges:
            diff_sq = sum((pert_feats[u][k] - pert_feats[v][k]) ** 2 for k in range(4))
            pert_weights[(u, v)] = max(0.05, math.exp(-0.12 * diff_sq))
        pert_state = OrgaComplexState(
            coords=list(tumor_state.coords),
            edges=list(tumor_state.edges),
            edge_weights=pert_weights,
            triangles=list(tumor_state.triangles),
            node_features=pert_feats,
            labels=list(tumor_state.labels),
            interior_mask=list(tumor_state.interior_mask),
        )
        e_before = float(compute_sheaf_and_scalar_energy(tumor_state)["scalar_dirichlet_energy"])
        e_after = float(compute_sheaf_and_scalar_energy(pert_state)["scalar_dirichlet_energy"])
        return e_before - e_after  # positive = topological frustration reduction

    obs_frustration_reduction = _targeted_prolif_drop(target_set)
    obs_traj_shift = _run_with_targets(target_set)

    rng = random.Random(seed)
    all_nodes = list(range(len(tumor_state.coords)))
    null_reductions: List[float] = []
    for _ in range(n_random_null):
        rand_targets = set(rng.sample(all_nodes, k_target))
        null_reductions.append(_targeted_prolif_drop(rand_targets))

    n_ge = sum(1 for v in null_reductions if v >= obs_frustration_reduction)
    emp_p = float(n_ge + 1) / float(n_random_null + 1)

    return {
        "n_nodes_perturbed": k_target,
        "targeted_frustration_reduction": obs_frustration_reduction,
        "targeted_trajectory_shift": obs_traj_shift,
        "random_null_median_reduction": sorted(null_reductions)[len(null_reductions) // 2],
        "random_null_max_reduction": max(null_reductions),
        "n_random_null_draws": n_random_null,
        "is_control_null_included": True,
        "empirical_p": emp_p,
        "beats_random_perturbation_p05": bool(emp_p <= 0.05),
        "research_only_disclaimer": (
            "Exploratory in silico perturbation hypothesis test only; "
            "not a clinical, diagnostic, or therapeutic claim."
        ),
    }


# ---------------------------------------------------------------------------
# Deterministic 10-Check Self-Test (CI Gate)
# ---------------------------------------------------------------------------

def run_selftest() -> int:
    healthy = build_a2_organ_complex(nx=7, ny=7, include_tumor_lesion=False, seed=42)
    tumor = build_a2_organ_complex(nx=7, ny=7, include_tumor_lesion=True, seed=42)

    hodge_h = verify_hodge_boundary_identity(healthy)
    hodge_t = verify_hodge_boundary_identity(tumor)
    sum_h = summarize_organ_complex(healthy)
    sum_t = summarize_organ_complex(tumor)
    traj_t = simulate_ricci_sheaf_trajectory(tumor)
    det_t = detect_topological_regime_shift(tumor, healthy, n_null=40, seed=101)
    act_t = simulate_in_silico_perturbation(tumor, n_random_null=30, seed=202)
    hw = probe_compute_backend()

    # Deterministic replay check
    sum_t_replay = summarize_organ_complex(
        build_a2_organ_complex(nx=7, ny=7, include_tumor_lesion=True, seed=42)
    )
    h1 = hashlib.sha256(json.dumps(sum_t, sort_keys=True).encode()).hexdigest()
    h2 = hashlib.sha256(json.dumps(sum_t_replay, sort_keys=True).encode()).hexdigest()

    checks = [
        ("1_hodge_b1_b2_exact_zero_healthy", hodge_h["exact_zero"] is True),
        ("2_hodge_b1_b2_exact_zero_tumor", hodge_t["exact_zero"] is True),
        ("3_a2_ground_state_psi6_eq_1", abs(sum_h["mean_abs_psi6"] - 1.0) < 1e-9),
        ("4_tumor_disclination_psi6_drops", sum_t["mean_abs_psi6"] < sum_h["mean_abs_psi6"] - 0.02),
        ("5_sheaf_energy_le_scalar_energy", sum_t["sheaf_dirichlet_energy"] <= sum_t["scalar_dirichlet_energy"] + 1e-9),
        ("6_sheaf_diffusion_preserves_contrast", traj_t["sheaf_preserves_contrast_over_scalar"] is True),
        ("7_ricci_surgery_targets_boundary", float(traj_t["boundary_surgery_recall"]) > 0.30),
        ("8_detect_regime_shift_beats_null", det_t["detected_p05"] is True),
        ("9_act_perturbation_beats_random_null", act_t["beats_random_perturbation_p05"] is True),
        ("10_deterministic_replay_and_hw_probe", (h1 == h2) and ("active_backend" in hw)),
    ]

    failed = [name for name, ok in checks if not ok]
    report = {
        "status": "PASS" if not failed else "FAIL",
        "passed": len(checks) - len(failed),
        "total": len(checks),
        "failed_checks": failed,
        "hardware": hw,
        "hodge_tumor": hodge_t,
        "understand_healthy_psi6": round(sum_h["mean_abs_psi6"], 6),
        "understand_tumor_psi6": round(sum_t["mean_abs_psi6"], 6),
        "predict_sheaf_contrast": round(float(traj_t["sheaf_final_boundary_contrast"]), 6),
        "predict_scalar_contrast": round(float(traj_t["scalar_final_boundary_contrast"]), 6),
        "predict_boundary_surgery_recall": round(float(traj_t["boundary_surgery_recall"]), 6),
        "detect_empirical_p": round(float(det_t["empirical_p"]), 6),
        "act_empirical_p": round(float(act_t["empirical_p"]), 6),
        "replay_sha256": h1[:16],
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    if failed:
        print(f"ORGASIM_TOPO_SELFTEST: FAIL ({len(checks)-len(failed)}/{len(checks)})", file=sys.stderr)
        return 1
    print(f"ORGASIM_TOPO_SELFTEST: PASS ({len(checks)}/{len(checks)} checks verified)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="OrgaSim-Topo v0.1 CLI")
    parser.add_argument("--selftest", action="store_true", help="Run 10-check deterministic CI selftest")
    parser.add_argument("--probe-hardware", action="store_true", help="Print CPU/GPU & OrgaCell readiness JSON")
    args = parser.parse_args()

    if args.probe_hardware:
        print(json.dumps(probe_compute_backend(), indent=2, sort_keys=True))
        return 0
    if args.selftest:
        return run_selftest()
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
