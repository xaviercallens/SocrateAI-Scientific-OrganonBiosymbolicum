"""O.R.E.O. Evidence Integrity Standard & Outcome Classification.

O.R.E.O. = Observed · Reproducible · Evaluated · Open

In rigorous biology and computational research, null and falsified experiments
are not waste — they are the structural layer that holds positive claims honest.
Every experiment stored in AureliaDB receives an explicit ``outcome_class`` and
an ``OREO-0``..``OREO-4`` integrity tier:

- **O (Observed):** Immutable source provenance (cohort/study ID, sample size,
  git commit or SHA-256 receipt, citation/PMID where applicable).
- **R (Reproducible):** Executable verification or standalone fitting script
  stored with its cryptographic SHA-256 hash and deterministic random seed.
- **E (Evaluated):** Tested against a plain baseline null and/or matched random
  control (e.g., B >= 200 decoys, paired bootstrap, or conformal calibration).
- **O (Open):** Explicit classification of positive, null, falsified, recovery,
  mixed, proposal, or formal-proof status with negative diagnostics preserved.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

OUTCOME_CLASSES: tuple[str, ...] = (
    "POSITIVE",        # Beats plain baseline cleanly and survives controls
    "RECOVERY",        # Reproduces a known domain property; net novelty null/mixed
    "MIXED",           # Partial/subgroup gain alongside clear null or negative diagnostics
    "NULL",            # Ties plain baseline or fails statistical significance
    "FALSIFIED",       # Hypothesis contradicted, worse than baseline, or null/random control >=50%
    "PROPOSAL_UNRUN",  # Prospective protocol / power preflight (zero held-out outcome reads)
    "FORMAL_PROOF",    # Symbolic / Lean 4 mathematical verification artifact
)


@dataclass(frozen=True)
class OreoAssessment:
    """Four-bit O.R.E.O. scientific integrity receipt."""

    observed: bool
    reproducible: bool
    evaluated: bool
    open_balanced: bool
    score: int
    tier: str
    outcome_class: str
    is_positive_claim: bool
    is_falsified_or_null: bool
    rationale: str


def classify_outcome(
    *,
    title: str = "",
    headline: str = "",
    status: str = "",
    slug: str = "",
    delta_vs_baseline: float | None = None,
    p_boot: float | None = None,
    random_panel_share_pct: float | None = None,
    has_opposite_findings: bool = False,
) -> tuple[str, str]:
    """Deterministically classify an experiment into ``OUTCOME_CLASSES``.

    Never hides failures: null, falsified, and recovery outcomes are treated
    as first-class citizens alongside genuine positive findings.
    """
    blob = f"{title} {headline} {status} {slug}".lower()

    # 1. Formal proof modules (Lean 4 / symbolic proofs)
    if any(k in blob for k in ("lean4", "lean 4", "mathlib", "formalization", "module #", "modules)")):
        if "lean" in slug.lower() or "lean4" in blob or "mathlib" in blob:
            return "FORMAL_PROOF", "Formal mathematical module (non-empirical symbolic proof)"

    # 2. Unrun prospective protocol / preregistration proposals
    if any(k in blob for k in ("prereg", "pre-reg", "proposal", "not run", "unrun", "zero held-out", "0/4,675")):
        if "prereg" in slug.lower() or "protocol" in slug.lower() or "proposal" in status.lower():
            return "PROPOSAL_UNRUN", "Prospective protocol or synthetic power preflight (zero held-out reads)"

    # 3. Explicit falsification / refutation markers
    falsified_cues = (
        "falsif", "refut", "negative result", "degrades", "trails plain",
        "worse than", "fails to beat", "fails across", "null result", "does not beat",
        "no new gain", "zero gain", "collapsed", "artifacts only",
    )
    recovery_cues = ("recovers ", "recover ", "recovery ")

    # Structured quantitative checks first when available
    if random_panel_share_pct is not None and random_panel_share_pct >= 50.0:
        if any(c in headline.lower() for c in recovery_cues):
            return (
                "RECOVERY",
                f"Recovers known biology while matched random panels capture {random_panel_share_pct:.1f}% (>=50% flag)",
            )
        if delta_vs_baseline is not None and delta_vs_baseline <= 0.0:
            return (
                "FALSIFIED",
                f"Trails/ties plain baseline ({delta_vs_baseline:+.4f}) and random panels capture {random_panel_share_pct:.1f}%",
            )

    if any(c in headline.lower() for c in recovery_cues):
        if delta_vs_baseline is not None and delta_vs_baseline > 0.01 and (p_boot is None or p_boot < 0.05):
            if has_opposite_findings or (random_panel_share_pct is not None and random_panel_share_pct >= 35.0):
                return "RECOVERY", "Recovers known property with mixed or null incremental gain over plain baseline"
        return "RECOVERY", "Primary signal recovers known biological property; novelty tested against plain baseline"

    if delta_vs_baseline is not None:
        if delta_vs_baseline < -0.005:
            return "FALSIFIED", f"Underperforms plain baseline (delta={delta_vs_baseline:+.4f})"
        if p_boot is not None and p_boot >= 0.05:
            return "NULL", f"No statistically supported gain over plain baseline (delta={delta_vs_baseline:+.4f}, p={p_boot:.4f})"
        if delta_vs_baseline > 0.0 and (p_boot is None or p_boot < 0.05):
            if random_panel_share_pct is not None and random_panel_share_pct >= 50.0:
                return "MIXED", f"Beats baseline ({delta_vs_baseline:+.4f}) but random panels reproduce {random_panel_share_pct:.1f}%"
            if has_opposite_findings and any(c in blob for c in falsified_cues):
                return "MIXED", f"Positive primary contrast ({delta_vs_baseline:+.4f}) with documented negative diagnostics"
            return "POSITIVE", f"Beats plain baseline (delta={delta_vs_baseline:+.4f}) with controls checked"

    # Textual fallback for legacy D1..D220 artifacts without structured primary contrast
    has_fals = any(c in blob for c in falsified_cues)
    has_pos = any(
        c in blob
        for c in ("beats ", "improves", "outperforms", "gain", "replicated", "passes ", "significant", "strong signal")
    )
    has_null = any(c in blob for c in ("ties ", "null", "no gain", "no significant", "flat", "neutral", "indistinguishable"))

    if has_fals and not has_pos:
        return "FALSIFIED", "Documented falsification or underperformance relative to baseline"
    if has_null and not has_pos:
        return "NULL", "Null result relative to baseline or control"
    if has_pos and (has_fals or has_null or has_opposite_findings):
        return "MIXED", "Contains both positive signals and documented null/opposite findings"
    if has_pos:
        return "POSITIVE", "Reported positive signal"
    return "NULL", "Unclassified exploratory audit defaulted conservatively to NULL"


def score_oreo(
    *,
    has_provenance: bool,
    has_repro_script: bool,
    has_baseline_or_null_eval: bool,
    outcome_class: str,
    has_opposite_findings: bool,
    rationale: str = "",
) -> OreoAssessment:
    """Compute the 4-tier O.R.E.O. integrity assessment for an experiment."""
    o_obs = bool(has_provenance)
    r_rep = bool(has_repro_script)
    e_eval = bool(has_baseline_or_null_eval)
    o_open = outcome_class in OUTCOME_CLASSES and (
        has_opposite_findings or outcome_class in ("NULL", "FALSIFIED", "RECOVERY", "PROPOSAL_UNRUN", "FORMAL_PROOF")
    )
    score = int(o_obs) + int(r_rep) + int(e_eval) + int(o_open)
    tier = f"OREO-{score}"
    is_pos = outcome_class == "POSITIVE"
    is_neg = outcome_class in ("NULL", "FALSIFIED", "RECOVERY")
    return OreoAssessment(
        observed=o_obs,
        reproducible=r_rep,
        evaluated=e_eval,
        open_balanced=o_open,
        score=score,
        tier=tier,
        outcome_class=outcome_class,
        is_positive_claim=is_pos,
        is_falsified_or_null=is_neg,
        rationale=rationale or f"{tier} ({outcome_class})",
    )


def extract_numeric_cues(text: str) -> dict[str, Any]:
    """Extract lightweight quantitative cues from headlines/facts when JSON lacks uniform keys."""
    out: dict[str, Any] = {}
    m_share = re.search(r"(\d{1,3}(?:\.\d+)?)\s*%\s*(?:of\s+[^\.;,]{0,40}gain|random)", text, re.I)
    if m_share:
        try:
            out["random_panel_share_pct"] = float(m_share.group(1))
        except ValueError:
            pass
    m_p = re.search(r"p(?:_boot)?\s*[=<>]\s*(0\.\d+|\d+(?:\.\d+)?e-?\d+)", text, re.I)
    if m_p:
        try:
            out["p_boot"] = float(m_p.group(1))
        except ValueError:
            pass
    return out
