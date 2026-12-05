# Contributing to Organon Biosymbolicum

Organon Biosymbolicum is an **open, method-first scientific protocol**. Contributions are evaluated on **reproducibility, epistemic honesty, anti-leakage rigor, and formal precision** — never on the sensationalism or positivity of empirical findings. Null results, failed checks, and exposed weaknesses are first-class contributions.

---

## The Four Contribution Tracks

| Track | Directory | Required Verification Before PR |
|---|---|---|
| **1. `OrgaBench` (Multi-Omics & Conformal)** | `orgabench/` or `results/ext_d<NN>_*` | `orgabench/invariants.py --selftest`, `organon_verify.py --check-repo`, zero leakage (`features_only_within_sample_z`), `F2_context_only` + complement/worst cell (`15-2`), exact exchangeability-unit permutation (`13-16`), strongest comparator first (`18-1`), coverage beside every width (`18-2`), effective sample in title (`18-3`). |
| **2. `OrgaCell` (Spatial Geometry & OT)** | `orgacell/` or `results/ext_d<NN>_*` | `orgacell/spatial_pipeline_spec.py --selftest`, strict donor/patient holdout (`outer_group_overlap == 0`), warm-start `POT FGW` (`G0 = pi_ref`) envelope audit, platform-matched confounding test, zero collided model names (`09-3`). |
| **3. `OrganonBio` Lean 4 (Mathlib-Style)** | `lean/OrganonBio/` | Follow [`lean/MATHLIB_CONTRIBUTION_GUIDE.md`](lean/MATHLIB_CONTRIBUTION_GUIDE.md): statement-level Mathlib4 grep (`13-12`), uniform `0.40` top-3 dual-column audit (`13-13`), explicit `shared proof pattern` column (`19-1`), strict `Finset`/`ℝ` naming honesty (`17-1`, `18-4`), separate theorem-vs-definition counts (`15-4`), `0` `sorry`/`admit`/`norm_num`/`private`, `v4.34.1` compilation + `20/20` clean axioms `[propext, Classical.choice, Quot.sound]`. |
| **4. Agents, Skills, Workflows & Peer Review** | `.agents/skills/`, `agents/`, `protocol/`, `scripts/` | `organon_ci.py --lint-skills .agents/skills --strict-portable` (`0` errors, `0` warnings), all `--selftest` scripts green, zero host paths or secrets, Owner Gate review. |

---

## Mandatory 5-Step Submission Workflow

1. **Sync & Read Latest Feedback:** Pull `origin/main`, inspect [`protocol/EPISTEMIC_DEFECT_TAXONOMY.md`](protocol/EPISTEMIC_DEFECT_TAXONOMY.md), and ensure your deliverable opens with a recomputable `> **Feedback read:**` line when responding to an earlier review round.
2. **Programmatic Data-Derived Prose:** Generate every numeric figure and characterising adjective (`rejects`, `straddles`, `on floor`, `over-covers`, `under-covers`, `near-marginal`, `vacuous`) directly from your serialized JSON payload and assert byte-exact equality `build_facts_markdown(reloaded_json) == saved_facts_md`.
3. **Run All Local Mechanical Gates:**
   ```bash
   python3 -B -P scripts/organon_verify.py --check-repo
   ```
4. **Run a Zero-Context Goldfish Critic Pass:** Follow [`.agents/skills/elephant-goldfish-critic/SKILL.md`](.agents/skills/elephant-goldfish-critic/SKILL.md) to audit your branch with zero conversation history across all 4 adversarial lenses. Fix every `[CRITICAL]` defect before opening a PR.
5. **Open a Clean, Atomic Pull Request:** One scoped branch, clear commit message, zero binary archives under `results/`, zero local host paths (`<home-dir>/...`, `<mount-dir>/...`), zero emails, and zero clinical or medical claims.

---

## Contesting a Reviewer Instruction

Reviewers are fallible too (Rule `14-2` was created after 4 reviewer instructions were disproved by recomputation in Round 14). To contest any review instruction:
1. Restate the instruction in one sentence.
2. Provide a deterministic, recomputable counter-measurement from committed artifacts or live public APIs.
3. State clearly what changed and what remains an Owner decision. Never argue in prose without a discriminating calculation.
