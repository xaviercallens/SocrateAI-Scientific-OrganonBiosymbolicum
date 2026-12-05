# Stage 3 Independent Peer Review Report — Bilingual EN/FR Publication Gate, PDF Integrity & Contributor Readiness

> **Provenance (added 2026-12-05).** This report was written by an AI sub-agent launched by the same agent
> that built this repository, with no conversation history but with the same model family. It is not a human
> peer review and not an independent review in the usual sense. `scripts/run_opus_3stage_peer_review.sh` was
> not run (the `claude` CLI was not logged in). An outside recomputation is in
> `reviews/INDEPENDENT_VERIFICATION_2026-12-05.md`.

- **Target Repository:** `<repo-root>` (`SocrateAI-Scientific-OrganonBiosymbolicum`)
- **Stage:** Stage 3 of 3 (Bilingual EN/FR Publication Gate, Compiled PDF Parity & Contributor-Protocol Readiness)
- **Reviewer:** Zero-Context Independent Adversarial Critic (`pro`, isolated from builder history)
- **Initial Verdict:** `STAGE_VERDICT: REVISE` (1 `[CRITICAL]`, 5 `[MINOR]`)
- **Disposition:** The 1 `[CRITICAL]` and all addressable `[MINOR]` findings resolved before initial GitHub publication (see Resolution Log at bottom).

---

## [CRITICAL]

1. **Internal Factual & Numerical Contradiction in Shipped Skill Reference (`.agents/skills/closed-loop-peer-review/references/ROADMAP_AND_MEMORY.md:14,21,24`)**
   - `ROADMAP_AND_MEMORY.md` contained stale/incorrect spatial cohort labels (`breast, prostate, lung`), an unsupported figure (`Macro-F1 = 0.278`), and an incorrect `D130` over-coverage range (`0.9803–0.9982`), contradicting `README.md`, `orgabench/BENCHMARK_SPEC.json`, `orgabench/tracks/TRACK_CATALOG.md`, `orgacell/README.md`, and both EN & FR whitepapers (`HER2+ breast Zenodo 4751624`, `liver metastasis Zenodo 18306028`, `cutaneous SCC NCBI GEO GSE144239`; `D130` `within_section_z` collapse `Δ = +0.0401 -> -0.0010, p = 0.498990`; `C2/C3/C4/C5` over-coverage `0.9417`, `0.9510`, `0.9530`, `0.9982`).

---

## [MINOR]

1. **Outdated `--selftest` count in READMEs:** `orgabench/README.md` and `orgacell/README.md` listed `6/6 checks verified` after Stage 2 expanded both selftests to `8/8 checks verified`.
2. **Figure 1 EN identifier shorthand:** `paper/figures/fig1_organon_architecture_en.png` abbreviated `features_only_within_sample_z` as `features_only_z` (cosmetic shortening in the architecture box; canonical full name appears across both whitepapers, `invariants.py`, and `BENCHMARK_SPEC.json`).
3. **French PDF pagination & running header spill (`paper/fr/main_fr.tex:166`):** Omitting `\clearpage` before `\tableofcontents` (present in `paper/en/main_en.tex:166`) pushed Section 1's scope box onto Page 3 under Section 2's header and left 3 references on Page 16.
4. **GTEx tissue label precision in FR (`paper/fr/sections/05_resultats_illustratifs_modestie.tex:42`):** Wrote `Œsophage #2` without specifying `Esophagus_Mucosa` (matching EN `05:42`).
5. **Protocol schema & legacy skill metadata alignment (`protocol/REVIEW_LOOP_SCHEMA.md:67`, `.agents/skills/lean4-formal-hygiene/SKILL.md`):** Update `REVIEW_LOOP_SCHEMA.md` from `--permission-mode plan` to `--allowedTools` and update `lean4-formal-hygiene/SKILL.md` to `44` modules (`D17–D133`), `17-1`-honest example domain names, and Rule `19-1` (`shared proof pattern` column).

---

## [VERIFIED]

- **Bilingual EN vs FR Exact Numerical & Conceptual Parity (`paper/en/` vs `paper/fr/` & `CITATION.cff`):** 100% parity verified across all 6 modular sections (`01`–`06`), all `16` citations, all tables/figures/equations, rules `13-1`–`19-4`, and every canonical number (`133` packages, `19` rounds, `44` Lean modules / `690` theorems / `197` definitions, `D125`/`D129`/`D133` `20/20` clean on `v4.34.1`, `12` writer/Goldfish-logged criticals, `M8 -> M9 vs M2`, `M10` within-dist + OOL null, `GP-UCB` vs `CQR-UCB`, `F2_context_only` `7–14/24` + `D132` negative mean `-0.2031`, `D116` vs `D120` exact permutation, `D130` `100um ST` `within_section_z` collapse & `C2/C3/C4/C5` over-cover, `D132` `PSTK` RNA-only + `NQO1` + `GTEx v8` `52` native vs `2` cultured, and `19-1` mandatory column + 3-way classification).
- **Compiled PDFs (`PyMuPDF`):** `0` `"??"`, `0` `"[?]"`, `0` margin overfulls `> 5pt`, `100%` internal PDF links valid (`79/79` EN, `81/81` FR), `16/16` references cited, `0` host paths / emails / secrets / clinical or dosing claims.
- **Executable Verification & Links:** `ORGANON_VERIFY: PASS (errors=0)`, `SKILLS_LINT: PASS (5/5)`, `EVALS: PASS (6/6)`, `37/37` relative Markdown links resolved, `lean/MODULE_REGISTRY.psv` & `lean/ORGANONBIO_CHECKSUMS.psv` SHA-256 verified, `bash -n scripts/run_opus_3stage_peer_review.sh` exit `0`.

---

## Resolution Log (Applied Immediately Before GitHub Push)

- **Critical #1 (`.agents/skills/closed-loop-peer-review/references/ROADMAP_AND_MEMORY.md`):** Synced lines 14, 21, and 24 to exact verified `d6d3688` cohorts (`HER2+ breast Zenodo 4751624`, `liver metastasis Zenodo 18306028`, `cutaneous SCC NCBI GEO GSE144239`), exact `D130` `100um ST` `within_section_z` FGW collapse (`Δ = +0.0401 -> -0.0010, p = 0.498990`), and exact `C2/C3/C4/C5` over-coverage (`0.9417`, `0.9510`, `0.9530`, `0.9982`).
- **Minor #1 (`orgabench/README.md`, `orgacell/README.md`):** Updated `--selftest` output documentation to `8/8 checks verified`.
- **Minor #3 & #4 (`paper/fr/main_fr.tex`, `paper/{en,fr}/sections/05_*.tex`):** Added `\clearpage` before `\tableofcontents` in `paper/fr/main_fr.tex` (aligning French PDF pagination & TOC anchors cleanly with English), added explicit `Esophagus_Mucosa` tissue label in FR Section 5.4, polished `10--12/12` typography outside `\code`, and recompiled BOTH PDFs confirming zero errors and zero overfull `\hbox`.
- **Minor #5 (`protocol/REVIEW_LOOP_SCHEMA.md`, `.agents/skills/lean4-formal-hygiene/SKILL.md`):** Synced `--allowedTools` and archived `reviews/STAGE{1,2,3}_*.md` vs `reviews/opus_stage{1,2,3}.md` paths in `REVIEW_LOOP_SCHEMA.md`; updated `lean4-formal-hygiene/SKILL.md` to `44` modules (`690` thms / `197` defs), `17-1`-honest finite-sum domain examples, and Rule `19-1` mandatory `shared proof pattern` column.
