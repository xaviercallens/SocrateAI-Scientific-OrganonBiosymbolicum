---
name: closed-loop-peer-review
description: >-
  Run the 6-stage bidirectional Writer-Reviewer closed-loop methodology between
  contributing writer sessions (Antigravity / ext/D## packages) and the integrating
  review loop (Claude Code / FEEDBACK-REV-* rounds). Use before planning, authoring,
  auditing, contesting feedback on, or submitting any ext/D## or research-audit PR,
  or when improving the review loop itself.
---

# Closed-Loop Peer-Review Methodology (Writer ↔ Reviewer ↔ Owner)

Empirically distilled from **19 review rounds (`REV-2026-12-04-01` through `REV-2026-12-05-07`)**, **133 merged `ext/D` packages (`D01`–`D133`)**, and the GPU protocol track (`PR #142`). Following this loop eliminated all recurring defects by Round 15 (`REV-2026-12-05-03`: **0 regressions across 4 packages**) and produced 5 verified instances where writers corrected reviewer instructions through recomputable counter-measurements.

> **Core Principle:** Neither writer nor reviewer is infallible. Every claim, every `Feedback read:` closure, every retraction, and every reviewer instruction must rest on a **recomputable number from committed artifacts or live APIs**, never on prose intent.

---

## The 6-Stage Bidirectional Loop

> **Repository Scope Note:** The `program/`, `sim/`, and `results/ext_d<NN>_*` paths below refer to the companion empirical research-package repository (`SocrateAI-Scientific-Oncology-Epigenetics`). In the open protocol repository (`SocrateAI-Scientific-OrganonBiosymbolicum`), run `python3 -B -P scripts/organon_verify.py --check-repo` and `.agents/skills/organon-ci-eval-harness/scripts/organon_ci.py --repo . --run-evals`.

```text
[Stage 0: Sync & Read ALL Feedback]
   ├─ git fetch origin --prune && git merge --ff-only origin/main
   ├─ Read program/WRITER-INSTRUCTIONS.md + latest FEEDBACK-REV-*.md (companion repo)
   │  (check BOTH origin/main AND any unmerged origin/feedback/REV-* branches)
   └─ Run sim/writer_selfcheck.py --selftest (companion repo) AND
      .agents/skills/closed-loop-peer-review/scripts/loop_preflight.py --inventory

[Stage 1: Design Against the 8-Family Defect Taxonomy]
   ├─ Consult references/lessons-learned-rev01-to-rev16.md
   ├─ Fix predecessor benchmark data before adding models (max |Δ| = 0.000000)
   ├─ Separate falsifiable empirical checks (Part B1) from algebraic/SMT specs (Part B2)
   ├─ Verify exchangeability units, minimum attainable p-floors, & scaling isolation
   └─ Grep origin/main before naming ANY model/arm/dataset to avoid name collisions

[Stage 2: 100% Programmatic Generation & Data-Derived Prose]
   ├─ Deterministic execution: PYTHONHASHSEED=0, explicit tie-break sort keys, fixed seeds
   ├─ Interpolate EVERY number AND EVERY characterising word ("rejects", "straddles",
   │  "on floor", "vacuous", "near-marginal", "underpowered") via JSON-driven branches
   ├─ Assert build_facts_markdown(json.loads(saved_json)) == saved_facts_md byte-for-byte
   └─ Assert ZERO unread diagnostic flags exist in JSON (every negative diagnostic in prose!)

[Stage 3: Accountable Feedback Closure & Evidence-Based Contesting]
   ├─ Open *_facts.md with:
   │    not human-checked
   │    Writer: <Tool / Model> | Date: YYYY-MM-DD
   │    > **Feedback read:** REV-... — changed: <recomputable numbers>; not changed: <1-sentence restatement + reason>
   ├─ List ONLY files existing on origin/main under `## Files opened`
   │  (mention unmerged feedback branches in prose only)
   └─ To contest a reviewer instruction: compute the discriminating counter-measurement
      reproducibly from origin/main (never argue in prose alone)

[Stage 4: Mandatory 4-Gate Pre-Push & Post-Push Verification (Companion Repo)]
   ├─ Work ONLY in an isolated git worktree (`git worktree add`); NEVER commit to main
   ├─ Strictly 1 branch (ext/D<NN>-<slug>), 1 commit, 3 files inside results/ext_d<NN>_*
   ├─ Gate 1: python3 -B -P sim/writer_selfcheck.py --branch ext/D<NN>-<slug> -> SELFCHECK: PASS
   ├─ Gate 2: python3 -B -P .agents/skills/closed-loop-peer-review/scripts/loop_preflight.py --branch ext/D<NN>-<slug> -> PREFLIGHT: PASS
   ├─ Gate 3: sim/ext_pr_check.py -> FORM OK
   ├─ Gate 4: sim/check_ledger.py -> VERDICT: ACCEPTED
   └─ After git push: re-run writer_selfcheck.py --branch origin/ext/D<NN>-<slug>

[Stage 5: Asymmetric Closing Re-Sweep & Continuous Loop Upgrade]
   ├─ Writer hourly scanner: check unmerged origin/ext/D* + new origin/feedback/REV-*
   ├─ Reviewer integrating loop: ALWAYS re-sweep BOTH branch list AND open PR tip SHAs
   │  before closing a round (caught late arrivals in 3 consecutive rounds: 13, 15, 16)
   ├─ Reviewer 14-2 rule: recompute every arithmetic comparison against origin/main
   │  BEFORE writing an instruction (prevented 4 false defects in Round 15 alone)
   └─ Retraction rule: a retraction is NOT filed until `git grep` finds ONLY the retraction
```

---

## Mandatory Checklist Before Submitting Any `ext/D##` Package

1. **Run the inventory & preflight helper:**
   ```bash
   python3 -P .agents/skills/closed-loop-peer-review/scripts/loop_preflight.py \
     --repo . --inventory
   ```
   Confirm you have read the latest `FEEDBACK-REV-*` file (both on `origin/main` and any unmerged `origin/feedback/REV-*` branches) and every instruction ID targeting your track.
2. **Audit your branch before pushing:**
   ```bash
   python3 -P .agents/skills/closed-loop-peer-review/scripts/loop_preflight.py \
     --repo . --branch ext/D<NN>-<slug>
   ```
   Fix every `BLOCK` and `WARN` item before `git push`.
3. **Verify zero regressions against the 42-defect taxonomy:**
   Read [Lessons Learned (`REV-01` to `REV-16`)](./references/lessons-learned-rev01-to-rev16.md) whenever designing a new benchmark, empirical cohort audit, pharmacogenomic scan, or Lean 4 module.
4. **Upgrade the back-and-forth protocol when proposing process changes:**
   Read [Bidirectional Loop Protocol v2](./references/bidirectional-loop-protocol.md) for the exact owner-gated upgrades (machine-readable feedback manifest, `14-2` reviewer verification gate, binary-safe selfcheck, and Lean dual-env closure).

---

## Golden Rules of Epistemic Honesty (Earned from Rounds 01–16)

- **Destroy your own significant finding when the right test says so:** When `D120` answered `D116`'s anti-conservative `p = 4.12e-04` (`3!=6` floor `2/6 = 0.3333`) by replacing cell-level `p` (`0.8409` stromal) with the exact `3! = 6` cohort-unit permutation (`p = 1.000000`), it kept the superseded number visible as `cell_level_naive_p_anti_conservative_reference_only`. Never hide or silently delete a superseded claim.
- **Publish the complement and the worst cell:** If `14/24` cells beat a baseline, state that the baseline **matches or beats** the full model in `10/24` cells and name the single worst negative cell (`15-2`).
- **Quantify admitted weaknesses:** Bootstrapping a weak denominator (`#142`, `16-4`) or reporting the exact coverage-guard false-failure curve (`D110`) turns vague caveats into verifiable evidence.
- **Never under-claim an impossibility:** If a threshold sits at `1.693x` the cap-compliant maximum (`16-1`) or a sign test has `1/2^n >= 0.05` (`13-20`), call it **`unsatisfiable_by_construction`** or **`underpowered_by_construction`** — not "weak".
- **Draft rows that chose a rule are NOT a calibration (`#142`, `REV-16`):** If rules or thresholds were chosen after looking at the data, explicitly demote those rows to a draft at the top of the file and require fresh draws for calibration.
- **Shared-resource operational preconditions belong in pre-registration (`16-3`):** Acquire shared leases and check co-tenant schedules BEFORE launching heavy compute; when a run fails for a resource reason, check for colliding external processes before blaming internal settings.
