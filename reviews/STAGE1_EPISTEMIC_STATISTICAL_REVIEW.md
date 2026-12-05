# Stage 1 Independent Peer Review Report — Epistemic, Statistical & Scientific Modesty Audit

> **Provenance (added 2026-12-05).** This report was written by an AI sub-agent launched by the same agent
> that built this repository, with no conversation history but with the same model family. It is not a human
> peer review and not an independent review in the usual sense. `scripts/run_opus_3stage_peer_review.sh` was
> not run (the `claude` CLI was not logged in). An outside recomputation is in
> `reviews/INDEPENDENT_VERIFICATION_2026-12-05.md`.

*Reviewer: Zero-Context Independent Critic (`Pro`, Stage 1 of 3) | Date: 2026-12-05*
*Authoritative source reference: `SocrateAI-Scientific-Oncology-Epigenetics` (`origin/main` @ `d6d3688`)*
*Initial Verdict: **`REVISE`** → **All 5 `[CRITICAL]` and 6 `[MINOR]` findings resolved before Stage 2.***

---

## Summary of Findings & Disposition

### `[CRITICAL]` Findings (All 5 Fixed Before Stage 2)
1. **Inverted Conformal Arm Attribution (`M9` vs. `M8`) & `18-2`/`19-2` (`paper/{en,fr}/sections/05_*.tex`):** Corrected `M8_JackknifePlus_Ridge` (under-covering `0.8868 < 0.90`, `W/Marg = 0.8787`) vs. `M9_JackknifePlus_Ridge_CalibAlpha` (restoring `0.9094 >= 0.90` at `W/Marg = 0.9329`, losing to `M2_CQR` `0.9263` / Winkler `0.6895 vs. 0.6300`), and scoped `> +0.04` over-coverage cleanly to spatial `D130` (`C2/C3/C4/C5`).
2. **Misdescribed `D130` `within_section_z` Collapse (`paper/{en,fr}/sections/05_*.tex`):** Separated the already platform-matched `100 um ST` `within_section_z` expression-scaling collapse (`p = 0.0020 -> 0.499`, `12` sections) cleanly from the mixed-platform 16-section test (`9.999e-5 -> 0.0204`) and underpowered same-organ ST-vs-Visium check (`p = 0.600` / `0.400`).
3. **Wrong `F2_context_only` Complement Range (`10–14/24` → `7–14/24`):** Updated to `7–14/24` across `D120 (10/24)`, `D124 (14/24, worst -8.1167)`, `D128 (7/24, worst -1.0697)`, and `D132 (11/24, mean_delta = -0.2031, worst -3.4798)` while scoping `-2.4942` explicitly to `D120`.
4. **Cross-Package `D116` (`4.12e-4`) vs. `D120` (`1.000`) Conflation:** Disentangled `D116` (autophagy `CDH1`, naive `4.12e-4` -> exact `3!=6` `p = 2/6 = 0.3333`) from `D120` (hypoxia/glycolysis `CDH1`/`CD8A`, naive `0.8409`/`0.3406` -> exact `3!=6` `p = 1.0000`/`0.6667` against irreducible floor `2/6 = 0.3333`) across `paper/05`, `protocol/EPISTEMIC_DEFECT_TAXONOMY.md`, `orgabench/README.md`, and `.agents/skills/`.
5. **Round 18 & Round 19 Exactness (`M10`, `D132` mean vs wins, `D130` over-cover):** Published `M10`'s complete within-distribution metrics (`cov 0.9149`, `W/Marg 0.9176` vs `M2 0.8835`, Winkler `0.5796 vs 0.6055`, `q_BH = 0.0410`) AND out-of-lineage null (`Winkler 0.6345 vs 0.6300`, `q_BH = 1.0`); added `D132` `mean_delta = -0.2031` beside `13/24` wins (`19-3`); labeled ALL `D130` arms `> 0.94` (`C2/C3/C4/C5`) as `over-cover` (`19-2`).

### `[MINOR]` Findings (All 6 Fixed Before Stage 2)
1. Moved `13-19` excluded-compound audits out of Case Study B (`D123/D127/D131`) to their true packages (`D119/D120/D124/D128/D132`).
2. Added exact `GP-UCB` vs. `CQR-UCB` numbers (`Recall@50 = 0.2874 vs. 0.2314`, `AUC Regret = 0.2484 vs. 0.2936`, `q_BH = 0.0967`, `194/500` `ConvergenceWarning`s).
3. Explicitly named `NQO1` (`Stomach #1 112.8`, `Esophagus_Mucosa #2 79.8`, `Thyroid #3 67.0` TPM) in Case Study D prose and Table row D.
4. Aligned Case Study A Table row effective sample terminology to `6 patients` (`GSE144239`) vs `8 donors` (`D122` `Zenodo 4751624`).
5. Explicitly labeled the `12` pre-push Goldfish criticals as `"writer/Goldfish-logged"` and synced `.agents/skills/closed-loop-peer-review/` metadata to `19 rounds / 133 packages` (`REV-19`, zero `"breakthrough"` wording).
6. Added `D122` `S2_Spatial_Laplacian_Smooth_LogReg` (`0.5014` pooled vs `S4 0.4929`) to `orgabench/tracks/TRACK_CATALOG.md`.

### `[VERIFIED]` Exact Source Checks (`d6d3688`)
All core program scale numbers (`133` packages, `19` rounds, `44` Lean modules, `690` theorems/lemmas, `197` defs, `3/3` independent `v4.34.1` compilations `D125/D129/D133`, `fig2` round counts, `GTEx v8` 52 native + 2 cultured ranks/TPMs, `D123/D127/D131` exact `0.000000` parity, and zero clinical claims) verified exact.
