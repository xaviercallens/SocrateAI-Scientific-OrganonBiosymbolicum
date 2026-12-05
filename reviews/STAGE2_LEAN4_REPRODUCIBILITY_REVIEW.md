# Stage 2 Independent Peer Review Report — Lean 4 Mathlib-Style Architecture, Executable Code & Reproducibility Audit

> **Provenance (added 2026-12-05).** This report was written by an AI sub-agent launched by the same agent
> that built this repository, with no conversation history but with the same model family. It is not a human
> peer review and not an independent review in the usual sense. `scripts/run_opus_3stage_peer_review.sh` was
> not run (the `claude` CLI was not logged in). An outside recomputation is in
> `reviews/INDEPENDENT_VERIFICATION_2026-12-05.md`.

- **Target Repository:** `<repo-root>` (`SocrateAI-Scientific-OrganonBiosymbolicum`)
- **Stage:** Stage 2 of 3 (Lean 4 Mathlib-Style Architecture, `OrgaBench`, `OrgaCell`, CI/CD, Skills & Reproducibility)
- **Reviewer:** Zero-Context Independent Adversarial Critic (`pro`, isolated from builder history)
- **Initial Verdict:** `STAGE_VERDICT: REVISE` (5 `[CRITICAL]`, 5 `[MINOR]`)
- **Disposition:** All 5 `[CRITICAL]` and 5 `[MINOR]` findings resolved before Stage 3 (see Resolution Log at bottom).

---

## [CRITICAL]

1. **Mathematical contradiction in `exact_cohort_permutation`: `p_two_sided < attainable_floor_two_sided` and false `alpha_005_unreachable` (`orgabench/invariants.py:146-191,334-343`)**
   - `exact_cohort_permutation` evaluated an unranked dot product `T(pi) = sum(a * b)` centered at `mean_stat` while hardcoding `attainable_floor_two_sided = min(1.0, 2.0 / n_perms)`.
   - On skewed `cohort_ns` (`[1900, 110, 140]` vs `[0.25, -0.10, -0.05]`), the unranked dot product is asymmetric, producing `p_two_sided = 1/6 = 0.1667 < attainable_floor_two_sided = 2/6 = 0.3333`; at `C = 4`, skewed inputs returned `p_two_sided = 0.0417 < 0.05` alongside `alpha_005_unreachable = True`.
   - **Required fix:** Use exact Spearman rank correlation (matching `ml-statistical-invariants.md`) and compute the exact attainable two-sided floor directly from `perm_stats`, asserting `p_two_sided >= attainable_floor_two_sided` in `--selftest`.

2. **Spec divergence & silent `NaN`/`inf` handling in `conformal_efficiency_metrics` and `kish_ess_and_floor_saturation` (`orgabench/invariants.py:118-121,208-219`)**
   - `y_span` used test-set extrema instead of training `q99 - q01` (`flat_band`), and missing `math.isfinite` validation allowed silent `NaN`/`inf` corruption in Winkler score, `width_to_marginal_ratio`, and `kish_ess`.
   - **Required fix:** Compute `flat_band` from `q99 - q01` on `y_train` (or explicit finite reference span), reject non-finite inputs and `marginal_width <= 0`, and cover edge cases in `--selftest`.

3. **Broken `organon_ci.py --run-evals` / `--audit-branch` commands & non-portable / stale skill references (`.agents/skills/`)**
   - `organon_ci.py --run-evals` failed `1/6` inside the protocol repository because it unconditionally looked for companion-repo `sim/writer_selfcheck.py` and `results/ext_d*`.
   - `.agents/skills/closed-loop-peer-review/references/ROADMAP_AND_MEMORY.md` contained a user home config path (`~/.gemini/config/skills/`), external scratch paths, and stale counts (`17 rounds / 42 modules / 650 theorems / 184 defs`).
   - `.agents/skills/closed-loop-peer-review/SKILL.md` cited companion-repo paths (`program/`, `sim/`, `/tmp/wt_d<NN>`) and relative `scripts/loop_preflight.py` without full skill path or companion-repo scoping.

4. **Missing critical checks & contract mismatch in `scripts/organon_verify.py` and `.github/workflows/organon-ci.yml`**
   - `LEAN_FORBIDDEN_TOKENS` omitted `\baxiom\b`, `\bsorryAx\b`, and unqualified `\bsingle_le_sum\b`.
   - `LEAN_OVERCLAIM_NAME_RE` matched only column-0 `theorem`/`lemma`, missing attributed/indented declarations, `def`/`namespace`/H1 titles, and `17-1` terms (`rkhs`, `hilbert`, `inner_product`, `matrix`, `measure`, `conformal_prediction_interval`).
   - `check_module_registry` did not validate `1..44` uniqueness or shipped `OrganonBio/*.lean` SHA-256 checksums, and `.github/workflows/organon-ci.yml` did not include a Lean `lake build` + `#print axioms` job.

5. **Unfulfillable mandatory `lean/` contributor gates & unverified adapted-module provenance (`lean/`)**
   - `lean/MATHLIB_CONTRIBUTION_GUIDE.md` mandated a `D101` definitions diff and `13-13` top-3 `0.40` similarity audit without shipping a similarity audit script or naming the upstream repository URL for the `42` prior `SocrateAI/*.lean` modules.
   - Missing root `.gitignore` for `lean/.lake/` and `lean/lake-manifest.json`, and missing post-adaptation SHA-256 + `v4.34.1` `#print axioms` provenance ledger for `OrganonBio/*.lean`.

---

## [MINOR]

1. **Mathlib4 upstreaming readiness gaps in `lean/OrganonBio/*.lean`:** Monolithic `import Mathlib` contradicted minimal-imports claims; unused `h1mα_ne` and unused `hα0 : 0 < α` hypotheses in `FiniteWeightedConformalShift.lean`; minor `open` style mismatch across the two files.
2. **`orgacell/spatial_pipeline_spec.py` input-validation edge cases:** Missing square-matrix row length check in `normalized_laplacian_smoothing`, missing vertex bounds and `math.isfinite` checks in `edge_restriction_dirichlet_energy` and `build_spatial_knn_graph`, and possible `math.exp` underflow to `0.0`.
3. **`scripts/run_opus_3stage_peer_review.sh` execution, scoping, and exit-code issues:** `--permission-mode plan` blocked verification commands, Stage 2 prompt omitted `orgabench/`/`orgacell/`/custom `axiom`, verdict tokens diverged from `STAGE_VERDICT`, and script ignored `REVISE` verdicts.
4. **Verifier, linter & agent-doc polish:** Remove personal-handle string literal in `scripts/organon_verify.py`, add `.svg` scan and fuller `BENCHMARK_SPEC.json` schema check; fix `repr(branch)`, `PYTHONHASHSEED=0`, and `../` link checking in `organon_ci.py`; fix redundant `"is a"` / missing `axiom` / `private noncomputable def` in `loop_preflight.py`; deduplicate CI steps; clarify companion-repo paths in `agents/*.md`.
5. **Cross-doc `19-1` classification alignment:** `paper/{en,fr}/sections/04_*.tex` listed `shared proof pattern` as a 4th classification instead of a mandatory column alongside the 3-way classification (`same statement restated`, `corollary`, `genuinely different`).

---

## [VERIFIED]

- All 6 Python `--selftest` / lint / repo verification commands passed under `PYTHONHASHSEED=0` (`python3 -B -P`), and `bash -n scripts/run_opus_3stage_peer_review.sh` passed.
- `lean/MODULE_REGISTRY.psv` totals verified exact (`44` modules, `690` public theorems/lemmas, `197` public definitions, `1..44` unique indices and valid 64-hex SHA-256s).
- Both `lean/OrganonBio/*.lean` modules verified `0` `sorry`/`admit`/`norm_num`/`private`/`single_le_sum`/custom `axiom` and compliant with Rule `17-1`/`18-4` finite-sum scope statements.
- All relative markdown links resolved with zero broken links.

---

## Resolution Log (Applied Immediately After Stage 2)

- **Critical #1 (`orgabench/invariants.py`):** Replaced unranked dot product with exact Spearman rank correlation (average-rank tie handling), computed `attainable_floor_two_sided` directly from exact permutation distribution `perm_stats`, enforced `p_two_sided >= attainable_floor_two_sided` and exact `alpha_005_unreachable = (attainable_floor_two_sided > 0.05)`, and added `C=3` + `C=4` assertions in `--selftest`.
- **Critical #2 (`orgabench/invariants.py`):** Computed `flat_band` from `q99 - q01` on `y_train` (`flat_band_source="y_train_q99_q01"` when supplied, explicit fallback label otherwise), added strict `math.isfinite` guards across all numerical functions, rejected `marginal_width <= 0`, and added `NaN`/`inf`/zero-marginal failure tests in `--selftest`.
- **Critical #3 (`.agents/skills/`):** Made `organon_ci.py --run-evals` repository-aware (6/6 PASS on protocol repo; 6/6 historical `REV-05..REV-17` evals on companion oncology repo), fixed `repr(branch)`, `PYTHONHASHSEED=0`, `../` relative links, `loop_preflight.py` checks, `ROADMAP_AND_MEMORY.md` paths/counts, and `closed-loop-peer-review/SKILL.md` companion-repo scoping.
- **Critical #4 (`scripts/organon_verify.py` & `.github/workflows/organon-ci.yml`):** Added `\baxiom\b`, `\bsorryAx\b`, and `\bsingle_le_sum\b` to forbidden Lean tokens; upgraded `LEAN_OVERCLAIM_NAME_RE` to cover indented/attributed declarations, `def`/`structure`/`abbrev`/`namespace`/H1 titles, and all `17-1` overclaim terms; added `MODULE_REGISTRY.psv` `1..44` sequence/uniqueness checks + `ORGANONBIO_CHECKSUMS.psv` SHA-256 verification + `.svg` scan + fuller `BENCHMARK_SPEC.json` schema checks + removed personal handle literal; deduplicated CI steps and added a real `lean-check` job in `.github/workflows/organon-ci.yml`.
- **Critical #5 (`lean/` & `.gitignore`):** Shipped executable `lean/scripts/lean_similarity_audit.py` (with `--selftest`, `D101` defs diff, `13-13` top-3 `0.40` statement/proof-skeleton Jaccard, `19-1` `shared proof pattern` column, and optional `--upstream-dir`), documented upstream repository URL for the `42` prior `SocrateAI/*.lean` modules, added root `.gitignore`, and recorded verified `v4.34.1` compilation + `#print axioms` (`20/20` clean) checksums in `lean/ORGANONBIO_CHECKSUMS.psv`.
- **Minor #1–#5:** Refactored both `lean/OrganonBio/*.lean` files to targeted Mathlib imports (removing `import Mathlib`), removed unused `h1mα_ne` / `hα0` bindings, recompiled & verified `20/20` clean axioms on `v4.34.1`; hardened `orgacell/spatial_pipeline_spec.py` validation & underflow floor; hardened `scripts/run_opus_3stage_peer_review.sh` (`STAGE_VERDICT`, fail-fast exit codes, full Stage 2 scope); clarified companion-repo paths in `agents/*.md`; aligned `19-1` column wording in `paper/{en,fr}/sections/04_*.tex`.
