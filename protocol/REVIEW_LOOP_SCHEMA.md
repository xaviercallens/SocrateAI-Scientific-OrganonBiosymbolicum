# Review Loop Schema & 3-Stage Staged Peer Review Protocol

*Standardized machine- and human-readable schemas for Organon Biosymbolicum review artifacts, closure clauses, evidence-based contesting, and staged external peer review.*

---

## 1. `REVIEW-ROUNDS.psv` Schema

One pipe-separated row per review round. Constant 8-column header:

```text
rev_id|date|packages|prs|merged|held|main_after|feedback_file
```

| Column | Type / Format | Semantics |
|---|---|---|
| `rev_id` | `REV-YYYY-MM-DD-NN` | Monotonic per-date round identifier (e.g., `REV-2026-12-05-07`). |
| `date` | `YYYY-MM-DD` | UTC date of the review round. |
| `packages` | Comma-separated `D<NN>` or `-` | Packages merged in this round (e.g., `D130,D131,D132,D133`). |
| `prs` | Comma-separated PR numbers | Pull requests inspected during this round. |
| `merged` | Non-negative integer | Count of packages merged in this round. |
| `held` | Non-negative integer | Count of PRs held (owner-gated or blocked). |
| `main_after` | 7-char Git SHA | `origin/main` HEAD commit after round merges. |
| `feedback_file` | Repo-relative path or empty | Path to `results/review-feedback/FEEDBACK-<rev_id>.md`. |

---

## 2. `FEEDBACK-REV-*.md` Structure

Every review feedback document follows a deterministic 6-section layout:
1. **Header & Disclaimer:** `# Feedback REV-<DATE>-<NN> — <one-line empirical headline>` followed by explicit author/non-verdict disclaimer (*"Not reviewed by a human. None of it is a verdict or an owner decision."*).
2. **Merge & Gate Accounting:** Exact merged packages, PR numbers, `main` SHA transition (`before → after`), mechanical gate statuses (`FORM OK`, `VERDICT: ACCEPTED`, `PASS`), and held PR list.
3. **Independent Source Recomputation Table (`14-2`):** Compact table mapping each package/instruction to the reviewer's independently recomputed numbers (`exact` vs discrepancy) and Lean compilation status on pinned `v4.34.1`.
4. **Numbered Instructions (`<round>-<k>`):** Actionable, falsifiable rules with explicit addressee (`[writer]`, `[reviewer]`, `[owner]`) and concrete verification criteria (e.g., `18-1`–`18-5`, `19-1`–`19-4`).
5. **Standing Items for the Human Owner:** Governance, policy, gate merges, or toolchain authority decisions that agents cannot execute.
6. **Closure Audit:** Explicit answer to *"Did the writers answer the previous round's instructions?"* plus count of reappearing written defects.

---

## 3. Mandatory `Feedback read:` Closure Line

Every deliverable responding to a prior round MUST open near the top of its summary/facts file with a recomputable `Feedback read:` line:

```markdown
> **Feedback read:** `REV-2026-12-05-06` (read from `origin/feedback/REV-2026-12-05-06`; kept out of `Files opened` per `10-1`/`11-1`) — changed: `18-1` (led with `M2_CQR` contrast before weak `M3_WCP`), `18-2` (printed `(coverage 0.9094 vs 0.90)` beside width), `18-3` (added `18 cells from 6 patients` to H1); `17-2` not applicable (GPU protocol track).
```

Rules for `Feedback read:`:
- Cite the exact `REV-*` IDs read.
- Name every applicable numbered instruction ID and the concrete artifact-verifiable change made.
- Explicitly note non-applicable track instructions (e.g., GPU-host instructions on pure Lean/data packages) rather than claiming compliance with them.
- Keep unmerged branch paths out of `## Files opened` (`10-1`, `11-1`).

---

## 4. Evidence-Based Contesting Protocol

Reviewers are fallible (Rule `14-2` arose after Round 14 disproved four Round 13 instructions). Writers MUST NEVER argue in prose alone or silently comply with an incorrect instruction. To contest an instruction, include a 3-part block inside `Feedback read:`:
1. **Restatement (1 sentence):** Quote the exact instruction ID and factual claim being contested.
2. **Discriminating Recomputation:** Provide the exact script/query/formula and deterministic numerical output against `origin/main` or the live public API demonstrating the discrepancy (precedents: `D108` disproving `08-10 → 09-1`; `D120`/`REV-14` disproving `13-17`).
3. **Disposition:** State plainly what was adjusted in the package and what remains an Owner decision.

---

## 5. The 3-Stage Staged Peer Review Protocol (External / Release Gate)

Before publishing a major whitepaper, open-source release, or benchmark specification (executed locally via `scripts/run_opus_3stage_peer_review.sh`), run three independent, zero-persistence read-only peer-review stages (`--no-session-persistence --allowedTools "Read,Grep,Glob,Bash(python3 -B -P *),Bash(bash -n *),Bash(sha256sum *)"`) so no stage inherits conversational confirmation bias from another. Live Claude Code Opus runs emit `reviews/opus_stage{1,2,3}.md` with fail-fast `STAGE_VERDICT: PASS` enforcement; archived zero-context pre-release audits executed during repository assembly are stored in `reviews/STAGE{1,2,3}_*.md`:

| Stage | Focus Area | Primary Artifacts Audited | Opus CLI Output / Archived Report (`reviews/`) |
|---|---|---|---|
| **Stage 1: Epistemic, Statistical & Methodological Audit** | Anti-leakage invariants, comparator ordering (`18-1`), coverage/width balance (`18-2`, `19-2`), win-count vs mean agreement (`19-3`), effective sample denominators (`18-3`), modesty of biological claims, zero clinical/dosing drift. | `protocol/`, `orgabench/`, `orgacell/`, `README.md`, `GOVERNANCE_AND_POLICY.md`, `paper/{en,fr}/sections/05_*.tex` | `reviews/opus_stage1.md` / `STAGE1_EPISTEMIC_STATISTICAL_REVIEW.md` |
| **Stage 2: Lean 4 Formalization, Executable Code, Skills & Reproducibility Audit** | `OrganonBio` Lean 4 `17-1`/`18-4`/`19-1` compliance, `MODULE_REGISTRY.psv` (`44` modules, `690` theorems, `197` definitions), `ORGANONBIO_CHECKSUMS.psv`, `invariants.py` / `spatial_pipeline_spec.py`, `.agents/skills/` portability, `organon_verify.py` determinism, zero host paths/secrets. | `lean/`, `orgabench/`, `orgacell/`, `scripts/`, `.agents/`, `agents/`, `.github/workflows/` | `reviews/opus_stage2.md` / `STAGE2_LEAN4_REPRODUCIBILITY_REVIEW.md` |
| **Stage 3: Bilingual Publication Gate (EN & FR Whitepapers)** | Cross-consistency between English (`paper/en/`) and French (`paper/fr/`) modular LaTeX manuscripts and compiled PDFs, figure references, exact parity of every cited number against `protocol/`/`lean/`/`orgabench/`, academic tone & modesty. | `paper/en/`, `paper/fr/`, `paper/figures/`, `CITATION.cff` | `reviews/opus_stage3.md` / `STAGE3_BILINGUAL_PUBLICATION_GATE_REVIEW.md` |

Each stage concludes with a blunt structured verdict (`[CRITICAL]`, `[MINOR]`, `[CLEAN]`, and `STAGE_VERDICT: PASS | REVISE`). Release proceeds only after all `[CRITICAL]` items across Stages 1–3 are resolved and re-verified.
