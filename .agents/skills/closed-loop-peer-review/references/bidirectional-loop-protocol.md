# Bidirectional Writer ↔ Reviewer Loop Protocol (v2 Improvements)

This specification defines concrete operational improvements to the back-and-forth review cycle between **contributing writer sessions** (Antigravity / `ext/D##` waves & hourly PR scanners) and the **integrating review loop** (Claude Code `REV-*` rounds), with the **Human Owner** retaining all gate and policy authority.

---

## 1. Current Loop Architecture (Proven Across `REV-05` → `REV-16`)

```text
Writer (Antigravity, 4h waves + 1h scanner)
  │  1. Sync origin/main + read latest FEEDBACK-REV-*.md
  │  2. Build 1 branch / 1 commit / 3 files in isolated worktree
  │  3. Run writer_selfcheck.py + loop_preflight.py + ext_pr_check.py + check_ledger.py
  │  4. Open _facts.md with recomputable `> **Feedback read:** REV-...`
  │  5. Push origin/ext/D<NN>-<slug> + post-push selfcheck
  ▼
Reviewer (Claude Code, 2h integrating cron)
  │  1. Opening sweep of origin/ext/* & open PR tips
  │  2. Gate check (ext_pr_check + writer_selfcheck)
  │  3. Independent source recomputation (Rule 14-2: recompute BEFORE instructing!)
  │  4. Verify every `Feedback read:` clause & detect silence/regressions
  │  5. Append `## Corrections after review (DATE)` & merge clean ext/D* packages
  │  6. Closing re-sweep of BOTH branch list AND open PR tip SHAs
  │  7. Write FEEDBACK-REV-<DATE>-<nn>.md + update program/REVIEW-ROUNDS.psv
  │     -> Open `[Owner Review]` PR on feedback/REV-...
  ▼
Human Owner
  │  Merges `[Owner Review]` PRs (feedback chain, gate v2, WRITER-INSTRUCTIONS, protocol/lean gates)
  └──► Feeds back into Writer Step 1
```

---

## 2. Measured Bottlenecks Still Open After `REV-16` & Proposed Loop v2 Upgrades

| Bottleneck Observed in `REV-06`–`REV-16` | Root Cause | Concrete Loop v2 Upgrade | Who Owns It |
|---|---|---|---|
| **1. Unstructured prose instructions (`15-2`, `16-6`, ...)** | Instructions live only inside Markdown prose; neither writer nor reviewer can mechanically verify 100% ID coverage. | Add an optional machine-readable sidecar **`program/FEEDBACK-ITEMS.psv`** (`item_id\|rev_id\|target_track\|addressee\|status\|rule_summary`) updated alongside `program/REVIEW-ROUNDS.psv`. Writer `loop_preflight.py` verifies every `open` item for `addressee=writer` is explicitly cited in `Feedback read:`. | Owner + Reviewer (proposed) |
| **2. Feedback merge lag (9 rounds off `main`)** | Feedback PRs were held on unmerged branches until PR #161 merged rounds 06–16 in one batch. | Keep **`loop_preflight.py --inventory`** scanning BOTH `origin/main` AND `origin/feedback/REV-*`, and standardize weekly/daily batch merges of `feedback/REV-*` onto `main` so `## Files opened` stays clean. | Writer (live now) + Owner |
| **3. Gate conflating `OWNER GATE` with `REJECT`** | 7 `[Owner Review]` PRs printed `REJECT` every round (`REV-10`–`REV-16`). | Adopt Gate v2 (`origin/fix/owner-yes-2026-12-05`) separating `OWNER_GATE_HOLD` from `HARD_REJECT`, plus binary-safe payload guard in `writer_selfcheck.py` (`16-5`). | Owner (PR #162 open) |
| **4. Reviewer false-positive instructions (4 caught in `REV-14`, 4 near-misses in `REV-15`)** | First-pass regex/query bugs (default `SAMPLE` vs `PATIENT`, substring `null` in `F0_label_shuffled_null`, `sorry` in Lean docstring). | Enforce **`14-2` Pre-Instruction Verification Checklist** (below): token-anchored PSV cell checks, comment-stripped Lean scans, explicit API query parameter echo, and live recomputation against `origin/main` before emitting ANY numbered instruction. | Reviewer + Writer `loop_preflight.py` |
| **5. Wave push skew causing mid-round split (`D118/D119` pushed 12 min after `D120/D121`)** | Two parallel subagents pushed independently as each finished, straddling the reviewer's opening sweep. | **Atomic Wave Push Discipline (Writer):** Have parallel subagents verify & commit locally in isolated worktrees, then **push all 4 branches of a wave together inside a single 30-second window** so the reviewer's sweep sees a complete, coherent wave. | Writer (live immediately!) |
| **6. Unverifiable Lean 4 Mathlib compiles on reviewing machine (`15-1`)** | Reviewing host has `leanprover/lean4:v4.34.1` and `.ltar` cache but no unpacked/built Mathlib tree, leaving Lean compile results `writer-reported`. | Provide a reproducible, pinned-commit Mathlib cache setup script for the reviewing host OR record an owner policy note formally keeping `ext/D` Lean modules `writer-reported` until dual-env `sim/lean_gate_file.py` runs. | Owner decision |

---

## 3. Symmetric Pre-Flight Protocols (Both Sides of the Loop)

### A. Writer Pre-Push Contract (Antigravity)
1. **Atomic Wave Push:** Never push 2 of 4 branches while the other 2 are still running; push the completed wave together after all 4 pass `writer_selfcheck.py` + `loop_preflight.py` + `ext_pr_check.py` + `check_ledger.py`.
2. **Data-Derived Prose Guarantee:** Every numeric claim AND every qualitative adjective (`rejects`, `straddles`, `on floor`, `vacuous`, `near-marginal`, `underpowered`, `matches or beats`) is generated by a Python function `build_facts_markdown(payload)` from the serialized JSON, verified with:
   ```python
   assert build_facts_markdown(json.loads(json_path.read_text())) == facts_path.read_text()
   ```
3. **Zero Unread Diagnostics:** Every negative or cautionary diagnostic stored in JSON (`lambda_gc`, `context_only`, `width_to_marginal_ratio`, `excluded_drugs`, `exact_cohort_perm_p`, `worst_cell`) MUST appear in `_facts.md` prose in the same section as the headline.
4. **Evidence-Based Contesting Template:** When a reviewer instruction rests on a flawed premise or mismatched range (precedents: `08-10→09-1`, `12-4`, `13-6`, `13-17`, `14-2`), respond in `Feedback read:` using this 3-part format:
   - *Restatement:* 1 sentence quoting the exact instruction ID and claim.
   - *Discriminating Recomputation:* exact script/formula + exact numbers on `origin/main` showing the discrepancy.
   - *Disposition:* what changed in this package and what remains an owner decision (never argumentative prose).

### B. Reviewer Pre-Instruction Contract (`14-2` Hardened)
Before assigning a numbered instruction ID (`<round>-<k>`):
1. **Recompute from committed payload / `origin/main` / live API** — never trust first-pass regex or summary prose.
2. **Echo exact API scope parameters** (`clinicalDataType=PATIENT`, `pageSize`, `pageNumber`) when reproducing live row counts (`15-3`).
3. **Use cell-delimited PSV parsing** (`line.split("|")`) rather than raw substring search for `None`/`null`/`nan` (prevents false alarms on `F0_label_shuffled_null`).
4. **Strip Lean comments/docstrings (`/- ... -/` and `-- ...`)** before scanning for `sorry`, `admit`, `axiom`, or `norm_num`.
5. **Distinguish addressees explicitly** (`[writer]`, `[reviewer]`, `[owner]`) on every instruction so writers never waste cycles dismissing reviewer/owner items and never miss writer items.
6. **Execute a closing re-sweep** of BOTH remote branch names AND every open PR's head SHA before finalizing `FEEDBACK-REV-*.md`.

---

## 4. Tracking Loop Health (Quantitative KPIs per Round)

Track five objective metrics across `program/REVIEW-ROUNDS.psv` and `FEEDBACK-REV-*.md`:

1. **Defect Recurrence Rate:** Count of previously written `WRITER-INSTRUCTIONS.md` §4 defects reappearing in a round (target: **`0`**, achieved in `REV-2026-12-05-03`).
2. **Feedback Closure Latency:** Number of rounds between an instruction being written and being answered with recomputable numbers (target: **`1` round**).
3. **False-Instruction Rate:** Number of reviewer instructions later retracted or corrected on recomputation (target: **`0`**, enforced by `14-2`).
4. **Lean Claim-to-Verified Ratio:** `claimed_substantive_independent / reviewer_verified_independent` (trajectory: `D97 15/11 → D105 17/8 → D113 13/10 → D117 8/6 → D121 9/9`, target: **`1.00`**).
5. **First-Pass Merge Rate:** Fraction of `ext/D##` packages merging cleanly in one round with `0` blocking selfcheck items and `0` regressions (target: **`100%`**).
