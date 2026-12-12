# Organon Biosymbolicum

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24869092.svg)](https://doi.org/10.5281/zenodo.24869092)

**An Open Neuro-Symbolic Protocol, Anti-Leakage Benchmark (`OrgaBench`), Spatial Geometry Stack (`OrgaCell`), and Mathlib-Style Lean 4 Formalization Framework for Computational Biology**

*Un protocole neuro-symbolique ouvert, un benchmark anti-fuites (`OrgaBench`), une pile géométrique spatiale (`OrgaCell`) et un standard de formalisation Lean 4 de type Mathlib pour la biologie computationnelle*

> **Method First — Modesty on Results / La méthode prime sur les résultats :**
> Organon Biosymbolicum is primarily a **scientific method, verification protocol, and open-source infrastructure** designed to eliminate silent data leakage, weak baselines, overclaimed theorems, and unreproducible AI pipelines in computational biology. All empirical biological analyses reported here (multi-omics calibration, spatial transcriptomics transfer, redox/selenocysteine hypotheses) are presented **with strict scientific modesty as illustrative demonstrations of the protocol and open laboratory hypotheses — never as final discoveries, clinical findings, or medical/dosing advice.**


> **How this repository was made / Comment ce dépôt a été produit.** Text, code, figures and the reports in `reviews/` were written by AI agents (language models). The three stage reports are AI sub-agent reviews, not human peer review; an outside AI recomputation of the counts is in `reviews/INDEPENDENT_VERIFICATION_2026-12-05.md`. Version 1.1.0 was reviewed in detail and approved for publication by the author and human owner, Xavier Callens, on 2026-12-06 (version 1.0.1 on 2026-12-05). That is a human review by the author; it is not peer review. / Le texte, le code, les figures et les rapports de `reviews/` ont été écrits par des agents d'IA ; la version 1.1.0 a été relue en détail et approuvée pour publication par son auteur et responsable humain, Xavier Callens, le 2026-12-06 (version 1.0.1 le 2026-12-05) ; c'est une relecture humaine par l'auteur, non une évaluation par les pairs.
>
> **Licence.** Code: MIT (`LICENSE`). Text, papers, figures and protocol documents: CC BY 4.0 (`LICENSE-TEXT.md`).

## Proposed addendum, December 2026 / Additif proposé, décembre 2026

[`protocol/ORGANON_PROTOCOL_ADDENDUM_2026-12.md`](protocol/ORGANON_PROTOCOL_ADDENDUM_2026-12.md): ten rules for experiments on generative foundation models and dynamic simulations (frozen bench slots, three mandatory comparisons, seen/unseen ledger, power before GPU hours, one run and one analysis, validation-gated use of a weak prior, the null of the tested statistic, data capture), each tied to a defect that occurred, with a domain-neutral tool [`scripts/similarity_probe.py`](scripts/similarity_probe.py) (`--selftest`). Not part of release 1.1.0; written by a language model, not reviewed by a human. / Dix règles pour les expériences sur modèles de fondation génératifs et les simulations dynamiques, chacune rattachée à un défaut observé, avec un outil générique. Hors version 1.1.0.

---

## What is new in 1.1.0 / Nouveautés de la version 1.1.0

Author and human owner: **Xavier Callens** (Socrate AI Lab). / Auteur et responsable humain : **Xavier Callens**.

- **Position and lineage** (paper §2): the author's neuro-symbolic position, the earlier work the method grew from (Elenchus, the audit of the OpenAI Navier–Stokes/Euler Lean proofs, the LeanMaster string-theory formalization, the citizen-AI manifesto), and the ideas borrowed from Google's Elephant–Goldfish Model, from Stockfish and from ordinary machine-learning practice.
- **What Lean buys** (paper §6): four benefits, each with a theorem shipped in `lean/OrganonBio/`, and what Lean does not certify.
- **Organon Scholia** (paper §6.2, `lean/scholia/`, `lean/scripts/scholia_check.py`): a human-readable record for each theorem (plain statement, narrative, what it does not say, who proved it, who compiled it, references, worked example, dependencies), checked by machine, and a theorem graph `lean/scholia/leangraph.json`. Three of 40 theorems have one so far.
- **Nulls and directions** (paper §8): how a null result is read (as in astrophysics), three widely held ideas the registered tests did not support, what the same procedure confirmed, and **ten** falsifiable research directions, each in four parts (found, what the Lean kernel checks, next test, do not conclude). Their numbers are in `paper/data/directions_evidence.psv` (21 rows: source file, line, SHA-256, commit, quote) and their decision arithmetic is checked by `lean/OrganonBio/DirectionEvidence.lean` (37 theorems on the three standard axioms; the kernel checks the comparison, not that the printed number is right).
- **Figures 1 and 2 redrawn** at printed size, one page each.
- **Article structure**: summary paragraph, introduction, Results, Discussion, Methods, data and code availability, acknowledgements, author contributions, Extended Data.
- **Three new figures** (`paper/figures/make_fig345.py`, data in `fig3_intervals.csv` and `fig4_ranks.csv`): registered results as intervals against their bars; the evidence chain from a logged number to a sentence; the random-gene-set null and the planted-defect design. **Two Extended Data tables** generated from `paper/data/directions_evidence.psv`.
- **A dedication** by the author to his family, in the Acknowledgements and in `lean/OrganonBio/Dedication.lean` (3 elementary theorems; the shipped modules now hold 80 theorems).

---

## Core Architecture / Architecture Centrale

1. **The Closed Adversarial Scientific Loop (`protocol/`, `agents/`, `.agents/skills/`):**
   - **Elephant Builder** (full-context engineering & reproducible code generation) → **Zero-Context Goldfish Critic** (4-lens adversarial audit without conversation history) → **Independent Recomputational Reviewer** (Rule `14-2`: recompute every number from source *before* writing a single instruction) → **Human Owner Gate** (all architecture, thresholds, and policy verdicts remain human-owned).
   - Empirically tested across **133 research packages (`D01`–`D133`)** and **19 numbered review rounds (`REV-01`–`REV-19`)**, with no written defect reappearing in rounds `REV-15`, `REV-18` and `REV-19` (it did reappear in `REV-17`). The writer reports that its zero-context critic caught 12 critical defects before push in Waves 35–36; those critic logs are not in the source repository, so that figure is a writer report, not a verified count.
2. **`OrgaBench` (`orgabench/`):**
   - Anti-leakage multi-omics and conformal uncertainty benchmark specification (`CCLE`, `METABRIC`, `CPTAC-LUAD/PAAD`, `GTEx v8` 52 native organs vs 2 cultured lines) with executable reference invariants (`orgabench/invariants.py`), mandatory context-only baselines (`F2_context_only`), exact exchangeability-unit permutation tests (`C!`), and honest conformal informativeness (`width_to_marginal_ratio`, Winkler score, Kish `ESS`, floor-saturation & infinite-interval audits).
3. **`OrgaCell` (`orgacell/`):**
   - Multi-scale spatial transcriptomics geometry stack on **real public human tissue data** (`Zenodo 4751624` HER2+ breast cancer 8 donors, `Zenodo 18306028` liver metastasis 10x Visium, `NCBI GEO GSE144239` cutaneous SCC Visium/ST), combining spatial kNN Laplacians, restriction-map Dirichlet energy, persistent homology (`GUDHI`), warm-start Fused Gromov–Wasserstein optimal transport (`POT`), and platform-matched confounding controls.
4. **Lean 4 Mathlib-Style Formalization Standard (`lean/`):**
   - Composable Lean 4 library lineage (**44 modules, 690 public theorems & lemmas, 197 public definitions**), enforcing statement-level Mathlib4 search before proving, uniform `0.40` top-3 dual-column (statement + proof-skeleton) similarity audits, explicit `shared proof pattern` classification (`19-1`), strict `Finset`/`ℝ` naming honesty (`17-1`, `18-4`), zero `sorry`/`admit`/`norm_num`, and `v4.34.1`/`v4.36.0` cross-version compatibility (last 4 modules `D121`, `D125`, `D129`, `D133` independently compiled `20/20` clean on pinned `v4.34.1`).

---

## Bilingual Proposal Whitepapers (Modular LaTeX + Compiled PDFs)

| Language | Modular LaTeX Root | Compiled PDF |
|---|---|---|
| **English** | [`paper/en/main_en.tex`](paper/en/main_en.tex) (`6` modular sections in `paper/en/sections/`) | [`paper/en/organon_biosymbolicum_proposal_en.pdf`](paper/en/organon_biosymbolicum_proposal_en.pdf) |
| **Français** | [`paper/fr/main_fr.tex`](paper/fr/main_fr.tex) (`6` modular sections in `paper/fr/sections/`) | [`paper/fr/organon_biosymbolicum_proposal_fr.pdf`](paper/fr/organon_biosymbolicum_proposal_fr.pdf) |

---

## Quickstart — Reproduce & Verify Locally

```bash
# 1. Clone the repository
git clone https://github.com/xaviercallens/SocrateAI-Scientific-OrganonBiosymbolicum.git
cd SocrateAI-Scientific-OrganonBiosymbolicum

# 2. Run the unified zero-network verification suite (Python 3.11+)
python3 -B -P scripts/organon_verify.py --check-repo

# 3. Run OrgaBench & OrgaCell reference invariant selftests
python3 -B -P orgabench/invariants.py --selftest
python3 -B -P orgacell/spatial_pipeline_spec.py --selftest

# 4. Lint all 5 portable Antigravity/Claude/Codex skills
python3 -B -P .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py \
  --lint-skills .agents/skills --strict-portable

# 5. Optional: run the three model-based review passes (requires `claude /login`; not human peer review)
bash scripts/run_opus_3stage_peer_review.sh
```

---

## How to Contribute (4 Open Scientific Tracks)

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`lean/MATHLIB_CONTRIBUTION_GUIDE.md`](lean/MATHLIB_CONTRIBUTION_GUIDE.md):
- **Track 1 — `OrgaBench` Empirical & Calibration Audits:** Leak-free cross-cohort / pharmacogenomic benchmarks with negative controls, context-only baselines, and exact exchangeability-unit permutations.
- **Track 2 — `OrgaCell` Spatial Geometry & Optimal Transport:** Real public spatial transcriptomics pipelines with donor/patient holdouts and platform-confounding controls.
- **Track 3 — `OrganonBio` Lean 4 Formalization (Mathlib-Style):** Composable, zero-`sorry`, zero-overclaim Lean 4 modules with upstream-ready Mathlib4 hygiene and dual-environment verification.
- **Track 4 — Review & Tooling:** Zero-context Goldfish critiques, recomputational verification scripts, and new defect-taxonomy regression evals.

---

## Governance, Ethics & Scope

See [`GOVERNANCE_AND_POLICY.md`](GOVERNANCE_AND_POLICY.md). **Strict Research-Only Boundary:** exploratory methodology, formal mathematics, and hypothesis generation only. No clinical claims, no treatment recommendations, no dosing statements, no personal medical risk estimates, no NHANES data, and zero personal identifiers or host paths in any committed artifact.
