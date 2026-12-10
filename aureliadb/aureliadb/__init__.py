"""AureliaDB — Analytical Unified Research Engine for Lineage, Invariants & Assays.

In tribute to Aurelia, aspiring biology researcher.
Nickname / CLI shorthand: ``lia`` (Lineage & Invariant Archive).
Integrity standard: ``O.R.E.O.`` (Observed · Reproducible · Evaluated · Open).
Statistical module: ``cal_lens`` (Calibration Lens).
"""
from __future__ import annotations

__version__ = "1.0.0"
LIA_SCHEMA_VERSION = "1.0.0-oreo"
AURELIA_SCHEMA_MAGIC = "LIA-OREO-v1"
CAL_LENS_DEFAULT_SEED = 20261210

from .db import AureliaDB
from .oreo_ledger import OUTCOME_CLASSES, OreoAssessment, classify_outcome, score_oreo

__all__ = [
    "AureliaDB",
    "AURELIA_SCHEMA_MAGIC",
    "CAL_LENS_DEFAULT_SEED",
    "LIA_SCHEMA_VERSION",
    "OUTCOME_CLASSES",
    "OreoAssessment",
    "__version__",
    "classify_outcome",
    "score_oreo",
]
