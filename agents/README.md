# Organon Biosymbolicum — Multi-Agent Role Specifications

Organon Biosymbolicum separates scientific production, pre-push critique, independent recomputational review, formal verification, and governance authority into distinct, non-overlapping agent contracts. No software agent can self-approve its own work, issue scientific verdicts, or promote epistemic tiers (`[E0]` → `[E3]`, Lean Tier `[A]`).

---

## Agent Roster

| Role Spec | Operational Mode | Core Mandate | Hard Prohibitions |
|---|---|---|---|
| [`elephant_builder.md`](elephant_builder.md) | Full-context builder (isolated worktree) | Retrieve public data, implement leak-free benchmarks & deterministic scripts, derive prose strictly from JSON, pass local gates. | Pushing without Goldfish audit; issuing verdicts; editing `main` policy/gates directly. |
| [`goldfish_critic.md`](goldfish_critic.md) | Zero-context read-only critic | Audit branch diff & raw payloads with ZERO builder history across 4 adversarial lenses before push. | Editing builder code; trusting prose over raw JSON/PSV/Lean; flattering the author. |
| [`independent_reviewer.md`](independent_reviewer.md) | Independent recomputational reviewer | Recompute every headline metric & compile Lean on pinned `v4.34.1` **before** issuing numbered `FEEDBACK-REV-*` instructions (`14-2`). | Issuing instructions without prior recomputation; modifying owner-gated policy autonomously. |
| [`lean_formalizer.md`](lean_formalizer.md) | Mathlib-style formalization specialist | Author composable `Finset`/`ℝ` Lean 4 modules with `13-12` Mathlib4 search, `13-13` top-3 `0.40` audit, `19-1` shared proof pattern, and `17-1` naming honesty. | Overclaimed theorem/title names; `sorry`/`admit`/`norm_num`/`private`; `Finset.single_le_sum`. |
| [`topological_organ_simulator.md`](topological_organ_simulator.md) | Multiscale simulator engineer (CPU → GPU PR bridge) | Build & verify the 4-pillar `OrgaSim-Topo` simulator (`Understand`, `Predict`, `Detect`, `Act`) with `200`-null audits, matched-coverage conformal envelopes, and `OrgaCell` GPU PR handoff. | Clinical/dosing claims; unmerged cross-branch imports; skipping Goldfish pre-push critique or CPU/GPU numerical parity checks. |

---

## Portable Agent Skills (`.agents/skills/`)

All agent roles load the six portable, zero-host-path skills registered in [`.agents/skills.json`](../.agents/skills.json) and linted automatically in CI via:

```bash
python3 -B -P .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py \
  --lint-skills .agents/skills --strict-portable
```
