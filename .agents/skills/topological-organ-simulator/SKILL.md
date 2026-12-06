---
name: topological-organ-simulator
description: Build, audit, and advance the Organon Biosymbolicum multiscale Topological Organ Simulator (OrgaSim-Topo) across Understand (OrgaComplex/Ricci/A2/Sheaf), Predict (Ricci Flow+Surgery & matched-coverage conformal), Detect (in silico regime shifts vs 200 nulls), and Act (in silico counterfactual perturbations vs random nulls), executing 4-hour CPU waves now and transitioning automatically to GPU PRs once OrgaCell GPU lands on main.
---

# Topological Organ Simulator (`OrgaSim-Topo`) Skill

Use this skill whenever designing, implementing, auditing, or scheduling 4-hour research waves for the multiscale **Topological Organ Simulator** (`Molecule → Cell → Niche → Tissue → Organ`) in CPU mode or GPU PR mode.

> **Research-Only Boundary:** All simulator runs, regime-shift detectors, and counterfactual perturbations are strictly *in silico* exploratory computational hypothesis tests. Never make clinical, diagnostic, prognostic, therapeutic, or dosing claims.

## 1. Four-Pillar Engineering Checklist

Before opening any PR or pushing an `ext/D##` wave branch, verify all four simulator invariants:

1. **Understand (`OrgaComplex` Representation):**
   - Exact finite chain-complex boundary identity `B1 @ B2 == 0` verified programmatically.
   - Interior $A_2$ hexatic order `$|\psi_6|$` and Riesz $s$-energy excess `$\Delta E_s$` computed strictly after excluding the convex hull and 1-hop boundary margin.
   - Discrete curvature computed on **non-planar** expression-gated spatial graphs or molecular interactomes (planar Delaunay interior edges share `t = 2` triangles where Balanced Forman degenerates; report planar Gauss–Bonnet degree defect separately from non-planar Ricci bottlenecks).
   - $O(d)$ Procrustes cellular sheaf restriction maps `F_{u -> e}` compared directly against scalar Laplacian Dirichlet energy.

2. **Predict (Ricci-Sheaf Dynamics & Matched-Coverage Conformal):**
   - Normalized discrete Ricci flow conserves total edge weight at every step; surgery cuts are evaluated by boundary recall and emergent compartment separation (`Cell → Niche → Compartment`).
   - Compare $O(d)$ sheaf diffusion directly against scalar Laplacian diffusion on heterophilic tumor–stroma contrast.
   - Conformal uncertainty arms obey `24-4`: compare arms at **matched empirical coverage** (e.g., `0.900` via `alpha_grid` interpolation) or display coverage alongside both Winkler score and `W/Marg` width.
   - Never report cross-platform `mean ΔR²` under `features_only_within_sample_z` (`23-1`).

3. **Detect (*In Silico* Structural Regime Shifts):**
   - Every topological detector (Ricci bottlenecks, disclinations, sheaf frustration, Baptista curvature–entropy decoupling, 2-parameter Möbius signed barcodes) MUST be audited against **`200` matched nulls** (`is_control = true`, rule `23-2`).
   - Store **all `200` null draws** and every number cited in prose directly inside `*_summary.psv` (`24-2`), and pass the anti-duplicate check (`24-1`).

4. **Act (*In Silico* Counterfactual Perturbations):**
   - Virtual node/edge perturbations and pharmacogenomic conformal predictions MUST run on **pre-declared fresh held-out entities** (`0/N` overlap with prior packages, rule `23-3`) and be benchmarked against **matched random-target perturbation nulls** (`is_control = true`).

## 2. CPU 4-Hour Loop → OrgaCell GPU PR Transition Protocol

At the start of every 4-hour wave:

```bash
python3 -B -P orgacell/topological_organ_simulator.py --probe-hardware
python3 -B -P orgacell/topological_organ_simulator.py --selftest
```

- **While `gpu_pr_ready == false` (CPU Phase):**
  - Run 4 orthogonal CPU packages per 4-hour wave (`ext/D##`..`ext/D##+3`), advancing Ricci Flow + Surgery, $O(d)$ Cellular Sheaves, `POT` Unbalanced FGW/COOT, 2D Möbius persistence, fresh held-out conformal panels, and composable Lean 4 modules (`#48`–`#52`, strict `24-5`/`17-1` arithmetic naming).
- **Once `gpu_pr_ready == true` (`cuda_available == true` AND `orgacell/gpu_backend.py` merged on `origin/main`):**
  - Activate the GPU PR track (`feat/orgasim-gpu-*` / `ext/D<NN>-gpu-*`) for full-slide GPU Ricci flow, $\text{SE}(2)/\text{SE}(3)$ equivariant sheaf neural operators, GPU Sinkhorn UFGW/COOT, and large-scale counterfactual perturbation sweeps.
  - Assert numerical parity against the CPU deterministic oracle (`max_abs_diff < 1e-5` on deterministic linear operators) before Goldfish audit and PR push.

## 3. Mandatory Pre-Push Verification Sequence

1. Sync cleanly with `origin/main` (never modify `main` directly) and read the newest `origin/feedback/REV-*` round (`23-4`, `25-1`).
2. Run zero-context Goldfish Critic (`pro`) on every local branch; remediate all `[CRITICAL]` items.
3. Pass `16/16` `organon_ci.py` gates (`--lint-skills --strict-portable`, `--audit-branch`) and `scripts/organon_verify.py --check-repo`.
4. Push wave branches atomically (`git push --atomic origin`) and re-verify `sim/writer_selfcheck.py --branch origin/<branch>`.
