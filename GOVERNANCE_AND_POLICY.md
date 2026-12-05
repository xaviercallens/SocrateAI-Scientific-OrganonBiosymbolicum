# Governance, Epistemic Tiers & Research-Only Policy

*Status: Open Protocol Specification v1.0 (2026-12-05) — Not reviewed by a clinical authority.*

---

## 1. Non-Negotiable Research Boundary

Organon Biosymbolicum is **exclusively a research methodology, formal verification framework, and exploratory hypothesis-generation platform**.

Every contributor (human or AI agent) MUST strictly uphold:
- **Zero clinical, diagnostic, therapeutic, safety, or dosing claims** anywhere in code, tables, Lean modules, papers, or summaries.
- **Zero statements about identifiable individuals** and **zero restricted individual-level data** (no NHANES, no private patient records, no paywall bypasses).
- **Zero personal identifiers, emails, secrets, or local host paths** (`<home-dir>/...`, `<users-dir>/...`, `<mount-dir>/...`) in committed repository artifacts.
- **Strict modesty on biological outputs:** Biological case studies illustrate how the protocol behaves under real confounders, cohort shifts, and negative controls. They are **illustrative hypotheses for future laboratory investigation**, never final conclusions.

---

## 2. Separation of Roles (No Autonomous Verdicts)

| Role | Permitted Actions | Prohibited Actions |
|---|---|---|
| **Contributing Writer / Elephant Agent** | Retrieve public data, run leak-free models/benchmarks, write Lean 4 modules, run mechanical self-checks, export reproducible packages. | Issuing verdicts, promoting epistemic tiers, modifying governance/policy/gates directly on `main`. |
| **Zero-Context Goldfish Critic** | Read-only adversarial audit of diffs, raw JSON/PSV, and Lean source before push. | Editing code directly or accepting builder intentions without evidence. |
| **Independent Recomputational Reviewer** | Independently recompute headline figures at source (`14-2`), compile Lean on pinned toolchain, emit numbered `FEEDBACK-REV-*` items. | Issuing instructions without prior recomputation; modifying owner-gated policy autonomously. |
| **Human Owner** | Approving policy, gate code, protocol upgrades, epistemic tier promotions (`[E0]`→`[E3]`, Lean Tier `[A]`), and final architectural decisions. | — |

---

## 3. Epistemic Evidence Tiers

- **`[E0]` Exploratory / Unreproduced:** Initial computational observation or unverified draft. Licenses nothing.
- **`[E1]` Mechanically Reproducible:** Deterministic execution (`PYTHONHASHSEED=0`), SHA-256 verified embedded source, passing all mechanical gates (`organon_verify.py`), zero data leakage, explicit negative controls & complements published.
- **`[E2]` Independently Recomputed & Audited:** Every headline statistic independently recomputed from committed payloads or live public APIs by a separate reviewer session; for Lean 4 modules, independently compiled with `0` errors and `20/20` clean `[propext, Classical.choice, Quot.sound]` axioms on the pinned toolchain (`v4.34.1`).
- **`[E3]` Owner-Gated Registered / External Laboratory Confirmation:** Requires explicit human owner pre-registration and/or independent wet-lab experimental validation outside software. No software pipeline alone can grant `[E3]`.
