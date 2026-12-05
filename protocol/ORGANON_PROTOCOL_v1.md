# Organon Biosymbolicum — Open Scientific Protocol Specification (v1.0)

*Status: Open Methodological Specification (2026-12-05). Strictly non-clinical research methodology, formal verification, and exploratory hypothesis generation.*

---

## 1. Purpose and Design Philosophy

**Organon Biosymbolicum** is an open, adversarial, closed-loop scientific workflow designed to eliminate four systemic failure modes of AI-assisted computational biology:
1. **Silent Data Leakage & Weak Comparators** (per-sample target coupling, moving baselines, unreported negative controls),
2. **Statistical Overreach & Uninformative Uncertainty** (wrong exchangeability units, unreachable permutation floors, conformal intervals wider than no-model marginals),
3. **Formalization Overclaims** (Lean 4 theorem names claiming classical operator/cohomology results when the statement is a `Finset`/`ℝ` sum, or hidden proof-skeleton duplicates),
4. **Unreproducible Prose & Unchecked Reviewer Instructions** (prose contradicting serialized JSON, unverified reviewer critiques).

The protocol was empirically forged and stress-tested on `origin/main` (`d6d3688`) across **133 research packages (`D01`–`D133`)**, **19 numbered review rounds (`REV-01`–`REV-19`, `REV-2026-12-04-01` through `REV-2026-12-05-07`)**, and **44 composable Lean 4 modules (`690` public theorems & lemmas, `197` public definitions)**. Recurring defects fell from `12` in the baseline unclosed loop (`REV-01`–`REV-04`) to **`0`** across the final consecutive rounds, with the last three Lean modules (`D125`, `D129`, `D133`) independently compiling `20/20` clean on the pinned `v4.34.1` toolchain.

---

## 2. The 6-Stage Bidirectional Closed-Loop Protocol

Every contribution wave traverses six explicit, auditable stages with strict separation of authority between **Contributing Writer (Elephant)**, **Zero-Context Critic (Goldfish)**, **Independent Recomputational Reviewer**, and **Human Owner**.

```text
Stage 1: Sync & Feedback Ingestion
   │  Writer syncs origin/main + reads all active FEEDBACK-REV-*.md (on-main & open branches)
   ▼
Stage 2: Leak-Free Execution & Programmatic Serialization
   │  Isolated worktree; deterministic PYTHONHASHSEED=0; all prose derived programmatically
   │  from serialized JSON: build_facts_markdown(reloaded_json) == saved_facts_md
   ▼
Stage 3: Local Mechanical Pre-Flight Gates
   │  writer_selfcheck + loop_preflight + ext_pr_check + check_ledger + organon_verify
   │  (zero blocking errors, zero binary files under results/, zero host paths)
   ▼
Stage 4: Zero-Context Goldfish Adversarial Audit (Pre-Push)
   │  Isolated read-only critic with ZERO builder conversation history audits raw diff,
   │  JSON/PSV payloads, and Lean source across 4 adversarial lenses -> fixes before push
   ▼
Stage 5: Atomic Wave Push & Independent Recomputational Review (Rule 14-2)
   │  All wave branches pushed atomically in one window; independent reviewer recomputes
   │  every headline metric & compiles Lean on pinned v4.34.1 BEFORE emitting FEEDBACK-REV-*
   ▼
Stage 6: Human Owner Gate & Loop Closure
   │  Owner retains sole authority over policy, gate code, epistemic tier promotions
   │  ([E0]->[E3], Lean Tier [A]), and merges; next wave opens with recomputable `Feedback read:`
```

### Stage-by-Stage Mandatory Requirements

1. **Stage 1 — Sync & Feedback Ingestion:**
   - Synchronize to current `origin/main` and record the exact `Rule commit seen` SHA.
   - Read the latest `FEEDBACK-REV-*` rounds (both merged on `origin/main` and pending on `origin/feedback/REV-*`).
   - List **only** paths verified on `origin/main` under `## Files opened` (`10-1`, `11-1`); cite off-`main` feedback branches transparently in prose and in the opening `> **Feedback read:**` line.
   - Verify no arm name, model name, or module identifier collides with an existing object on `origin/main` (`09-3`).

2. **Stage 2 — Leak-Free Execution & Programmatic JSON-to-Prose Invariant:**
   - Execute every benchmark or formalization in an isolated worktree with `PYTHONHASHSEED=0` and fixed, logged seeds.
   - Enforce the **Programmatic JSON-to-Prose Invariant**: every numeric headline, table entry, and qualitative characterization (`rejects`, `straddles`, `on floor`, `near-marginal`, `over-covers`, `under-covers`, `vacuous`, `matches or beats`) is generated programmatically by `build_facts_markdown(payload)` from the serialized JSON, and verified before exit with:
     ```python
     assert build_facts_markdown(json.loads(json_path.read_text())) == facts_path.read_text()
     ```
   - Never hard-code pass strings, disclosure counts, or stale cumulative totals (`09-12`, `09-15`, `13-17`).
   - Print every negative or cautionary diagnostic stored in JSON directly in `_facts.md` prose (**Zero Unread Diagnostics**, `12-9`, `13-21`).

3. **Stage 3 — Local Mechanical Pre-Flight Gates:**
   - Run all deterministic local gates before external exposure (`organon_verify.py --check-repo`, `organon_ci.py --lint-skills .agents/skills --strict-portable`, and domain selftests).
   - Strictly separate falsifiable empirical checks (`part_b1`) from non-falsifiable algebraic/SMT identities (`part_b2`) (`11-2`, `11-3`).
   - For Lean 4 modules, run statement-level local Mathlib4 search (`13-12`), uniform `0.40` top-3 dual-column (statement + proof-skeleton) similarity audit (`13-13`), explicit `shared proof pattern` classification (`19-1`), and strict `17-1`/`18-4` naming honesty checks.

4. **Stage 4 — Elephant–Goldfish Zero-Context Critic (Pre-Push):**
   - Inspired by the Elephant–Goldfish memory-isolation pattern, the full-context **Elephant Builder** invokes a **Zero-Context Goldfish Critic** (read-only agent receiving *only* the branch diff and raw artifacts, with zero conversation history, goals, or builder rationalizations).
   - The Goldfish executes **4 adversarial lenses**:
     1. *Statistical Skeptic* (exchangeability units, scaling leakage, strongest comparator first `18-1`, coverage beside width `18-2`, over-coverage `> +0.04` `19-2`, mean beside win count when they disagree `19-3`, effective sample in title `18-3`),
     2. *Prose-vs-Payload Auditor* (spot-recompute `>= 5` headline numbers directly from raw JSON/PSV; hunt unread diagnostics and title-level data gaps `19-4`),
     3. *Formal Naming & Mathlib Critic* (`17-1` naming honesty, `15-4` separate theorem/definition counts, `18-4`/`19-1` shared proof pattern classification, zero forbidden tactic words in docstrings),
     4. *Scope & Hygiene Gatekeeper* (zero binary archives under `results/`, zero host paths/emails/secrets, zero clinical/dosing claims).
   - Every `[CRITICAL]` Goldfish finding MUST be fixed and re-verified before pushing. Across Waves 35–36 (`D126`–`D133`), the writer reports that pre-push Goldfish audits intercepted 12 critical defects before external review. The critic transcripts were not committed to the source repository, so this count is unverified (writer-reported).

5. **Stage 5 — Atomic Wave Push & Independent Recomputational Review (`14-2`):**
   - **Atomic Wave Push Discipline:** Parallel builders commit and verify locally in isolated worktrees, then push all branches of a wave together inside a single narrow window (`<= 30s`) so the independent reviewer's opening sweep observes a complete, coherent wave without mid-round split skew.
   - **Rule `14-2` (Recompute Before Instructing):** Established in Round 14 after four framings that Round 13 had taken from agent reports were shown to be wrong (Round 14 also recomputed four Round 13 instructions and found them exact), the independent reviewer MUST recompute every numerical claim, API row count, parity delta, and Lean compilation directly from committed payloads, `origin/main`, or live public APIs *before* emitting any numbered instruction.
   - **Closing Re-Sweep:** Before finalizing `FEEDBACK-REV-*`, the reviewer re-sweeps both remote branch lists and every open PR tip SHA to catch late arrivals.

6. **Stage 6 — Human Owner Gate & Epistemic Closure:**
   - Software agents never issue final verdicts, never promote epistemic tiers (`[E0]` → `[E3]`, Lean Tier `[A]`), and never modify governance, policy, or gate code on `main`.
   - Every subsequent wave opens with an explicit, verifiable `> **Feedback read:**` line naming the reviewed round IDs and stating the exact code/table changes made (or citing an evidence-based recomputational contestation).

---

## 3. Core Methodological Principles

1. **Method First, Modesty on Results:** Negative controls, failed checks, and refuted predecessor claims (e.g., `D131` testing `D127`'s under-covering `M8_Jackknife+` and publishing that calibration restores coverage at the cost of losing its width advantage) are treated as higher-value scientific outputs than positive headlines.
2. **Predecessor Parity Guarantee (`13-1`):** Any package extending a merged benchmark MUST rerun the predecessor's shared arms on the exact same data/seed and verify `max |Δ| == 0.000000` before claiming improvements for new arms.
3. **Strongest Comparator First (`18-1`):** Headlines always contrast new methods against the strongest competitive baseline in the same table column (e.g., lowest Winkler score at nominal coverage); wins over weak/near-marginal baselines belong only in footnotes.
4. **Honest Denominators & Uncertainty (`18-2`, `18-3`, `19-2`, `19-3`, `19-4`):**
   - Effective independent sample size in titles (`18 cells from 6 patients`, `24 cells from 3 cohorts`),
   - Coverage printed alongside every width metric, explicitly naming both under-covering (`< 1 - α`) and over-covering (`> 1 - α + 0.04`) arms,
   - Mean printed beside win count whenever their signs disagree,
   - Title-level data availability disclosure when a named entity is absent from the primary assay (`PSTK RNA-only`).
5. **Dual-Side Accountability:** Both writers and reviewers are bound by verifiable, recomputable rules. Reviewers follow `14-2`; writers follow the Evidence-Based Contesting Protocol rather than silent compliance or prose debate.
