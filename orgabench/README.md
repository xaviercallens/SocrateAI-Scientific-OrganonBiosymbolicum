# OrgaBench — Open Anti-Leakage Benchmark Specification & Reference Invariants (v2.2)

> **Method First — Modesty on Results:** OrgaBench is an **open benchmark contract and executable invariant library** designed to prevent silent data leakage, weak-baseline inflation, and uninformative uncertainty intervals in computational biology. All biological case studies summarized in [`tracks/TRACK_CATALOG.md`](tracks/TRACK_CATALOG.md) are **strictly non-clinical illustrative demonstrations** showing how models behave — and where they fail — under real cohort shifts and negative controls.

---

## 1. Why OrgaBench Exists

Standard ML benchmarks in computational biology routinely suffer from five silent artifacts observed across `REV-01`–`REV-19`:
1. **Per-Sample Target–Feature Coupling (`11-5`):** Jointly z-scoring target `y` with features `X` inside each patient/sample induces spurious label-shuffled correlation (`|ρ| = 0.57` in `D112`).
2. **Unreported Context-Only Baselines (`13-14`, `15-2`):** Small immune/stromal context blocks (`F2_context_only`, e.g., `PTPRC+CD68`) frequently match or outperform complex multi-gene models on real cohorts (`14/24` cells in `D124`, `7/24` in `D128`, `11/24` in `D132`).
3. **Anti-Conservative Exchangeability Units (`13-16`, `18-3`):** Treating `24` cells from `3` cohorts or `6` cells from `2` tissue sections as independent inflates significance by orders of magnitude (e.g., `D116` cell-level `p = 4.12e-4` vs exact `3! = 6` cohort floor `2/6 = 0.3333`; `D120` naive `0.8409`/`0.3406` vs exact cohort `p = 1.0000`/`0.6667`, making `α = 0.05` unreachable with `C = 3` cohorts).
4. **Conformal Efficiency Illusions (`13-15`, `18-1`, `18-2`, `19-2`):** Reporting narrow intervals that under-cover (`0.8868` vs `0.90` in `D127`), unclipped weighted intervals that over-cover (`0.9982` in `D130`), or intervals wider than the no-model marginal (`width_to_marginal_ratio >= 0.90`).
5. **Silent Moving Comparators (`13-1`):** Extending a benchmark without verifying exact byte-level parity (`max |Δ| == 0.000000`) against the predecessor's shared arms.

---

## 2. Contents

- [`BENCHMARK_SPEC.json`](BENCHMARK_SPEC.json): Machine-readable OrgaBench v2.2 contract (anti-leakage invariants, mandatory baselines, efficiency thresholds, exchangeability rules, and disclosure flags).
- [`tracks/TRACK_CATALOG.md`](tracks/TRACK_CATALOG.md): Complete specification of all 5 OrgaBench tracks (`CCLE`, `METABRIC/CPTAC/GTEx v8`, `SynthGraphBench`, `Lean 4 44-module invariants`, and `Real Human Spatial Transcriptomics`), including negative controls and documented failures.
- [`invariants.py`](invariants.py): Zero-dependency, zero-network executable Python reference module implementing all five core anti-leakage, conformal efficiency, exact cohort permutation, Kish ESS / floor-saturation, and context-baseline contrast invariants.

---

## 3. Quick Verification

```bash
python3 -B -P orgabench/invariants.py --selftest
```

Expected output: `ORGABENCH_INVARIANTS_SELFTEST: PASS (8/8 checks verified)`.
