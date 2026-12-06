# OrgaSim-Topo — CPU 4-Hour PR Loop to OrgaCell GPU PR Handoff Protocol

> **Exploratory Research Scope Only:** All workflows, simulator modules, and *in silico* perturbation tests governed by this protocol are strictly computational hypothesis-generation tools. No output constitutes a clinical, diagnostic, prognostic, therapeutic, or dosing recommendation.

---

## 1. Unifying Scientific Goal

Build a verifiable, multiscale **Topological Organ Simulator (`OrgaSim-Topo`)** spanning **Molecule → Cell → Niche → Tissue → Organ** across four falsifiable research pillars:

1. **Understand (`OrgaComplex`):** Represent healthy vs tumor tissue as a coupled two-scale combinatorial complex (molecular interactome + spatial 2-complex with exact $B_1 B_2 = 0$, $A_2$ hexatic order $|\psi_6|$, interior Riesz $s$-energy excess $\Delta E_s$, non-planar Ollivier-Ricci & Balanced Forman curvature, $O(d)$ cellular sheaf energy, and spectral IPR).
2. **Predict (Ricci-Sheaf Dynamics + Matched-Coverage Conformal):** Simulate coupled normalized discrete Ricci flow + bottleneck surgery (`Cell → Niche → Compartment`) and $O(d)$ cellular sheaf diffusion preserving heterophilic tumor–stroma boundaries, paired with matched-coverage (`24-4`) split-conformal / Mondrian / CRC uncertainty envelopes.
3. **Detect (*In Silico* Structural Regime Shifts):** Quantify early topological phase transitions (5–7 disclinations, negative Ricci bottlenecks, sheaf boundary frustration, Baptista curvature–entropy decoupling, 2-parameter signed barcodes) strictly audited against **`200` matched nulls** (`is_control = true`, rule `23-2`).
4. **Act (*In Silico* Counterfactual Perturbation Simulation):** Evaluate virtual molecular or microenvironmental boundary perturbations via counterfactual trajectory replay and fresh held-out pharmacogenomic panels (`23-3`), requiring every targeted *in silico* lever to beat matched random-target perturbation nulls (`is_control = true`).

---

## 2. Phase 1 — Active 4-Hour CPU PR Loop (Current Mode)

While local compute is CPU-only (`active_backend = "cpu_deterministic"`) and the `OrgaCell` GPU engine is under development in the parallel Claude session:

- **Cadence:** Every 4 hours (`0 */4 * * *`), execute one 4-package wave (`ext/D<NN>`..`ext/D<NN+3>`) on clean branches forked strictly from `origin/main` (never pushing directly to `main`).
- **CPU Priority Tracks:**
  - Real public spatial cohorts (`her2st`, `GSE144239` cSCC, `Zenodo 18306028` liver metastasis) and bulk/cell-line cohorts (`METABRIC`, `CPTAC-LUAD`, `CPTAC-PAAD`, `CCLE`, `GTEx v8` 52 native organs strictly separated from 2 cultured lines).
  - Exact deterministic CPU algorithms: Normalized Discrete Ricci Flow + Surgery, $O(d)$ Procrustes Cellular Sheaf (`spSheaf`), `POT` Unbalanced FGW / Unbalanced COOT, 2-parameter Möbius signed barcodes, and composable Lean 4 modules (`#48`–`#52`, pinned `v4.34.1`).
- **Mandatory Pre-Push Gates:**
  1. Read newest `origin/feedback/REV-*` round (`23-4`, `25-1`, `24-1`–`24-5`).
  2. Programmatic JSON $\leftrightarrow$ MD/PSV parity (`24-2`, every null draw stored in PSV) and anti-duplicate check (`24-1`).
  3. Zero-Context Goldfish Critic (`pro`) returns `CLEAR` on all 4 local branches before atomic push.
  4. `organon_ci.py --audit-branch` (`16/16`) and `sim/writer_selfcheck.py --branch origin/<branch>` pass.

---

## 3. Automated Readiness Probe & Phase 2 — GPU PR Handoff

At the start of **every 4-hour cycle**, run:

```bash
python3 -B -P orgacell/topological_organ_simulator.py --probe-hardware
```

and inspect `origin/main` across both repositories for the `OrgaCell` GPU milestone (`orgacell/gpu_backend.py` or merged `OrgaCell` GPU PR from the Claude session).

### Transition Trigger (`READY_FOR_GPU_PR_LOOP`)

Phase 2 activates automatically **only when ALL three conditions hold**:
1. `OrgaCell` GPU backend (`orgacell/gpu_backend.py`) is merged onto `origin/main` (never imported from an unmerged branch).
2. Local/runner CUDA GPU is verified (`cuda_available == true` via `--probe-hardware`).
3. Deterministic CPU reference tests (`--selftest`) remain `10/10 PASS` as the numerical oracle.

### Phase 2 GPU PR Deliverables (Strictly via Feature PRs)

Once triggered, each 4-hour loop shifts heavy neural-topological workloads onto GPU feature PRs (`feat/orgasim-gpu-*` / `ext/D<NN>-gpu-*`):
- **GPU Batch Ricci Flow + Surgery** across full-slide `10,000+` spot Visium / Xenium tissues with `200` GPU-batched spatial/Maslov–Sneppen nulls.
- **Equivariant $\text{SE}(2)/\text{SE}(3)$ Cellular Sheaf Neural Operators** (`O(d)` transport maps trained strictly inside outer `LODO`/`LOPO` folds with `outer_group_overlap == 0`).
- **GPU Sinkhorn Unbalanced FGW / COOT** cross-organ alignment (`CellGemma` UV $\leftrightarrow$ `OrgaGemma` IR).
- **Large-Scale *In Silico* Counterfactual Perturbation Sweeps** scored on pre-declared fresh held-out drugs/donors (`23-3`) at exact matched coverage (`24-4`).
- **Mandatory CPU/GPU Parity Assertion:** Every GPU PR must prove agreement with the CPU deterministic oracle on the `7x7` reference complex (`max_abs_diff < 1e-5` on deterministic linear operators) and pass Goldfish Critic (`pro`) + CI before opening the PR.
