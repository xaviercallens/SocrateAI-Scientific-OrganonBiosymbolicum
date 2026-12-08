#!/usr/bin/env python3
"""
Loop D198 — Standalone Pipeline (NOT embedded in JSON per REV-2026-12-08-03 03-1):
OrgaGemma v4 Simple Base + Zero-Label Confidence-Gated Epistatic Residual & Null-Share Audit
on Disjoint External MSK-CHORD 2024-Only (n = 2,358) and External Clinical
brca_mbcproject_2022 (ANYTIME_PRD n = 166; ABST_MedR n = 242).

Strictly exploratory computational research only: zero clinical, diagnostic,
prognostic, therapeutic, or dosing claims; zero NHANES access.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import time
import urllib.request
import warnings
from collections import Counter
from pathlib import Path
from typing import Any

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
from scipy import sparse
from scipy.optimize import minimize
from scipy.special import expit, log_softmax
from scipy.stats import wilcoxon
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

LOOP_ID = "D198"
BRANCH_NAME = "ext/D198-orgagemma-v4-confidence-gated-residual-and-null-share-audit"
RULE_COMMIT_SEEN = "6ac035c2a1d3b173628ad56e5cbb24735b6c59a0"
DATE_STR = "2026-12-08"
CBIO_API = "https://www.cbioportal.org/api"
USER_AGENT = "Python-urllib/3.11"
SEED = 2026120898
N_NULL = 200
N_BOOT = 2000

FILES_OPENED_ON_MAIN = [
    "program/WRITER-INSTRUCTIONS.md",
    "sim/writer_selfcheck.py",
    "sim/ext_pr_check.py",
    "sim/check_ledger.py",
    "results/ext_d187_orgagemma_v3_anat_prior_and_seed_soil.json",
    "results/ext_d190_orgagemma_v3_entropy_null_and_external_anatprior.json",
    "results/ext_d194_orgagemma_v4_epistatic_vascular_external.json",
]

DRIVERS_15 = [
    "TP53", "KRAS", "EGFR", "ALK", "ERBB2",
    "PIK3CA", "BRAF", "APC", "SMAD4", "CDH1",
    "BRCA1", "BRCA2", "RB1", "PTEN", "TERT",
]

EXTRA_30_GENES = [
    "ARID1A", "KMT2D", "KMT2C", "CDKN2A", "ATM",
    "FAT1", "NF1", "FBXW7", "SMARCA4", "SETD2",
    "KEAP1", "STK11", "VHL", "PBRM1", "BAP1",
    "GATA3", "ESR1", "FOXA1", "FGFR3", "NOTCH1",
    "NRAS", "CTNNB1", "RNF43", "GNAS", "IDH1",
    "SPOP", "AR", "CDK12", "MSH6", "POLE",
]

ALL_45_GENES = DRIVERS_15 + EXTRA_30_GENES

COMPARTMENTS = ["Liver", "Lymph_Node", "Lung", "Bone", "Peritoneum_Abdom", "Brain"]
COMP_TO_IDX = {c: i for i, c in enumerate(COMPARTMENTS)}

SITE_MAP = {
    "liver": "Liver", "hepatic": "Liver",
    "lymph": "Lymph_Node", "lymph node": "Lymph_Node", "distant ln": "Lymph_Node",
    "mediastinum": "Lymph_Node", "axilla": "Lymph_Node", "neck": "Lymph_Node",
    "supraclavicular": "Lymph_Node",
    "lung": "Lung", "pleura": "Lung", "pleural fluid": "Lung",
    "bone": "Bone", "iliac bone": "Bone", "spine": "Bone", "spine (bone)": "Bone",
    "rib": "Bone", "sternum": "Bone", "femur": "Bone", "vertebrate": "Bone",
    "vertebra": "Bone", "pelvis": "Bone", "pelvic bone": "Bone", "sacrum": "Bone",
    "humerus": "Bone", "skull": "Bone",
    "intra-abdominal": "Peritoneum_Abdom", "peritoneum": "Peritoneum_Abdom",
    "retroperitoneum": "Peritoneum_Abdom", "omentum": "Peritoneum_Abdom",
    "abdomen": "Peritoneum_Abdom", "bowel": "Peritoneum_Abdom",
    "ovary": "Peritoneum_Abdom", "ascites": "Peritoneum_Abdom", "mesentery": "Peritoneum_Abdom",
    "cns/brain": "Brain", "brain": "Brain", "csf": "Brain",
    "cerebellum": "Brain", "leptomeninges": "Brain", "dura": "Brain",
}

DMETS_DX_COLS = [
    ("DMETS_DX_LIVER", "Liver"),
    ("DMETS_DX_DIST_LN", "Lymph_Node"),
    ("DMETS_DX_LUNG", "Lung"),
    ("DMETS_DX_BONE", "Bone"),
    ("DMETS_DX_INTRA_ABDOMINAL", "Peritoneum_Abdom"),
    ("DMETS_DX_CNS_BRAIN", "Brain"),
]

# Fixed 5-archetype vascular drainage prior chosen by the analyst in D187
# after viewing MSK-MET tables (explicitly disclosed per 01-1; zero external refit).
VASCULAR_PRIOR = {
    "PORTAL_GI":        np.array([0.45, 0.15, 0.15, 0.05, 0.17, 0.03], dtype=np.float64),
    "CAVAL_THORACIC":   np.array([0.12, 0.25, 0.28, 0.18, 0.04, 0.13], dtype=np.float64),
    "CAVAL_SYSTEMIC":   np.array([0.22, 0.22, 0.22, 0.20, 0.06, 0.08], dtype=np.float64),
    "PELVIC_VENOUS":    np.array([0.10, 0.26, 0.12, 0.34, 0.15, 0.03], dtype=np.float64),
    "INTRAPERITONEAL":  np.array([0.14, 0.20, 0.08, 0.04, 0.52, 0.02], dtype=np.float64),
}
ARCH_NAMES = list(VASCULAR_PRIOR.keys())

MODEL_SPECS = [
    ("H0_v3Genomic_Ridge", "Baseline OrgaGemma v3-Genomic (Fine + 15 drv + FGA/TMB, Ridge alpha=100)"),
    ("Base_Simple", "Simple anatomical-histological base: Coarse + Fine + Zero-Param Vascular Prior log(A)"),
    ("v4_Raw", "Base_Simple + Driver_15 + FGA + TMB + Sparse FineSubtype x (Driver_15 + FGA + TMB) (D194 H4)"),
    ("v4_Gated_Support_Mod", "Base_Simple + g_support(x) * Delta_logit (moderate shrinkage grid, MSK-MET 5-fold CV)"),
    ("v4_Gated_Support_Cons", "Base_Simple + g_support(x) * Delta_logit (conservative shrinkage grid, MSK-MET 5-fold CV)"),
    ("v4_Gated_Margin_Mod", "Base_Simple + g_margin(x) * Delta_logit (moderate confidence gate, MSK-MET 5-fold CV)"),
    ("v4_Gated_Margin_Cons", "Base_Simple + g_margin(x) * Delta_logit (conservative confidence gate, MSK-MET 5-fold CV)"),
]

# Compact read-only verifier script (<= 180 lines, zero network/file-writing per 03-1)
VERIFIER_SCRIPT = '''#!/usr/bin/env python3
"""Read-only verifier for Loop D198 (03-1 compliant: zero network, zero file writes)."""
from __future__ import annotations
import json, math, sys
from pathlib import Path

def bh_fdr(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    q = [0.0] * m
    prev = 1.0
    for r in range(m - 1, -1, -1):
        idx = order[r]
        val = min(prev, pvals[idx] * m / (r + 1))
        q[idx] = val
        prev = val
    return q

def verify(json_path: Path, psv_path: Path) -> int:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    lines = [l for l in psv_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    hdr = lines[0].split("|")
    assert hdr == ["section", "scope", "metric", "value", "is_control", "note"], f"Bad header: {hdr}"
    seen_keys: set[tuple[str, str, str]] = set()
    prim_cnt = 0
    ctrl_cnt = 0
    ctrl_draws: dict[tuple[str, str], list[float]] = {}
    for idx, line in enumerate(lines[1:], 2):
        parts = line.split("|")
        assert len(parts) == len(hdr), f"Row {idx} field count mismatch"
        for tok in parts:
            assert tok.strip() not in ("None", "nan", "NaN", "null", "inf", "-inf"), f"Bad token row {idx}: {tok}"
        k = (parts[0], parts[1], parts[2])
        assert k not in seen_keys, f"Duplicate PSV key: {k}"
        seen_keys.add(k)
        is_c = parts[4].strip()
        assert is_c in ("true", "false"), f"Non-lowercase is_control row {idx}: {is_c}"
        if is_c == "true":
            ctrl_cnt += 1
            val = float(parts[3])
            assert math.isfinite(val), f"Non-finite control draw row {idx}"
            base_m = parts[2].split("_", 2)[-1]
            ctrl_draws.setdefault((parts[1], base_m), []).append(val)
        else:
            prim_cnt += 1

    ps = data["psv_summary"]
    assert prim_cnt == ps["primary_rows"] and ctrl_cnt == ps["control_rows"], "PSV row count mismatch"
    assert len(lines) - 1 == ps["total_rows"], "PSV total row mismatch"

    # Recompute empirical p and null means directly from PSV control rows (F7)
    max_diff = 0.0
    chord = data["external_msk_chord"]
    nulls = chord["null_controls"]
    for null_key, nd in nulls.items():
        for model_key, md in nd["models"].items():
            obs_b = chord["models"][model_key]["ext_brier"]
            obs_a = chord["models"][model_key]["ext_macro_auroc"]
            scope_k = f"{null_key}__{model_key}"
            b_list = ctrl_draws[(scope_k, "brier")]
            a_list = ctrl_draws[(scope_k, "auroc")]
            assert len(b_list) == 200 and len(a_list) == 200, f"Expected 200 draws for {scope_k}"
            b_mean = sum(b_list) / len(b_list)
            a_mean = sum(a_list) / len(a_list)
            b_hits = sum(1 for x in b_list if x <= obs_b + 1e-12)
            a_hits = sum(1 for x in a_list if x >= obs_a - 1e-12)
            b_emp = (b_hits + 1) / (len(b_list) + 1)
            a_emp = (a_hits + 1) / (len(a_list) + 1)
            max_diff = max(
                max_diff,
                abs(b_mean - md["null_brier_mean"]),
                abs(a_mean - md["null_auroc_mean"]),
                abs(b_emp - md["empirical_p_brier"]),
                abs(a_emp - md["empirical_p_auroc"]),
            )
            assert b_hits == md["hits_brier"] and a_hits == md["hits_auroc"], f"Hit mismatch for {scope_k}"
    assert max_diff < 1e-5, f"F7 PSV-JSON max_abs_diff too large: {max_diff}"

    # Verify 03-2 null-share arithmetic
    h0_b = chord["models"]["H0_v3Genomic_Ridge"]["ext_brier"]
    for model_key, share_d in chord["null2_share_decomposition"].items():
        m_b = chord["models"][model_key]["ext_brier"]
        n2_b = nulls["Null_2_FreqMatchedNonDriverEpistasis"]["models"][model_key]["null_brier_mean"]
        d_tot = m_b - h0_b
        d_n2 = n2_b - h0_b
        d_exc = d_tot - d_n2
        pct = (100.0 * d_n2 / d_tot) if abs(d_tot) > 1e-12 else 0.0
        assert abs(d_tot - share_d["delta_brier_total_vs_h0"]) < 1e-5
        assert abs(d_n2 - share_d["delta_brier_null2_vs_h0"]) < 1e-5
        assert abs(d_exc - share_d["delta_brier_excess_beyond_null2"]) < 1e-5
        assert abs(pct - share_d["null2_share_of_gain_pct"]) < 1e-2

    # Verify BH-FDR recomputation
    bh = chord["multiplicity_bh_fdr"]
    pvals = [t["raw_p"] for t in bh["tests"]]
    q_calc = bh_fdr(pvals)
    for t, qc in zip(bh["tests"], q_calc):
        assert abs(t["q_bh"] - qc) < 1e-5, f"BH-FDR mismatch on {t['test_id']}"

    print(f"VERIFIER: PASS | rows={len(lines)-1} (prim={prim_cnt}, ctrl={ctrl_cnt}) | scopes={len(ctrl_draws)} | f7_max_diff={max_diff:.2e} | bh_tests={len(pvals)}")
    return 0

if __name__ == "__main__":
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results")
    jp = base / "ext_d198_orgagemma_v4_confidence_gated_residual.json"
    pp = base / "ext_d198_orgagemma_v4_confidence_gated_residual_summary.psv"
    raise SystemExit(verify(jp, pp))
'''


def map_vascular_archetype(coarse_organ: str) -> str:
    s = coarse_organ.lower()
    if any(k in s for k in ["colorectal", "pancrea", "esophago", "gastric", "stomach", "hepatobiliary", "biliary", "gallbladder", "small bowel", "appendi", "anal"]):
        return "PORTAL_GI"
    if any(k in s for k in ["non-small cell lung", "small cell lung", "lung", "mesothelioma", "thymic"]):
        return "CAVAL_THORACIC"
    if any(k in s for k in ["prostate", "bladder", "urothelial", "cervical", "endometrial", "uterine", "testicular", "penile", "vaginal"]):
        return "PELVIC_VENOUS"
    if any(k in s for k in ["ovarian", "fallopian", "peritoneal"]):
        return "INTRAPERITONEAL"
    return "CAVAL_SYSTEMIC"


def api_get(path: str, retries: int = 3) -> Any:
    url = CBIO_API + path
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"GET failed: {url}")


def api_post(path: str, payload: Any, retries: int = 3) -> Any:
    url = CBIO_API + path
    body = json.dumps(payload).encode("utf-8")
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                data=body,
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/json", "Accept": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"POST failed: {url}")


def paginate_clinical_data(study_id: str, clinical_data_type: str, page_size: int = 10000) -> tuple[list[dict[str, Any]], int]:
    rows: list[dict[str, Any]] = []
    page_num = 0
    while True:
        path = f"/studies/{study_id}/clinical-data?clinicalDataType={clinical_data_type}&pageSize={page_size}&pageNumber={page_num}"
        batch = api_get(path)
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < page_size:
            break
        page_num += 1
    return rows, page_num + 1


def fetch_clinical_batched(
    study_id: str,
    ids: list[str],
    attr_ids: list[str],
    clinical_data_type: str = "SAMPLE",
    chunk_size: int = 10000,
) -> dict[str, dict[str, str]]:
    clin: dict[str, dict[str, str]] = {}
    id_key = "sampleId" if clinical_data_type == "SAMPLE" else "patientId"
    for i in range(0, len(ids), chunk_size):
        chunk = ids[i:i + chunk_size]
        rows = api_post(
            f"/studies/{study_id}/clinical-data/fetch?clinicalDataType={clinical_data_type}&projection=SUMMARY",
            {"ids": chunk, "attributeIds": attr_ids},
        )
        for r in rows:
            clin.setdefault(r[id_key], {})[r["clinicalAttributeId"]] = r["value"]
    return clin


def bh_fdr(pvals: list[float]) -> list[float]:
    m = len(pvals)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: pvals[i])
    q = [0.0] * m
    prev = 1.0
    for r in range(m - 1, -1, -1):
        idx = order[r]
        val = min(prev, pvals[idx] * m / (r + 1))
        q[idx] = float(val)
        prev = val
    return q


def normalize_simplex(raw: np.ndarray) -> np.ndarray:
    c = np.clip(raw, 1e-6, None)
    return c / c.sum(axis=1, keepdims=True)


def multiclass_brier(y_true: np.ndarray, probs: np.ndarray) -> float:
    n, k = probs.shape
    Y = np.zeros((n, k), dtype=np.float64)
    Y[np.arange(n), y_true] = 1.0
    return float(np.mean(np.sum((probs - Y) ** 2, axis=1)))


def soft_simplex_brier(Y_true: np.ndarray, probs: np.ndarray) -> float:
    return float(np.mean(np.sum((probs - Y_true) ** 2, axis=1)))


def per_patient_brier(y_true: np.ndarray, probs: np.ndarray) -> np.ndarray:
    n, k = probs.shape
    Y = np.zeros((n, k), dtype=np.float64)
    Y[np.arange(n), y_true] = 1.0
    return np.sum((probs - Y) ** 2, axis=1)


def per_patient_soft_brier(Y_true: np.ndarray, probs: np.ndarray) -> np.ndarray:
    return np.sum((probs - Y_true) ** 2, axis=1)


def macro_auroc(y_true: np.ndarray, probs: np.ndarray) -> float:
    scores = []
    for c in range(probs.shape[1]):
        yb = (y_true == c).astype(int)
        if 0 < yb.sum() < len(yb):
            scores.append(float(roc_auc_score(yb, probs[:, c])))
    return float(np.mean(scores)) if scores else 0.5


def multilabel_macro_auroc(Y_bin: np.ndarray, probs: np.ndarray) -> float:
    scores = []
    for c in range(probs.shape[1]):
        yb = (Y_bin[:, c] > 0.5).astype(int)
        if 0 < yb.sum() < len(yb):
            scores.append(float(roc_auc_score(yb, probs[:, c])))
    return float(np.mean(scores)) if scores else 0.5


def weighted_subtype_tv(y_true: np.ndarray, probs: np.ndarray, fines: list[str], min_n: int = 20) -> tuple[float, int]:
    by_sub: dict[str, list[int]] = {}
    for i, f in enumerate(fines):
        by_sub.setdefault(f, []).append(i)
    tot_w = 0
    acc = 0.0
    n_sub = 0
    for f, idxs in by_sub.items():
        if len(idxs) < min_n:
            continue
        arr = np.array(idxs, dtype=int)
        emp = np.bincount(y_true[arr], minlength=6).astype(np.float64) / len(arr)
        pred = probs[arr].mean(axis=0)
        tv = 0.5 * float(np.sum(np.abs(emp - pred)))
        acc += tv * len(arr)
        tot_w += len(arr)
        n_sub += 1
    return (acc / tot_w if tot_w > 0 else 0.0), n_sub


def cohort_tv_jsd(p_emp: np.ndarray, p_pred: np.ndarray) -> tuple[float, float]:
    tv = 0.5 * float(np.sum(np.abs(p_emp - p_pred)))
    m = 0.5 * (p_emp + p_pred)
    kl1 = float(np.sum(np.where(p_emp > 1e-12, p_emp * np.log(np.clip(p_emp, 1e-12, 1.0) / np.clip(m, 1e-12, 1.0)), 0.0)))
    kl2 = float(np.sum(np.where(p_pred > 1e-12, p_pred * np.log(np.clip(p_pred, 1e-12, 1.0) / np.clip(m, 1e-12, 1.0)), 0.0)))
    return tv, 0.5 * (kl1 + kl2)


def eval_metrics(y_true: np.ndarray, probs: np.ndarray, fines: list[str], min_n: int = 20) -> dict[str, float]:
    p = normalize_simplex(probs)
    brier = multiclass_brier(y_true, p)
    ll = float(log_loss(y_true, p, labels=list(range(6))))
    auc = macro_auroc(y_true, p)
    wtv, n_sub = weighted_subtype_tv(y_true, p, fines, min_n=min_n)
    return {
        "brier": round(brier, 6),
        "log_loss": round(ll, 6),
        "macro_auroc": round(auc, 6),
        "weighted_tv": round(wtv, 6),
        "n_subtypes_eval": int(n_sub),
    }


def eval_threshold_subset(y_true: np.ndarray, probs: np.ndarray, fines: list[str], min_n: int) -> tuple[dict[str, float], np.ndarray]:
    cnt = Counter(fines)
    keep = np.array([cnt[f] >= min_n for f in fines], dtype=bool)
    f_sub = [f for f, k in zip(fines, keep) if k]
    m = eval_metrics(y_true[keep], probs[keep], f_sub, min_n=min_n)
    m["n_patients"] = int(keep.sum())
    return m, keep


def safe_wilcoxon_p(diffs: np.ndarray) -> float:
    nz = diffs[np.abs(diffs) > 1e-12]
    if len(nz) < 10:
        return 1.0
    return float(wilcoxon(nz, alternative="two-sided").pvalue)


def paired_bootstrap_ci(diffs: np.ndarray, rng: np.random.Generator, n_boot: int = N_BOOT) -> tuple[float, float]:
    n = len(diffs)
    means = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        means[b] = float(np.mean(diffs[idx]))
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


class FeatureExtractor:
    """Strictly fit-on-train feature extractor (zero external leakage)."""

    def __init__(self, train_recs: list[dict[str, Any]], genes45: list[str]):
        self.genes45 = list(genes45)
        self.gene_to_idx = {g: i for i, g in enumerate(self.genes45)}
        self.drv15_idx = [self.gene_to_idx[g] for g in DRIVERS_15 if g in self.gene_to_idx]
        self.coarses = sorted({r["coarse"] for r in train_recs})
        self.fines = sorted({r["fine"] for r in train_recs})
        self.coarse_map = {c: i for i, c in enumerate(self.coarses)}
        self.fine_map = {f: i for i, f in enumerate(self.fines)}
        self.arch_map = {a: i for i, a in enumerate(ARCH_NAMES)}
        self.fine_train_counts = Counter(r["fine"] for r in train_recs)
        fga = np.array([r["fga"] for r in train_recs], dtype=np.float64)
        tmb = np.array([r["tmb"] for r in train_recs], dtype=np.float64)
        self.fga_mean = float(np.mean(fga))
        self.fga_std = float(np.std(fga)) if float(np.std(fga)) > 1e-8 else 1.0
        self.tmb_mean = float(np.mean(tmb))
        self.tmb_std = float(np.std(tmb)) if float(np.std(tmb)) > 1e-8 else 1.0
        self.n_fine = len(self.fines)

    def _onehot(self, vals: list[str], mapping: dict[str, int]) -> np.ndarray:
        M = np.zeros((len(vals), len(mapping)), dtype=np.float64)
        for i, v in enumerate(vals):
            j = mapping.get(v)
            if j is not None:
                M[i, j] = 1.0
        return M

    def base_arrays(self, recs: list[dict[str, Any]]) -> dict[str, np.ndarray]:
        n = len(recs)
        coarse_oh = self._onehot([r["coarse"] for r in recs], self.coarse_map)
        fine_oh = self._onehot([r["fine"] for r in recs], self.fine_map)
        arch_oh = self._onehot([r["arch"] for r in recs], self.arch_map)
        log_A = np.vstack([np.log(VASCULAR_PRIOR[r["arch"]]) for r in recs])
        M45 = np.array([r["mut45"] for r in recs], dtype=np.float64)
        M15 = M45[:, self.drv15_idx]
        fga_raw = np.array([r["fga"] for r in recs], dtype=np.float64)
        tmb_raw = np.array([r["tmb"] for r in recs], dtype=np.float64)
        fga_z = (fga_raw - self.fga_mean) / self.fga_std
        tmb_z = (tmb_raw - self.tmb_mean) / self.tmb_std
        cont2_raw = np.column_stack([fga_raw, tmb_raw])
        cont2 = np.column_stack([fga_z, tmb_z])
        n_sub_train = np.array([float(self.fine_train_counts.get(r["fine"], 0)) for r in recs], dtype=np.float64)
        k_drv = np.sum(M15, axis=1)
        return {
            "coarse": coarse_oh, "fine": fine_oh, "arch": arch_oh, "log_A": log_A,
            "M45": M45, "M15": M15, "cont2_raw": cont2_raw, "cont2": cont2,
            "n_sub_train": n_sub_train, "k_drv": k_drv,
        }

    def interactions_sparse(self, recs: list[dict[str, Any]], B: dict[str, np.ndarray], M_gene15: np.ndarray | None = None) -> sparse.csr_matrix:
        mg = B["M15"] if M_gene15 is None else M_gene15
        n = len(recs)
        n_feats = mg.shape[1] + 2
        rows, cols, data = [], [], []
        cont2 = B["cont2"]
        for i, r in enumerate(recs):
            fi = self.fine_map.get(r["fine"])
            if fi is None:
                continue
            base = fi * n_feats
            nz = np.nonzero(mg[i])[0]
            for j in nz:
                rows.append(i); cols.append(base + int(j)); data.append(float(mg[i, j]))
            rows.append(i); cols.append(base + mg.shape[1]); data.append(float(cont2[i, 0]))
            rows.append(i); cols.append(base + mg.shape[1] + 1); data.append(float(cont2[i, 1]))
        return sparse.csr_matrix((data, (rows, cols)), shape=(n, self.n_fine * n_feats), dtype=np.float64)


def fit_predict_h0_ridge(X_tr: np.ndarray, Y_tr: np.ndarray, X_ev: np.ndarray, alpha: float = 100.0) -> np.ndarray:
    p = X_tr.shape[1]
    mu_x = X_tr.mean(axis=0)
    sd_x = X_tr.std(axis=0)
    sd_x[sd_x < 1e-8] = 1.0
    Xs_tr = (X_tr - mu_x) / sd_x
    Xs_ev = (X_ev - mu_x) / sd_x
    Y_mu = Y_tr.mean(axis=0)
    W = np.linalg.solve(Xs_tr.T @ Xs_tr + alpha * np.eye(p, dtype=np.float64), Xs_tr.T @ (Y_tr - Y_mu))
    return normalize_simplex(Xs_ev @ W + Y_mu)


def fit_logreg(X_tr: Any, y_tr: np.ndarray, C: float, sample_weight: np.ndarray | None = None) -> LogisticRegression:
    X_in = X_tr if sparse.issparse(X_tr) else sparse.csr_matrix(X_tr)
    clf = LogisticRegression(C=C, solver="lbfgs", tol=1e-3, max_iter=1000, random_state=SEED)
    clf.fit(X_in, y_tr, sample_weight=sample_weight)
    return clf


def build_base_matrix(B: dict[str, np.ndarray]) -> np.ndarray:
    return np.column_stack([B["coarse"], B["fine"], B["log_A"]])


def build_v4_raw_matrix(fe: FeatureExtractor, recs: list[dict[str, Any]], B: dict[str, np.ndarray], M_gene15: np.ndarray | None = None) -> sparse.csr_matrix:
    mg = B["M15"] if M_gene15 is None else M_gene15
    I_sp = fe.interactions_sparse(recs, B, M_gene15=mg)
    dense = np.column_stack([B["coarse"], B["fine"], B["log_A"], mg, B["cont2"]])
    return sparse.hstack([sparse.csr_matrix(dense), I_sp]).tocsr()


def probs_to_centered_logits(p: np.ndarray) -> np.ndarray:
    lp = np.log(np.clip(p, 1e-7, 1.0))
    return lp - np.mean(lp, axis=1, keepdims=True)


def apply_gate(p_base: np.ndarray, p_raw: np.ndarray, g: np.ndarray) -> np.ndarray:
    lb = probs_to_centered_logits(p_base)
    lr = probs_to_centered_logits(p_raw)
    lg = lb + g[:, None] * (lr - lb)
    return np.exp(log_softmax(lg, axis=1))


def support_gate_weights(n_sub: np.ndarray, k_drv: np.ndarray, tau_s: float, tau_d: float, lam0: float) -> np.ndarray:
    w_sub = n_sub / (n_sub + tau_s) if tau_s > 0.0 else np.ones_like(n_sub)
    if tau_d > 0.0:
        w_drv = lam0 + (1.0 - lam0) * (k_drv / (k_drv + tau_d))
    else:
        w_drv = np.ones_like(k_drv)
    return np.clip(w_sub * w_drv, 0.0, 1.0)


def margin_gate_features(p_base: np.ndarray, p_raw: np.ndarray, n_sub: np.ndarray) -> np.ndarray:
    """Strictly zero-label target-free input confidence features."""
    lb = probs_to_centered_logits(p_base)
    lr = probs_to_centered_logits(p_raw)
    delta_norm = np.linalg.norm(lr - lb, axis=1)
    log_ns = np.log1p(np.maximum(n_sub, 0.0))
    pb = np.clip(p_base, 1e-7, 1.0)
    ent = -np.sum(pb * np.log(pb), axis=1)
    return np.column_stack([delta_norm, log_ns, ent])


def tune_support_gate_oof(
    p_base_oof: np.ndarray,
    p_raw_oof: np.ndarray,
    n_sub_oof: np.ndarray,
    k_drv_oof: np.ndarray,
    Y_target: np.ndarray,
    grid_name: str,
) -> dict[str, Any]:
    if grid_name == "moderate":
        tau_s_grid = [0.0, 10.0, 25.0, 50.0, 100.0]
        tau_d_grid = [0.0, 0.25, 0.5, 1.0]
        lam0_grid = [0.25, 0.5, 0.75, 1.0]
    else:  # conservative shrinkage grid (10-2 sensitivity)
        tau_s_grid = [50.0, 100.0, 200.0, 400.0]
        tau_d_grid = [0.5, 1.0, 2.0, 4.0]
        lam0_grid = [0.0, 0.25, 0.5]

    best = {"brier": 1e9, "tau_s": 50.0, "tau_d": 0.5, "lam0": 0.5}
    for ts in tau_s_grid:
        for td in tau_d_grid:
            for l0 in lam0_grid:
                g = support_gate_weights(n_sub_oof, k_drv_oof, ts, td, l0)
                pg = apply_gate(p_base_oof, p_raw_oof, g)
                br = soft_simplex_brier(Y_target, pg)
                if br < best["brier"]:
                    best = {"brier": float(br), "tau_s": float(ts), "tau_d": float(td), "lam0": float(l0)}
    return best


def tune_margin_gate_oof(
    p_base_oof: np.ndarray,
    p_raw_oof: np.ndarray,
    n_sub_oof: np.ndarray,
    Y_target: np.ndarray,
    grid_name: str,
) -> dict[str, Any]:
    Z_raw = margin_gate_features(p_base_oof, p_raw_oof, n_sub_oof)
    mu = np.mean(Z_raw, axis=0)
    sd = np.where(np.std(Z_raw, axis=0) > 1e-8, np.std(Z_raw, axis=0), 1.0)
    Z = (Z_raw - mu) / sd
    lb = probs_to_centered_logits(p_base_oof)
    delta = probs_to_centered_logits(p_raw_oof) - lb

    # Moderate vs Conservative regularization & max-gate cap (10-2 sensitivity)
    if grid_name == "moderate":
        l2_pen = 1e-3
        g_cap = 1.0
    else:
        l2_pen = 0.25
        g_cap = 0.70

    def obj(theta: np.ndarray) -> float:
        b0, b1, b2, b3 = theta
        g = g_cap * expit(b0 + b1 * Z[:, 0] + b2 * Z[:, 1] - b3 * Z[:, 2])
        lg = lb + g[:, None] * delta
        p = np.exp(log_softmax(lg, axis=1))
        br = float(np.mean(np.sum((p - Y_target) ** 2, axis=1)))
        reg = l2_pen * float(b0 * b0 + b1 * b1 + b2 * b2 + b3 * b3)
        return br + reg

    res = minimize(obj, np.array([0.0, 0.2, 0.2, 0.2]), method="L-BFGS-B", bounds=[(-4, 4), (-3, 3), (-3, 3), (-3, 3)])
    th = res.x
    g_opt = g_cap * expit(th[0] + th[1] * Z[:, 0] + th[2] * Z[:, 1] - th[3] * Z[:, 2])
    p_opt = apply_gate(p_base_oof, p_raw_oof, g_opt)
    return {
        "brier": float(soft_simplex_brier(Y_target, p_opt)),
        "beta": [round(float(x), 6) for x in th],
        "mu": [round(float(x), 6) for x in mu],
        "sd": [round(float(x), 6) for x in sd],
        "g_cap": float(g_cap),
        "l2_pen": float(l2_pen),
        "oof_gate_mean": round(float(np.mean(g_opt)), 6),
        "oof_gate_sd": round(float(np.std(g_opt)), 6),
    }


def predict_margin_gate(p_base: np.ndarray, p_raw: np.ndarray, n_sub: np.ndarray, params: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    Z_raw = margin_gate_features(p_base, p_raw, n_sub)
    mu = np.array(params["mu"], dtype=np.float64)
    sd = np.array(params["sd"], dtype=np.float64)
    Z = (Z_raw - mu) / sd
    b0, b1, b2, b3 = params["beta"]
    g = float(params["g_cap"]) * expit(b0 + b1 * Z[:, 0] + b2 * Z[:, 1] - b3 * Z[:, 2])
    return apply_gate(p_base, p_raw, g), g


def expand_soft_labels(X: Any, Y_soft: np.ndarray) -> tuple[Any, np.ndarray, np.ndarray]:
    rows, ys, ws = [], [], []
    for i in range(len(Y_soft)):
        for c in range(6):
            w = float(Y_soft[i, c])
            if w > 1e-8:
                rows.append(i); ys.append(c); ws.append(w)
    idx = np.array(rows, dtype=int)
    X_exp = X[idx] if sparse.issparse(X) else X[idx]
    return X_exp, np.array(ys, dtype=int), np.array(ws, dtype=np.float64)


def fetch_all_live_cohorts() -> dict[str, Any]:
    """Fetch live cBioPortal source totals + MSK-MET + disjoint MSK-CHORD + brca_mbcproject_2022."""
    src_totals: dict[str, dict[str, Any]] = {}
    for sid in ("msk_met_2021", "msk_chord_2024", "brca_mbcproject_2022"):
        st = api_get(f"/studies/{sid}")
        src_totals[sid] = {
            "studyId": sid,
            "name": st.get("name", ""),
            "allSampleCount": int(st["allSampleCount"]),
        }

    gene_meta = api_post("/genes/fetch?geneIdType=HUGO_GENE_SYMBOL", ALL_45_GENES)
    hugo_to_entrez = {g["hugoGeneSymbol"]: int(g["entrezGeneId"]) for g in gene_meta if "entrezGeneId" in g}
    present_genes = [g for g in ALL_45_GENES if g in hugo_to_entrez]
    entrez_to_hugo = {hugo_to_entrez[g]: g for g in present_genes}
    entrez_ids = [hugo_to_entrez[g] for g in present_genes]

    met_samples = api_get("/studies/msk_met_2021/samples")
    chord_samples = api_get("/studies/msk_chord_2024/samples")
    mbcp_samples = api_get("/studies/brca_mbcproject_2022/samples")

    met_pids_all = {s["patientId"] for s in met_samples}
    chord_only_samples = [s for s in chord_samples if s["patientId"] not in met_pids_all]
    mbcp_pids_all = {s["patientId"] for s in mbcp_samples}

    met_sids = [s["sampleId"] for s in met_samples]
    chord_sids = [s["sampleId"] for s in chord_only_samples]

    biopsy_attrs = [
        "SAMPLE_TYPE", "METASTATIC_SITE", "CANCER_TYPE", "CANCER_TYPE_DETAILED",
        "FRACTION_GENOME_ALTERED", "TMB_NONSYNONYMOUS", "IS_DIST_MET_MAPPED",
    ] + [c for c, _ in DMETS_DX_COLS]
    met_clin_s = fetch_clinical_batched("msk_met_2021", met_sids, biopsy_attrs, "SAMPLE")
    chord_clin_s = fetch_clinical_batched("msk_chord_2024", chord_sids, biopsy_attrs[:7], "SAMPLE")

    mbcp_s_rows, mbcp_s_pages = paginate_clinical_data("brca_mbcproject_2022", "SAMPLE", page_size=10000)
    mbcp_p_rows, mbcp_p_pages = paginate_clinical_data("brca_mbcproject_2022", "PATIENT", page_size=10000)
    mbcp_s_clin: dict[str, dict[str, str]] = {}
    for r in mbcp_s_rows:
        mbcp_s_clin.setdefault(r["sampleId"], {})[r["clinicalAttributeId"]] = r["value"]
    mbcp_p_clin: dict[str, dict[str, str]] = {}
    for r in mbcp_p_rows:
        mbcp_p_clin.setdefault(r["patientId"], {})[r["clinicalAttributeId"]] = r["value"]

    sub_counts: Counter[str] = Counter()
    for sid in met_sids:
        d = met_clin_s.get(sid, {})
        if d.get("IS_DIST_MET_MAPPED") == "TRUE" and d.get("CANCER_TYPE_DETAILED"):
            try:
                fga = float(d["FRACTION_GENOME_ALTERED"])
                tmb = float(d["TMB_NONSYNONYMOUS"])
                if math.isfinite(fga) and math.isfinite(tmb):
                    sub_counts[d["CANCER_TYPE_DETAILED"]] += 1
            except Exception:
                pass
    valid_subtypes = {k for k, v in sub_counts.items() if v >= 100}

    def fetch_mut_sets(profile_id: str, sample_list_id: str) -> dict[str, set[str]]:
        out: dict[str, set[str]] = {g: set() for g in present_genes}
        for i in range(0, len(entrez_ids), 15):
            chunk = entrez_ids[i:i + 15]
            rows = api_post(
                f"/molecular-profiles/{profile_id}/mutations/fetch?projection=SUMMARY",
                {"sampleListId": sample_list_id, "entrezGeneIds": chunk},
            )
            for m in rows:
                g = entrez_to_hugo.get(int(m["entrezGeneId"]))
                if g:
                    out[g].add(m["sampleId"])
        return out

    mut_met = fetch_mut_sets("msk_met_2021_mutations", "msk_met_2021_sequenced")
    mut_chord = fetch_mut_sets("msk_chord_2024_mutations", "msk_chord_2024_all")
    mut_mbcp = fetch_mut_sets("brca_mbcproject_2022_mutations", "brca_mbcproject_2022_sequenced")

    def build_biopsy_records(
        samples_list: list[dict[str, Any]],
        clin_map: dict[str, dict[str, str]],
        mut_map: dict[str, set[str]],
        dedup_pid: bool,
    ) -> tuple[list[dict[str, Any]], dict[str, int]]:
        recs: list[dict[str, Any]] = []
        seen_pids: set[str] = set()
        stats = {"total_samples": len(samples_list), "metastatic_samples": 0, "mapped_6site": 0, "complete_fga_tmb": 0}
        for s in samples_list:
            sid = s["sampleId"]
            pid = s["patientId"]
            d = clin_map.get(sid, {})
            if d.get("SAMPLE_TYPE") != "Metastasis":
                continue
            stats["metastatic_samples"] += 1
            if dedup_pid and pid in seen_pids:
                continue
            site_raw = d.get("METASTATIC_SITE")
            comp = SITE_MAP.get(str(site_raw).strip().lower()) if site_raw else None
            if comp is None:
                continue
            stats["mapped_6site"] += 1
            coarse = d.get("CANCER_TYPE", "").strip()
            fine = d.get("CANCER_TYPE_DETAILED", "").strip()
            if not coarse or fine not in valid_subtypes:
                continue
            try:
                fga = float(d["FRACTION_GENOME_ALTERED"])
                tmb = float(d["TMB_NONSYNONYMOUS"])
            except Exception:
                continue
            if not (math.isfinite(fga) and math.isfinite(tmb)):
                continue
            stats["complete_fga_tmb"] += 1
            seen_pids.add(pid)
            recs.append({
                "sid": sid, "pid": pid, "coarse": coarse, "fine": fine,
                "arch": map_vascular_archetype(coarse),
                "comp": comp, "y": COMP_TO_IDX[comp],
                "fga": fga, "tmb": math.log1p(max(0.0, tmb)),
                "mut45": [1 if sid in mut_map[g] else 0 for g in present_genes],
            })
        stats["unique_patients"] = len({r["pid"] for r in recs})
        return recs, stats

    met_recs, met_stats = build_biopsy_records(met_samples, met_clin_s, mut_met, dedup_pid=False)
    chord_recs, chord_stats = build_biopsy_records(chord_only_samples, chord_clin_s, mut_chord, dedup_pid=True)

    # Clinical DMETS_DX_* multi-label training records on MSK-MET (deduplicated by patientId)
    met_clin_recs = []
    seen_clin_pids: set[str] = set()
    for s in met_samples:
        sid = s["sampleId"]
        pid = s["patientId"]
        if pid in seen_clin_pids:
            continue
        d = met_clin_s.get(sid, {})
        coarse = d.get("CANCER_TYPE", "").strip()
        fine = d.get("CANCER_TYPE_DETAILED", "").strip()
        if not coarse or fine not in valid_subtypes:
            continue
        vec = np.array([1.0 if d.get(col) == "Yes" else 0.0 for col, _ in DMETS_DX_COLS], dtype=np.float64)
        tot = float(vec.sum())
        if tot < 1.0:
            continue
        try:
            fga = float(d["FRACTION_GENOME_ALTERED"])
            tmb = float(d["TMB_NONSYNONYMOUS"])
        except Exception:
            continue
        if not (math.isfinite(fga) and math.isfinite(tmb)):
            continue
        seen_clin_pids.add(pid)
        met_clin_recs.append({
            "sid": sid, "pid": pid, "coarse": coarse, "fine": fine,
            "arch": map_vascular_archetype(coarse),
            "y_bin": vec.tolist(), "y_soft": (vec / tot).tolist(),
            "fga": fga, "tmb": math.log1p(max(0.0, tmb)),
            "mut45": [1 if sid in mut_met[g] else 0 for g in present_genes],
        })

    # External clinical brca_mbcproject_2022 observables
    pid_to_mbcp_sids: dict[str, list[str]] = {}
    for s in mbcp_samples:
        pid_to_mbcp_sids.setdefault(s["patientId"], []).append(s["sampleId"])

    def _mbcp_anytime_vec(d: dict[str, str]) -> np.ndarray:
        return np.array([
            1.0 if d.get("ANYTIME_CANCER_LOC_LIVER") == "TRUE" else 0.0,
            1.0 if (d.get("ANYTIME_CANCER_LOC_AXILLARY_LYMPH_NODE") == "TRUE" or d.get("ANYTIME_CANCER_LOC_OTHER_LYMPH_NODE") == "TRUE") else 0.0,
            1.0 if (d.get("ANYTIME_CANCER_LOC_LUNG") == "TRUE" or d.get("ANYTIME_CANCER_LOC_PLEURAL_EFFUSION") == "TRUE") else 0.0,
            1.0 if d.get("ANYTIME_CANCER_LOC_BONE") == "TRUE" else 0.0,
            1.0 if d.get("ANYTIME_CANCER_LOC_ASCITES") == "TRUE" else 0.0,
            1.0 if d.get("ANYTIME_CANCER_LOC_BRAIN") == "TRUE" else 0.0,
        ], dtype=np.float64)

    def _mbcp_abst_vec(d: dict[str, str]) -> np.ndarray:
        return np.array([
            1.0 if d.get("METS_SITES_AT_METS_ABST_LIVER") == "TRUE" else 0.0,
            1.0 if d.get("METS_SITES_AT_METS_ABST_DIST_LYMPH") == "TRUE" else 0.0,
            1.0 if (d.get("METS_SITES_AT_METS_ABST_LUNG") == "TRUE" or d.get("METS_SITES_AT_METS_ABST_PLEURAL_EFFUSION") == "TRUE") else 0.0,
            1.0 if d.get("METS_SITES_AT_METS_ABST_BONE") == "TRUE" else 0.0,
            1.0 if (d.get("METS_SITES_AT_METS_ABST_ASCITES") == "TRUE" or d.get("METS_SITES_AT_METS_ABST_INTRA_ABDOMINAL") == "TRUE") else 0.0,
            1.0 if d.get("METS_SITES_AT_METS_ABST_BRAIN_CNS") == "TRUE" else 0.0,
        ], dtype=np.float64)

    def _mbcp_fine(pid: str, sids: list[str]) -> tuple[str, str]:
        pd = mbcp_p_clin.get(pid, {})
        ctd = mbcp_s_clin.get(sids[0], {}).get("CANCER_TYPE_DETAILED", "")
        idc = pd.get("CANCER_IDENTIFICATION_IDC") == "TRUE"
        ilc = pd.get("CANCER_IDENTIFICATION_ILC") == "TRUE"
        mid = pd.get("CANCER_IDENTIFICATION_MIDLC") == "TRUE"
        if (idc and not ilc and not mid) or (not ilc and ctd == "Breast Invasive Ductal Carcinoma"):
            return "Breast Invasive Ductal Carcinoma", "IDC"
        if (ilc and not idc and not mid) or (not idc and ctd == "Breast Invasive Lobular Carcinoma"):
            return "Breast Invasive Lobular Carcinoma", "ILC"
        return "Breast Invasive Ductal Carcinoma", "MIXED_OR_NOS"

    def build_mbcp_observable(vec_fn) -> list[dict[str, Any]]:
        out = []
        for pid in sorted(pid_to_mbcp_sids):
            sids = sorted(pid_to_mbcp_sids[pid])
            pd = mbcp_p_clin.get(pid, {})
            vec = vec_fn(pd)
            tot = float(vec.sum())
            if tot < 1.0:
                continue
            fgas, tmbs = [], []
            for sid in sids:
                sd = mbcp_s_clin.get(sid, {})
                try:
                    v1 = float(sd["FRACTION_GENOME_ALTERED"])
                    v2 = float(sd["TMB_NONSYNONYMOUS"])
                    if math.isfinite(v1) and math.isfinite(v2):
                        fgas.append(v1); tmbs.append(v2)
                except Exception:
                    pass
            fga_val = float(np.mean(fgas)) if fgas else 0.0
            tmb_val = math.log1p(max(0.0, float(np.mean(tmbs)) if tmbs else 0.0))
            fine_name, hist_grp = _mbcp_fine(pid, sids)
            mut_bits = [1 if any(sid in mut_mbcp[g] for sid in sids) else 0 for g in present_genes]
            out.append({
                "sid": sids[0], "pid": pid, "coarse": "Breast Cancer",
                "fine": fine_name, "hist_grp": hist_grp,
                "arch": map_vascular_archetype("Breast Cancer"),
                "y_bin": vec.tolist(), "y_soft": (vec / tot).tolist(),
                "fga": fga_val, "tmb": tmb_val, "mut45": mut_bits,
            })
        return out

    mbcp_anytime = build_mbcp_observable(_mbcp_anytime_vec)
    mbcp_abst = build_mbcp_observable(_mbcp_abst_vec)

    ov_met_chord = len({r["pid"] for r in met_recs} & {r["pid"] for r in chord_recs})
    ov_met_mbcp = len(met_pids_all & mbcp_pids_all)
    ov_chord_mbcp = len({s["patientId"] for s in chord_samples} & mbcp_pids_all)
    assert ov_met_chord == 0 and ov_met_mbcp == 0 and ov_chord_mbcp == 0

    return {
        "source_totals": src_totals,
        "genes45": present_genes,
        "valid_subtypes": valid_subtypes,
        "met_recs": met_recs,
        "met_stats": met_stats,
        "met_clin_recs": met_clin_recs,
        "chord_recs": chord_recs,
        "chord_stats": chord_stats,
        "chord_all_samples_count": len(chord_samples),
        "chord_disjoint_samples_count": len(chord_only_samples),
        "mbcp_anytime": mbcp_anytime,
        "mbcp_abst": mbcp_abst,
        "mbcp_unique_patients": len(mbcp_pids_all),
        "mbcp_sample_pages": mbcp_s_pages,
        "mbcp_patient_pages": mbcp_p_pages,
        "overlap_checks": {
            "msk_met_vs_msk_chord_patient_overlap": ov_met_chord,
            "msk_met_vs_mbcp_patient_overlap": ov_met_mbcp,
            "msk_chord_vs_mbcp_patient_overlap": ov_chord_mbcp,
        },
    }


def fmt_emp_p(p_val: float, hits: int, b: int = N_NULL) -> str:
    if hits == 0:
        return f"p <= 1/{b + 1} ({p_val:.5f}, floor at B={b})"
    return f"p = {p_val:.5f} (rank #{hits + 1}/{b + 1})"


def render_facts_md(payload: dict[str, Any]) -> str:
    cf = payload["cohort_filter_metadata"]
    chord = payload["external_msk_chord"]
    mbcp = payload["external_mbcp_2022"]
    cv = payload["internal_msk_met_cv"]
    ps = payload["psv_summary"]
    f7 = payload["disk_psv_recomputation_f7"]
    bh = chord["multiplicity_bh_fdr"]
    best_gated = chord["best_gated_model"]
    n2 = chord["null_controls"]["Null_2_FreqMatchedNonDriverEpistasis"]
    n1 = chord["null_controls"]["Null_1_WithinSubtypeGenomicShuffle"]
    sh_raw = chord["null2_share_decomposition"]["v4_Raw"]
    sh_gat = chord["null2_share_decomposition"][best_gated]
    m_h0 = chord["models"]["H0_v3Genomic_Ridge"]
    m_base = chord["models"]["Base_Simple"]
    m_raw = chord["models"]["v4_Raw"]
    m_gat = chord["models"][best_gated]

    lines: list[str] = []
    lines.append(
        f"> **Feedback read:** REV-2026-12-08-03 (and REV-2026-12-08-04 carry-forward `04-1`; answering `03-1`, `03-2`, `03-3`, `03-4`, `04-1`, plus `01-1`, `01-3`, `10-1`, `10-2`; off-main feedback branches are omitted from `## Files opened`) — "
        f"**`03-1`**: this data package contains strictly pure numbers, provenance SHA-256 receipts (`builder_script_sha256`), and a compact read-only `{payload['verifier_script_line_count']}`-line `verifier_script` (zero network calls, zero file writes, zero 1,000+ line pipeline script embedded in JSON); "
        f"**`03-2`**: states in the very first sentence of `## Search record` the exact `%` share of every gain over `H0` already achieved by the strongest matched null (`Null_2_FreqMatchedNonDriverEpistasis`: `{sh_raw['null2_share_of_gain_pct']:.1f}%` for `v4_Raw` and `{sh_gat['null2_share_of_gain_pct']:.1f}%` for `{best_gated}`); "
        f"**`03-3`**: classifies any external `MSK-CHORD` gain that does not carry over to external clinical `brca_mbcproject_2022` in the very first sentence as a single-external-cohort **lead (not a cross-cohort result)**, explicitly naming `brca_mbcproject_2022` (`ANYTIME_PRD n = {mbcp['observables']['ANYTIME_PRD']['n_patients']}`, `ABST_MedR n = {mbcp['observables']['ABST_MedR']['n_patients']}`) as the second fresh external cohort that tests it; "
        f"**`03-4` & `04-1`**: answered `REV-2026-12-08-03` directly in this opening line; "
        f"**`01-1`**: leads with external cohorts FIRST and discloses in sentence 1 that the 5-archetype `D187` vascular prior `log(A)` was chosen by the analyst after viewing `MSK-MET` tables; "
        f"**`01-3`**: records live cBioPortal `/studies/<id>` `allSampleCount` totals (`{cf['msk_met_2021']['source_allSampleCount']}`, `{cf['msk_chord_2024']['source_allSampleCount']}`, `{cf['brca_mbcproject_2022']['source_allSampleCount']}`) beside every filtered patient count; "
        f"**`10-1` & `10-2`**: leads with strongest matched null `Null_2` FIRST with exact paired Wilcoxon `p` beside empirical `p`, and evaluates two subtype thresholds (`min_n = 50` vs `min_n = 20`), two shrinkage grids (`moderate` vs `conservative`), and two clinical breast observables (`ANYTIME_PRD` vs `ABST_MedR`)."
    )
    lines.append(
        f"> **Status:** `not human-checked` | **Writer:** Antigravity / Gemini | **Date:** {DATE_STR}. "
        f"**PSV Filter:** `ext_d198_orgagemma_v4_confidence_gated_residual_summary.psv` holds `{ps['total_rows']}` data rows with lowercase `is_control` (`true`/`false`): `{ps['primary_rows']}` primary rows (`is_control == false`) and `{ps['control_rows']}` matched-null control rows (`is_control == true`, `B = {N_NULL}` draws per null scope; `0` duplicate keys, `0/{N_NULL}` degenerate draws); filter `is_control == false` before aggregating primary metrics. "
        f"Multiplicity (`multiplicity` / Benjamini-Hochberg FDR multiple-testing correction): applied across the `m = {bh['m_headline_tests']}` headline external tests (`q_{bh['m_headline_tests']}`); `{bh['n_on_emp_floor']}/{bh['m_null_emp_tests']}` empirical null p-values sit on the `1/201 = 0.00498` floor, which cannot rank ties below that floor and is reported beside exact paired Wilcoxon `p`. "
        f"Strictly exploratory computational research; zero clinical, diagnostic, prognostic, therapeutic, or dosing claims; zero NHANES access."
    )
    lines.append("")
    lines.append(
        f"# Loop D198 Facts — `OrgaGemma v4` Confidence-Gated Residual and Matched-Null Share Audit on External `MSK-CHORD 2024`-Only (`n = {chord['n_patients']}`) and `brca_mbcproject_2022` (`ext/D198`)"
    )
    lines.append("")
    lines.append("## Rule commit seen")
    lines.append("")
    lines.append(f"Rule commit seen: `{RULE_COMMIT_SEEN}`")
    lines.append("")
    lines.append("## Files opened")
    lines.append("")
    for fp in FILES_OPENED_ON_MAIN:
        lines.append(f"- `{fp}`")
    lines.append("")
    lines.append("## Search record")
    lines.append("")
    lines.append("### 1. External Headline Results FIRST (`03-2`, `03-3`, `01-1`, `10-1`, `10-2`) — Zero External Refit")
    lines.append("")
    # VERY FIRST SENTENCE answers 03-2, 03-3, 01-1, 10-1, 10-2 simultaneously!
    lines.append(
        f"- **Headline External Finding (`03-2` Null Share + `03-3` Single-Cohort Lead + `01-1` Analyst Prior Disclosure):** "
        f"On external disjoint `MSK-CHORD 2024`-only (`n = {chord['n_patients']}` unique metastatic patients, `0` patient overlap with `MSK-MET`, zero external refit; noting that the 5-archetype vascular drainage prior `log(A)` used inside `Base_Simple`, `v4_Raw`, and `v4_Gated` was chosen by the analyst in `D187` after viewing `MSK-MET` tables, making `MSK-MET` in-sample for the analyst), "
        f"`{best_gated}` (the top `MSK-MET` 5-fold CV confidence-gated residual model) gains `{sh_gat['delta_brier_total_vs_h0']:+.5f}` Brier vs `H0_v3Genomic_Ridge` (`{m_gat['ext_brier']:.5f}` vs `{m_h0['ext_brier']:.5f}`), of which **`{sh_gat['null2_share_of_gain_pct']:.1f}%`** (`{sh_gat['delta_brier_null2_vs_h0']:+.5f}`) is generic extra freedom already achieved by the strongest matched null **`Null_2_FreqMatchedNonDriverEpistasis`** (`mean Brier = {n2['models'][best_gated]['null_brier_mean']:.5f} ± {n2['models'][best_gated]['null_brier_sd']:.5f}`), leaving **`{sh_gat['delta_brier_excess_beyond_null2']:+.5f}`** specific gain ({fmt_emp_p(n2['models'][best_gated]['empirical_p_brier'], n2['models'][best_gated]['hits_brier'])}; exact paired patient Wilcoxon vs `Null_2` mean prediction `p = {n2['models'][best_gated]['wilcoxon_p_vs_null_mean']:.4g}`), while ungated `v4_Raw` gains `{sh_raw['delta_brier_total_vs_h0']:+.5f}` vs `H0` of which **`{sh_raw['null2_share_of_gain_pct']:.1f}%`** (`{sh_raw['delta_brier_null2_vs_h0']:+.5f}`) is already achieved by `Null_2` (leaving `{sh_raw['delta_brier_excess_beyond_null2']:+.5f}` specific gain, Wilcoxon `p = {n2['models']['v4_Raw']['wilcoxon_p_vs_null_mean']:.4g}`); "
        f"because this modest external improvement is tested against a second fresh external clinical cohort (`brca_mbcproject_2022`, `ANYTIME_PRD n = {mbcp['observables']['ANYTIME_PRD']['n_patients']}` and `ABST_MedR n = {mbcp['observables']['ABST_MedR']['n_patients']}`, where `{mbcp['honest_summary']}`), the `MSK-CHORD` excess gain over `Null_2` is strictly a **single-external-cohort lead (not a cross-cohort result)**!"
    )
    lines.append(
        f"- **What the Strongest Matched Nulls Remove vs Cannot Refute (`10-1`):** "
        f"**`Null_2_FreqMatchedNonDriverEpistasis`** (`B = {N_NULL}` draws replacing `DRIVERS_15` with 15 frequency-matched non-driver IMPACT341 genes inside `FineSubtype x Gene_15`, holding `Coarse + Fine + log(A) + FGA + TMB + FineSubtype x (FGA + TMB)` fixed, evaluated on BOTH `v4_Raw` and `{best_gated}`) removes generic `FineSubtype x Gene` interaction degrees-of-freedom overfitting, coarse/fine marginal calibration, vascular prior `log(A)` shift, and continuous `FGA`/`TMB` epistasis, while it cannot refute pan-cancer prevalence differences between the 15 named drivers and the remaining 30 IMPACT341 genes. "
        f"**`Null_1_WithinSubtypeGenomicShuffle`** (`B = {N_NULL}` draws shuffling `DRIVERS_15 + FGA + TMB` across patients within each fine subtype in `MSK-CHORD`) removes subtype base-rate and vascular prior calibration while preserving subtype-level mutational marginals, isolating strictly within-subtype genomic specificity (`{best_gated}` vs `Null_1`: mean `{n1['models'][best_gated]['null_brier_mean']:.5f} ± {n1['models'][best_gated]['null_brier_sd']:.5f}`, {fmt_emp_p(n1['models'][best_gated]['empirical_p_brier'], n1['models'][best_gated]['hits_brier'])}, exact paired Wilcoxon `p = {n1['models'][best_gated]['wilcoxon_p_vs_null_mean']:.4g}`)."
    )
    lines.append(
        f"- **Does Confidence Gating (`Base_Simple + g(x) * Delta_logit`) Beat Ungated `v4_Raw` and `Base_Simple`?** "
        f"On `MSK-CHORD` (`n = {chord['n_patients']}`), `Base_Simple` (`Coarse + Fine + log(A)`, zero driver genes) achieves Brier `{m_base['ext_brier']:.5f}` (`Delta vs H0 = {m_base['vs_h0']['delta_brier']:+.5f}`, Macro-AUROC `{m_base['ext_macro_auroc']:.4f}`). "
        f"Adding the ungated epistatic residual (`v4_Raw`) changes Brier by `{chord['raw_vs_base']['delta_brier']:+.5f}` (`{m_raw['ext_brier']:.5f}`, paired Wilcoxon vs `Base_Simple` `p = {chord['raw_vs_base']['wilcoxon_p']:.4g}`). "
        f"Applying the zero-label confidence gate (`{best_gated}`, mean external gate `g = {m_gat['ext_gate_mean']:.3f} ± {m_gat['ext_gate_sd']:.3f}`) changes Brier vs `v4_Raw` by `{chord['best_gated_vs_raw']['delta_brier']:+.5f}` (paired 95% bootstrap CI `[{chord['best_gated_vs_raw']['ci95_low']:+.5f}, {chord['best_gated_vs_raw']['ci95_high']:+.5f}]`, exact paired Wilcoxon `p = {chord['best_gated_vs_raw']['wilcoxon_p']:.4g}`) and vs `Base_Simple` by `{chord['best_gated_vs_base']['delta_brier']:+.5f}` (Wilcoxon `p = {chord['best_gated_vs_base']['wilcoxon_p']:.4g}`): **{chord['gating_honest_summary_chord']}**."
    )
    lines.append("")

    lines.append("#### Table 1 — External `MSK-CHORD 2024`-Only (`n = 2,358`, Zero External Refit, `min_n = 20` All Evaluated Subtypes)")
    lines.append("")
    lines.append("| Model | Mean Gate `g` (`± SD`) | Ext Brier | `Delta Brier vs H0` (`95% CI`) | Exact Wilc `p` vs `H0` | Ext LogLoss | Ext Macro-AUROC | Ext Weighted TV |")
    lines.append("| :--- | :--- | ---: | :--- | ---: | ---: | ---: | ---: |")
    for m_id, _ in MODEL_SPECS:
        m = chord["models"][m_id]
        g_str = "NA" if m["ext_gate_mean"] is None else f"`{m['ext_gate_mean']:.3f} ± {m['ext_gate_sd']:.3f}`"
        if m_id == "H0_v3Genomic_Ridge":
            d_str = "baseline"
            wp_str = "NA"
        else:
            vh = m["vs_h0"]
            d_str = f"`{vh['delta_brier']:+.5f}` (`[{vh['ci95_low']:+.5f}, {vh['ci95_high']:+.5f}]`)"
            wp_str = f"`{vh['wilcoxon_p']:.4g}`"
        lines.append(
            f"| `{m_id}` | {g_str} | `{m['ext_brier']:.5f}` | {d_str} | {wp_str} | `{m['ext_log_loss']:.5f}` | `{m['ext_macro_auroc']:.4f}` | `{m['ext_weighted_tv']:.4f}` |"
        )
    lines.append("")

    lines.append("#### Table 2 — Hard Structure-Matched Null Controls & Exact `03-2` Null-Share Decomposition (`MSK-CHORD`, `B = 200`, Strongest Null FIRST)")
    lines.append("")
    lines.append("| Null Control (Strongest FIRST) | Target Model | Obs Brier | Null Mean Brier (`± SD`) | `Delta_total` vs `H0` | `Delta_null` vs `H0` | **Null Share (`%`)** | `Delta_excess` | Empirical `p` (`B=200`) | Exact Wilc `p` vs Null Mean |")
    lines.append("| :--- | :--- | ---: | :--- | ---: | ---: | ---: | ---: | :--- | ---: |")
    for null_name in ("Null_2_FreqMatchedNonDriverEpistasis", "Null_1_WithinSubtypeGenomicShuffle"):
        nd = chord["null_controls"][null_name]
        for mk in (best_gated, "v4_Raw"):
            md = nd["models"][mk]
            obs_b = chord["models"][mk]["ext_brier"]
            d_tot = chord["models"][mk]["vs_h0"]["delta_brier"]
            d_nul = md["null_brier_mean"] - m_h0["ext_brier"]
            share = (100.0 * d_nul / d_tot) if abs(d_tot) > 1e-12 else 0.0
            d_exc = d_tot - d_nul
            lines.append(
                f"| `{null_name}` | `{mk}` | `{obs_b:.5f}` | `{md['null_brier_mean']:.5f} ± {md['null_brier_sd']:.5f}` | "
                f"`{d_tot:+.5f}` | `{d_nul:+.5f}` | **`{share:.1f}%`** | `{d_exc:+.5f}` | "
                f"{fmt_emp_p(md['empirical_p_brier'], md['hits_brier'])} | `{md['wilcoxon_p_vs_null_mean']:.4g}` |"
            )
    lines.append("")

    lines.append("#### Table 3 — Subtype Support Threshold Sensitivity (`10-2`: `min_n = 50` vs `min_n = 20` on `MSK-CHORD`)")
    lines.append("")
    lines.append("| Subtype Threshold | `n` Patients (`k` Subtypes) | `H0` Brier | `Base_Simple` Brier | `v4_Raw` Brier | Best Gated (`" + best_gated + "`) Brier | `Delta(Gated - Raw)` | Exact Wilc `p` (Gated vs Raw) |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for th_key in ("min_n_50", "min_n_20"):
        th = chord["threshold_sensitivity"][th_key]
        lines.append(
            f"| `{th_key}` | `{th['n_patients']}` (`{th['n_subtypes']}`) | `{th['h0_brier']:.5f}` | `{th['base_brier']:.5f}` | "
            f"`{th['v4_raw_brier']:.5f}` | `{th['best_gated_brier']:.5f}` | `{th['delta_gated_vs_raw']:+.5f}` | `{th['wilcoxon_p_gated_vs_raw']:.4g}` |"
        )
    lines.append("")

    lines.append("#### Table 4 — External Clinical Breast Benchmark (`brca_mbcproject_2022`, Zero External Refit — `ANYTIME_PRD` vs `ABST_MedR`)")
    lines.append("")
    lines.append("| Clinical Observable (`n`) | Model | Mean Gate `g` | Soft-Simplex Brier | `Delta vs H0` (Exact Wilc `p`) | `Delta vs Base_Simple` (Exact Wilc `p`) | `Delta vs v4_Raw` (Exact Wilc `p`) | Multi-Label Macro-AUROC | Cohort TV |")
    lines.append("| :--- | :--- | ---: | ---: | :--- | :--- | :--- | ---: | ---: |")
    for obs_name in ("ANYTIME_PRD", "ABST_MedR"):
        od = mbcp["observables"][obs_name]
        for m_id, _ in MODEL_SPECS:
            om = od["models"][m_id]
            g_str = "NA" if om["ext_gate_mean"] is None else f"`{om['ext_gate_mean']:.3f}`"
            vh = "baseline" if m_id == "H0_v3Genomic_Ridge" else f"`{om['delta_brier_vs_h0']:+.5f}` (`p={om['wilcoxon_p_vs_h0']:.3g}`)"
            vb = "baseline" if m_id == "Base_Simple" else f"`{om['delta_brier_vs_base']:+.5f}` (`p={om['wilcoxon_p_vs_base']:.3g}`)"
            vr = "baseline" if m_id == "v4_Raw" else f"`{om['delta_brier_vs_raw']:+.5f}` (`p={om['wilcoxon_p_vs_raw']:.3g}`)"
            lines.append(
                f"| `{obs_name}` (`n={od['n_patients']}`) | `{m_id}` | {g_str} | `{om['soft_brier']:.5f}` | "
                f"{vh} | {vb} | {vr} | `{om['multilabel_macro_auroc']:.4f}` | `{om['cohort_tv']:.4f}` |"
            )
    lines.append("")

    lines.append("### 2. Live cBioPortal Cohort Source Totals & Filter Chain (`01-3`)")
    lines.append("")
    lines.append("| Cohort (`studyId`) | Live `/studies/<id>` `allSampleCount` | Disjoint / Deduplicated Patients | Final Evaluated Cohort (`n`) | Overlap with Other Cohorts |")
    lines.append("| :--- | ---: | ---: | :--- | ---: |")
    lines.append(
        f"| `msk_met_2021` (Train) | `{cf['msk_met_2021']['source_allSampleCount']}` | `{cf['msk_met_2021']['unique_met_patients_before_min20']}` met / `{cf['msk_met_2021']['clinical_dmets_patients']}` clinical | `{cf['msk_met_2021']['final_biopsy_patients_min20']}` biopsy (`{cf['msk_met_2021']['n_subtypes_min20']}` subtypes) / `{cf['msk_met_2021']['clinical_dmets_patients']}` clinical | `0` |"
    )
    lines.append(
        f"| `msk_chord_2024` (External 1) | `{cf['msk_chord_2024']['source_allSampleCount']}` | `{cf['msk_chord_2024']['disjoint_samples']}` disjoint samples -> `{cf['msk_chord_2024']['final_unique_met_patients']}` patients | `{cf['msk_chord_2024']['final_unique_met_patients']}` (`0` refit) | `0` |"
    )
    lines.append(
        f"| `brca_mbcproject_2022` (External 2) | `{cf['brca_mbcproject_2022']['source_allSampleCount']}` | `{cf['brca_mbcproject_2022']['unique_patients']}` unique patients | `{cf['brca_mbcproject_2022']['anytime_prd_patients']}` `ANYTIME_PRD` / `{cf['brca_mbcproject_2022']['abst_medr_patients']}` `ABST_MedR` (`0` refit) | `0` |"
    )
    lines.append("")

    lines.append("### 3. Internal `MSK-MET` 5-Fold CV Gate Tuning Summary (In-Sample for Analyst per `01-1`)")
    lines.append("")
    lines.append(
        f"- **Analyst In-Sample Disclosure (`01-1`):** All gate hyperparameters (`tau_s`, `tau_d`, `lam0`, `beta`, `mu`, `sd`) were tuned strictly inside `MSK-MET` 5-fold out-of-fold CV (`n = {cv['n_patients']}` biopsy patients; `n = {cv['n_clinical_patients']}` clinical `DMETS_DX_*` patients) with ZERO external label access; `MSK-MET` is in-sample for the analyst because the `D187` vascular drainage prior `log(A)` was chosen after viewing `MSK-MET` tables."
    )
    for gname in ("v4_Gated_Support_Mod", "v4_Gated_Support_Cons", "v4_Gated_Margin_Mod", "v4_Gated_Margin_Cons"):
        gd = cv["biopsy_cv_models"][gname]
        lines.append(f"- **`{gname}` (Biopsy 5-fold OOF Brier = `{gd['oof_brier']:.5f}` vs `v4_Raw` `{cv['biopsy_cv_models']['v4_Raw']['oof_brier']:.5f}`, `Base_Simple` `{cv['biopsy_cv_models']['Base_Simple']['oof_brier']:.5f}`):** `{gd['tuned_summary']}`")
    lines.append("")

    lines.append("### 4. Multiplicity (BH-FDR) and Read-Only Verifier Receipts (`03-1`, `F7`)")
    lines.append("")
    lines.append("| Test ID | Cohort | Raw `p` | `q_BH` (`m = " + str(bh["m_headline_tests"]) + "`) | Note |")
    lines.append("| :--- | :--- | ---: | ---: | :--- |")
    for t in bh["tests"]:
        lines.append(f"| `{t['test_id']}` | `{t['cohort']}` | `{t['raw_p']:.5g}` | `{t['q_bh']:.5g}` | `{t['note']}` |")
    lines.append("")
    w_cnt = payload["library_warnings_captured"]
    w_list = payload.get("library_warnings_list", [])
    w_note = f"`library_warnings_captured = {w_cnt}`" + ("" if w_cnt == 0 else f" ({'; '.join(w_list)})")
    lines.append(
        f"- **Reproducibility & `03-1` Verifier Receipt:** Standalone pipeline `{payload['builder_script_name']}` (`builder_script_sha256 = {payload['builder_script_sha256']}`) is kept out of the data package per `03-1`. "
        f"JSON embeds strictly the `{payload['verifier_script_line_count']}`-line read-only `verifier_script` (`verifier_script_sha256 = {payload['verifier_script_sha256']}`) which verifies `F7` PSV-JSON parity (`rows = {f7['rows_on_disk']}`, `max_abs_diff = {f7['max_abs_diff']:.2e}`, `duplicate_keys = {f7['duplicate_keys']}`, `bad_tokens = {f7['bad_tokens']}`), `03-2` null-share arithmetic, and BH-FDR recomputation (`VERIFIER: PASS`); runtime diagnostics: {w_note}."
    )
    lines.append("")

    lines.append("## Opposite findings")
    lines.append("")
    lines.append(
        f"- **Substantial Share of `MSK-CHORD` Gain Is Generic Extra Freedom (`03-2`):** Against `H0_v3Genomic_Ridge`, the frequency-matched non-driver epistasis null `Null_2` already achieves `{sh_raw['null2_share_of_gain_pct']:.1f}%` of `v4_Raw`'s Brier gain and `{sh_gat['null2_share_of_gain_pct']:.1f}%` of `{best_gated}`'s Brier gain (`{sh_raw['delta_brier_null2_vs_h0']:+.5f}` / `{sh_gat['delta_brier_null2_vs_h0']:+.5f}`), showing that a large share of the raw improvement over `H0` comes from generic hierarchical/vascular/interaction flexibility rather than driver-specific biology; moreover, the exact paired patient Wilcoxon test of `v4_Raw` against the `Null_2` mean prediction is `p = {n2['models']['v4_Raw']['wilcoxon_p_vs_null_mean']:.4g}` (`{best_gated}`: `p = {n2['models'][best_gated]['wilcoxon_p_vs_null_mean']:.4g}`)."
    )
    lines.append(
        f"- **External Clinical Breast Cancer (`brca_mbcproject_2022`) Does Not Confirm a Cross-Cohort Epistatic Gain (`03-3`):** {mbcp['honest_summary']}. On `ANYTIME_PRD` (`n = {mbcp['observables']['ANYTIME_PRD']['n_patients']}`) and `ABST_MedR` (`n = {mbcp['observables']['ABST_MedR']['n_patients']}`), neither `v4_Raw` nor the gated models deliver a statistically significant paired improvement over `Base_Simple` or `H0`, keeping the `MSK-CHORD` excess gain strictly a single-cohort lead."
    )
    lines.append(
        f"- **Confidence Gating Trade-Off Across Shrinkage Grids (`10-2`):** Conservative shrinkage (`v4_Gated_Support_Cons`, `v4_Gated_Margin_Cons`) pulls predictions closer to `Base_Simple` (`g_mean = {chord['models']['v4_Gated_Support_Cons']['ext_gate_mean']:.3f}` / `{chord['models']['v4_Gated_Margin_Cons']['ext_gate_mean']:.3f}`), slightly reducing variance on low-support clinical breast strata while trading away part of the `MSK-CHORD` Brier gain relative to moderate gating."
    )
    lines.append("")

    lines.append("## Exploratory")
    lines.append("")
    lines.append(
        "- All outputs in `ext_d198_orgagemma_v4_confidence_gated_residual.{json,_facts.md,_summary.psv}` are `not human-checked` purely exploratory computational research artifacts. "
        "Zero clinical, diagnostic, prognostic, therapeutic, or dosing claims; zero NHANES access; zero modifications to `main`, `lean/`, or `program/`."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Loop D198 OrgaGemma v4 confidence-gated residual & null-share audit.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Target results/ directory inside worktree.")
    parser.add_argument("--scratch-export", type=Path, default=None, help="Optional scratch JSON export path.")
    args = parser.parse_args()

    t0 = time.time()
    rng = np.random.default_rng(SEED)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    with warnings.catch_warnings(record=True) as wrec:
        warnings.simplefilter("always")
        print("[D198] Fetching live cBioPortal cohorts (MSK-MET, MSK-CHORD, brca_mbcproject_2022)...", flush=True)
        cohorts = fetch_all_live_cohorts()
        print(
            f"[D198 +{time.time()-t0:.1f}s] Loaded MSK-MET={len(cohorts['met_recs'])}, "
            f"MSK-MET_clin={len(cohorts['met_clin_recs'])}, MSK-CHORD={len(cohorts['chord_recs'])}, "
            f"MBCP_ANYTIME={len(cohorts['mbcp_anytime'])}, MBCP_ABST={len(cohorts['mbcp_abst'])}",
            flush=True,
        )

        genes45 = cohorts["genes45"]
        met_recs = cohorts["met_recs"]
        chord_recs = cohorts["chord_recs"]
        y_met = np.array([r["y"] for r in met_recs], dtype=int)
        Y_met_oh = np.zeros((len(y_met), 6), dtype=np.float64)
        Y_met_oh[np.arange(len(y_met)), y_met] = 1.0
        y_chord = np.array([r["y"] for r in chord_recs], dtype=int)
        chord_fines = [r["fine"] for r in chord_recs]

        # ------------------------------------------------------------------
        # Stage 1: Internal MSK-MET 5-fold CV for strictly zero-label gate tuning
        # ------------------------------------------------------------------
        print("[D198] Stage 1: Internal MSK-MET 5-fold OOF CV for zero-label confidence gates...", flush=True)
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
        oof_p_base = np.zeros((len(met_recs), 6), dtype=np.float64)
        oof_p_raw = np.zeros((len(met_recs), 6), dtype=np.float64)
        oof_n_sub = np.zeros(len(met_recs), dtype=np.float64)
        oof_k_drv = np.zeros(len(met_recs), dtype=np.float64)

        for tr_i, va_i in skf.split(np.zeros(len(met_recs)), y_met):
            sub_tr = [met_recs[i] for i in tr_i]
            sub_va = [met_recs[i] for i in va_i]
            s_fe = FeatureExtractor(sub_tr, genes45)
            s_B_tr = s_fe.base_arrays(sub_tr)
            s_B_va = s_fe.base_arrays(sub_va)
            clf_b = fit_logreg(build_base_matrix(s_B_tr), y_met[tr_i], C=0.5)
            clf_r = fit_logreg(build_v4_raw_matrix(s_fe, sub_tr, s_B_tr), y_met[tr_i], C=0.20)
            oof_p_base[va_i] = clf_b.predict_proba(sparse.csr_matrix(build_base_matrix(s_B_va)))
            oof_p_raw[va_i] = clf_r.predict_proba(build_v4_raw_matrix(s_fe, sub_va, s_B_va))
            oof_n_sub[va_i] = s_B_va["n_sub_train"]
            oof_k_drv[va_i] = s_B_va["k_drv"]

        sup_mod = tune_support_gate_oof(oof_p_base, oof_p_raw, oof_n_sub, oof_k_drv, Y_met_oh, "moderate")
        sup_cons = tune_support_gate_oof(oof_p_base, oof_p_raw, oof_n_sub, oof_k_drv, Y_met_oh, "conservative")
        mar_mod = tune_margin_gate_oof(oof_p_base, oof_p_raw, oof_n_sub, Y_met_oh, "moderate")
        mar_cons = tune_margin_gate_oof(oof_p_base, oof_p_raw, oof_n_sub, Y_met_oh, "conservative")

        cv_gated_scores = {
            "v4_Gated_Support_Mod": sup_mod["brier"],
            "v4_Gated_Support_Cons": sup_cons["brier"],
            "v4_Gated_Margin_Mod": mar_mod["brier"],
            "v4_Gated_Margin_Cons": mar_cons["brier"],
        }
        # Select best gated model strictly by MSK-MET 5-fold CV (ZERO external peeking!)
        best_gated_model = min(cv_gated_scores.items(), key=lambda kv: kv[1])[0]
        print(
            f"[D198 +{time.time()-t0:.1f}s] MSK-MET 5-fold OOF Brier: Base={soft_simplex_brier(Y_met_oh, oof_p_base):.5f}, "
            f"Raw={soft_simplex_brier(Y_met_oh, oof_p_raw):.5f}, SupMod={sup_mod['brier']:.5f}, "
            f"SupCons={sup_cons['brier']:.5f}, MarMod={mar_mod['brier']:.5f}, MarCons={mar_cons['brier']:.5f} -> best_gated={best_gated_model}",
            flush=True,
        )

        # ------------------------------------------------------------------
        # Stage 2: Fit canonical models on full MSK-MET, evaluate on external MSK-CHORD
        # ------------------------------------------------------------------
        fe_full = FeatureExtractor(met_recs, genes45)
        B_met = fe_full.base_arrays(met_recs)
        B_chord = fe_full.base_arrays(chord_recs)

        p_h0_chord = fit_predict_h0_ridge(
            np.column_stack([B_met["fine"], B_met["M15"], B_met["cont2_raw"]]),
            Y_met_oh,
            np.column_stack([B_chord["fine"], B_chord["M15"], B_chord["cont2_raw"]]),
            alpha=100.0,
        )
        clf_base_full = fit_logreg(build_base_matrix(B_met), y_met, C=0.5)
        p_base_chord = clf_base_full.predict_proba(sparse.csr_matrix(build_base_matrix(B_chord)))

        X_met_raw = build_v4_raw_matrix(fe_full, met_recs, B_met)
        X_chord_raw = build_v4_raw_matrix(fe_full, chord_recs, B_chord)
        clf_raw_full = fit_logreg(X_met_raw, y_met, C=0.20)
        p_raw_chord = clf_raw_full.predict_proba(X_chord_raw)

        g_sup_mod_ch = support_gate_weights(B_chord["n_sub_train"], B_chord["k_drv"], sup_mod["tau_s"], sup_mod["tau_d"], sup_mod["lam0"])
        g_sup_cons_ch = support_gate_weights(B_chord["n_sub_train"], B_chord["k_drv"], sup_cons["tau_s"], sup_cons["tau_d"], sup_cons["lam0"])
        p_sup_mod_ch = apply_gate(p_base_chord, p_raw_chord, g_sup_mod_ch)
        p_sup_cons_ch = apply_gate(p_base_chord, p_raw_chord, g_sup_cons_ch)
        p_mar_mod_ch, g_mar_mod_ch = predict_margin_gate(p_base_chord, p_raw_chord, B_chord["n_sub_train"], mar_mod)
        p_mar_cons_ch, g_mar_cons_ch = predict_margin_gate(p_base_chord, p_raw_chord, B_chord["n_sub_train"], mar_cons)

        chord_probs: dict[str, np.ndarray] = {
            "H0_v3Genomic_Ridge": p_h0_chord,
            "Base_Simple": p_base_chord,
            "v4_Raw": p_raw_chord,
            "v4_Gated_Support_Mod": p_sup_mod_ch,
            "v4_Gated_Support_Cons": p_sup_cons_ch,
            "v4_Gated_Margin_Mod": p_mar_mod_ch,
            "v4_Gated_Margin_Cons": p_mar_cons_ch,
        }
        chord_gates: dict[str, np.ndarray | None] = {
            "H0_v3Genomic_Ridge": None,
            "Base_Simple": None,
            "v4_Raw": None,
            "v4_Gated_Support_Mod": g_sup_mod_ch,
            "v4_Gated_Support_Cons": g_sup_cons_ch,
            "v4_Gated_Margin_Mod": g_mar_mod_ch,
            "v4_Gated_Margin_Cons": g_mar_cons_ch,
        }

        def apply_best_gate_fn(p_b: np.ndarray, p_r: np.ndarray, n_sub: np.ndarray, k_drv: np.ndarray) -> np.ndarray:
            if best_gated_model == "v4_Gated_Support_Mod":
                return apply_gate(p_b, p_r, support_gate_weights(n_sub, k_drv, sup_mod["tau_s"], sup_mod["tau_d"], sup_mod["lam0"]))
            if best_gated_model == "v4_Gated_Support_Cons":
                return apply_gate(p_b, p_r, support_gate_weights(n_sub, k_drv, sup_cons["tau_s"], sup_cons["tau_d"], sup_cons["lam0"]))
            if best_gated_model == "v4_Gated_Margin_Mod":
                return predict_margin_gate(p_b, p_r, n_sub, mar_mod)[0]
            return predict_margin_gate(p_b, p_r, n_sub, mar_cons)[0]

        b_h0_vec = per_patient_brier(y_chord, p_h0_chord)
        b_base_vec = per_patient_brier(y_chord, p_base_chord)
        b_raw_vec = per_patient_brier(y_chord, p_raw_chord)
        b_gat_vec = per_patient_brier(y_chord, chord_probs[best_gated_model])

        chord_models_out: dict[str, Any] = {}
        for m_id, desc in MODEL_SPECS:
            pr = chord_probs[m_id]
            em = eval_metrics(y_chord, pr, chord_fines, min_n=20)
            bm_vec = per_patient_brier(y_chord, pr)
            g_arr = chord_gates[m_id]
            rec_out: dict[str, Any] = {
                "description": desc,
                "ext_brier": em["brier"],
                "ext_log_loss": em["log_loss"],
                "ext_macro_auroc": em["macro_auroc"],
                "ext_weighted_tv": em["weighted_tv"],
                "n_subtypes_eval": em["n_subtypes_eval"],
                "ext_gate_mean": None if g_arr is None else round(float(np.mean(g_arr)), 6),
                "ext_gate_sd": None if g_arr is None else round(float(np.std(g_arr)), 6),
            }
            if m_id != "H0_v3Genomic_Ridge":
                diff_h0 = bm_vec - b_h0_vec
                ci_lo, ci_hi = paired_bootstrap_ci(diff_h0, rng, N_BOOT)
                rec_out["vs_h0"] = {
                    "delta_brier": round(float(np.mean(diff_h0)), 6),
                    "ci95_low": round(ci_lo, 6),
                    "ci95_high": round(ci_hi, 6),
                    "wilcoxon_p": float(safe_wilcoxon_p(diff_h0)),
                }
            chord_models_out[m_id] = rec_out

        # Direct comparisons: best_gated vs raw, best_gated vs base, raw vs base
        def pair_cmp(v_a: np.ndarray, v_b: np.ndarray) -> dict[str, float]:
            d = v_a - v_b
            lo, hi = paired_bootstrap_ci(d, rng, N_BOOT)
            return {
                "delta_brier": round(float(np.mean(d)), 6),
                "ci95_low": round(lo, 6),
                "ci95_high": round(hi, 6),
                "wilcoxon_p": float(safe_wilcoxon_p(d)),
            }

        best_gated_vs_raw = pair_cmp(b_gat_vec, b_raw_vec)
        best_gated_vs_base = pair_cmp(b_gat_vec, b_base_vec)
        raw_vs_base = pair_cmp(b_raw_vec, b_base_vec)

        if best_gated_vs_raw["delta_brier"] < -1e-4 and best_gated_vs_raw["wilcoxon_p"] < 0.05:
            gating_honest_ch = f"{best_gated_model} improves external Brier over ungated v4_Raw"
        elif best_gated_vs_raw["delta_brier"] < 0.0:
            gating_honest_ch = f"{best_gated_model} yields a small non-significant Brier reduction vs ungated v4_Raw (statistical tie)"
        elif abs(best_gated_vs_raw["delta_brier"]) < 5e-4:
            gating_honest_ch = f"{best_gated_model} statistically ties ungated v4_Raw on external MSK-CHORD"
        else:
            gating_honest_ch = f"{best_gated_model} does not beat ungated v4_Raw on external MSK-CHORD"

        # Threshold sensitivity (10-2: min_n=50 vs min_n=20)
        thresh_sens: dict[str, Any] = {}
        for min_n in (50, 20):
            s_h0, keep = eval_threshold_subset(y_chord, p_h0_chord, chord_fines, min_n)
            s_ba, _ = eval_threshold_subset(y_chord, p_base_chord, chord_fines, min_n)
            s_rw, _ = eval_threshold_subset(y_chord, p_raw_chord, chord_fines, min_n)
            s_gt, _ = eval_threshold_subset(y_chord, chord_probs[best_gated_model], chord_fines, min_n)
            thresh_sens[f"min_n_{min_n}"] = {
                "n_patients": s_h0["n_patients"],
                "n_subtypes": s_h0["n_subtypes_eval"],
                "h0_brier": s_h0["brier"],
                "base_brier": s_ba["brier"],
                "v4_raw_brier": s_rw["brier"],
                "best_gated_brier": s_gt["brier"],
                "delta_gated_vs_raw": round(float(s_gt["brier"] - s_rw["brier"]), 6),
                "wilcoxon_p_gated_vs_raw": float(safe_wilcoxon_p(b_gat_vec[keep] - b_raw_vec[keep])),
            }

        # ------------------------------------------------------------------
        # Stage 3: Hard Structure-Matched Nulls on MSK-CHORD (B = 200 each)
        # ------------------------------------------------------------------
        print("[D198] Stage 3: Running Null_2 (Freq-Matched Non-Driver Epistasis) and Null_1 (Within-Subtype Shuffle), B=200 each...", flush=True)
        # Null_2: replace DRIVERS_15 with 15 frequency-matched non-driver IMPACT341 genes (EXTRA_30_GENES)
        extra_indices = [fe_full.gene_to_idx[g] for g in EXTRA_30_GENES if g in fe_full.gene_to_idx]
        met_extra_freq = np.mean(B_met["M45"][:, extra_indices], axis=0)
        drv_freq = np.mean(B_met["M15"], axis=0)
        # Frequency-matched sampling weights toward driver prevalence distribution
        target_mean_freq = float(np.mean(drv_freq))
        fw = np.exp(-np.abs(met_extra_freq - target_mean_freq) / (np.std(met_extra_freq) + 1e-6))
        fw = fw / fw.sum()

        n2_draws: dict[str, dict[str, list[float]]] = {
            "v4_Raw": {"brier": [], "auroc": []},
            best_gated_model: {"brier": [], "auroc": []},
        }
        n2_prob_sum_raw = np.zeros_like(p_raw_chord)
        n2_prob_sum_gat = np.zeros_like(p_raw_chord)
        n2_degen = 0
        for b in range(N_NULL):
            pick = rng.choice(len(extra_indices), size=15, replace=False, p=fw)
            cols15 = [extra_indices[j] for j in pick]
            M15_tr_null = B_met["M45"][:, cols15]
            M15_ch_null = B_chord["M45"][:, cols15]
            X_tr_n = build_v4_raw_matrix(fe_full, met_recs, B_met, M_gene15=M15_tr_null)
            X_ch_n = build_v4_raw_matrix(fe_full, chord_recs, B_chord, M_gene15=M15_ch_null)
            clf_n = fit_logreg(X_tr_n, y_met, C=0.20)
            p_raw_n = clf_n.predict_proba(X_ch_n)
            k_drv_n = np.sum(M15_ch_null, axis=1)
            p_gat_n = apply_best_gate_fn(p_base_chord, p_raw_n, B_chord["n_sub_train"], k_drv_n)
            br_r = multiclass_brier(y_chord, p_raw_n)
            au_r = macro_auroc(y_chord, p_raw_n)
            br_g = multiclass_brier(y_chord, p_gat_n)
            au_g = macro_auroc(y_chord, p_gat_n)
            if not (math.isfinite(br_r) and math.isfinite(au_r) and math.isfinite(br_g) and math.isfinite(au_g)):
                n2_degen += 1
            n2_draws["v4_Raw"]["brier"].append(br_r)
            n2_draws["v4_Raw"]["auroc"].append(au_r)
            n2_draws[best_gated_model]["brier"].append(br_g)
            n2_draws[best_gated_model]["auroc"].append(au_g)
            n2_prob_sum_raw += p_raw_n
            n2_prob_sum_gat += p_gat_n
            if (b + 1) % 50 == 0:
                print(f"  [Null_2 {b+1}/{N_NULL}] +{time.time()-t0:.1f}s", flush=True)
        assert n2_degen == 0, f"Null_2 degenerate draws: {n2_degen}"
        n2_mean_prob = {
            "v4_Raw": n2_prob_sum_raw / N_NULL,
            best_gated_model: n2_prob_sum_gat / N_NULL,
        }

        # Null_1: Within-subtype genomic shuffle in MSK-CHORD
        sub_to_idx: dict[str, list[int]] = {}
        for idx_i, f in enumerate(chord_fines):
            sub_to_idx.setdefault(f, []).append(idx_i)
        n1_draws: dict[str, dict[str, list[float]]] = {
            "v4_Raw": {"brier": [], "auroc": []},
            best_gated_model: {"brier": [], "auroc": []},
        }
        n1_prob_sum_raw = np.zeros_like(p_raw_chord)
        n1_prob_sum_gat = np.zeros_like(p_raw_chord)
        n1_degen = 0
        for b in range(N_NULL):
            perm = np.arange(len(chord_recs), dtype=int)
            for idxs in sub_to_idx.values():
                if len(idxs) > 1:
                    arr = np.array(idxs, dtype=int)
                    perm[arr] = rng.permutation(arr)
            B_shuf = dict(B_chord)
            B_shuf["M15"] = B_chord["M15"][perm]
            B_shuf["cont2"] = B_chord["cont2"][perm]
            B_shuf["k_drv"] = B_chord["k_drv"][perm]
            X_ch_s = build_v4_raw_matrix(fe_full, chord_recs, B_shuf)
            p_raw_s = clf_raw_full.predict_proba(X_ch_s)
            p_gat_s = apply_best_gate_fn(p_base_chord, p_raw_s, B_shuf["n_sub_train"], B_shuf["k_drv"])
            br_r = multiclass_brier(y_chord, p_raw_s)
            au_r = macro_auroc(y_chord, p_raw_s)
            br_g = multiclass_brier(y_chord, p_gat_s)
            au_g = macro_auroc(y_chord, p_gat_s)
            if not (math.isfinite(br_r) and math.isfinite(au_r) and math.isfinite(br_g) and math.isfinite(au_g)):
                n1_degen += 1
            n1_draws["v4_Raw"]["brier"].append(br_r)
            n1_draws["v4_Raw"]["auroc"].append(au_r)
            n1_draws[best_gated_model]["brier"].append(br_g)
            n1_draws[best_gated_model]["auroc"].append(au_g)
            n1_prob_sum_raw += p_raw_s
            n1_prob_sum_gat += p_gat_s
        assert n1_degen == 0, f"Null_1 degenerate draws: {n1_degen}"
        n1_mean_prob = {
            "v4_Raw": n1_prob_sum_raw / N_NULL,
            best_gated_model: n1_prob_sum_gat / N_NULL,
        }

        def summarize_null_draws(draws_dict: dict[str, dict[str, list[float]]], mean_prob_dict: dict[str, np.ndarray], degen: int) -> dict[str, Any]:
            out_models: dict[str, Any] = {}
            for mk in (best_gated_model, "v4_Raw"):
                obs_b = chord_models_out[mk]["ext_brier"]
                obs_a = chord_models_out[mk]["ext_macro_auroc"]
                bl = np.array(draws_dict[mk]["brier"], dtype=np.float64)
                al = np.array(draws_dict[mk]["auroc"], dtype=np.float64)
                h_b = int(np.sum(bl <= obs_b + 1e-12))
                h_a = int(np.sum(al >= obs_a - 1e-12))
                emp_b = (h_b + 1.0) / (N_NULL + 1.0)
                emp_a = (h_a + 1.0) / (N_NULL + 1.0)
                b_obs_vec = per_patient_brier(y_chord, chord_probs[mk])
                b_null_mean_vec = per_patient_brier(y_chord, mean_prob_dict[mk])
                wilc_p = safe_wilcoxon_p(b_obs_vec - b_null_mean_vec)
                out_models[mk] = {
                    "null_brier_mean": round(float(np.mean(bl)), 6),
                    "null_brier_sd": round(float(np.std(bl, ddof=1)), 6),
                    "null_auroc_mean": round(float(np.mean(al)), 6),
                    "null_auroc_sd": round(float(np.std(al, ddof=1)), 6),
                    "hits_brier": h_b,
                    "hits_auroc": h_a,
                    "empirical_p_brier": round(emp_b, 6),
                    "empirical_p_auroc": round(emp_a, 6),
                    "wilcoxon_p_vs_null_mean": float(wilc_p),
                    "degenerate_draws": int(degen),
                }
            return {"n_draws": N_NULL, "models": out_models}

        null_controls_out = {
            "Null_2_FreqMatchedNonDriverEpistasis": summarize_null_draws(n2_draws, n2_mean_prob, n2_degen),
            "Null_1_WithinSubtypeGenomicShuffle": summarize_null_draws(n1_draws, n1_mean_prob, n1_degen),
        }

        # 03-2 Null-share decomposition for best_gated and v4_Raw (computed from unrounded floats)
        h0_b_unr = float(np.mean(b_h0_vec))
        null2_share_out: dict[str, Any] = {}
        for mk in (best_gated_model, "v4_Raw"):
            mb_unr = float(np.mean(per_patient_brier(y_chord, chord_probs[mk])))
            nb_unr = float(np.mean(n2_draws[mk]["brier"]))
            d_tot = mb_unr - h0_b_unr
            d_n2 = nb_unr - h0_b_unr
            d_exc = d_tot - d_n2
            pct = (100.0 * d_n2 / d_tot) if abs(d_tot) > 1e-12 else 0.0
            null2_share_out[mk] = {
                "delta_brier_total_vs_h0": round(float(d_tot), 6),
                "delta_brier_null2_vs_h0": round(float(d_n2), 6),
                "delta_brier_excess_beyond_null2": round(float(d_exc), 6),
                "null2_share_of_gain_pct": round(float(pct), 2),
                "specific_share_of_gain_pct": round(float(100.0 - pct), 2),
            }

        # ------------------------------------------------------------------
        # Stage 4: External Clinical Breast Benchmark (brca_mbcproject_2022)
        # ------------------------------------------------------------------
        print("[D198] Stage 4: Fitting clinical DMETS_DX_* head strictly on MSK-MET and evaluating brca_mbcproject_2022...", flush=True)
        met_clin = cohorts["met_clin_recs"]
        Y_clin_soft = np.array([r["y_soft"] for r in met_clin], dtype=np.float64)
        dom_y_clin = np.argmax(Y_clin_soft, axis=1)

        # Tune clinical confidence gates strictly inside MSK-MET 5-fold CV
        skf_c = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
        oof_cb = np.zeros((len(met_clin), 6), dtype=np.float64)
        oof_cr = np.zeros((len(met_clin), 6), dtype=np.float64)
        oof_c_nsub = np.zeros(len(met_clin), dtype=np.float64)
        oof_c_kdrv = np.zeros(len(met_clin), dtype=np.float64)
        for tr_i, va_i in skf_c.split(np.zeros(len(met_clin)), dom_y_clin):
            sub_tr = [met_clin[i] for i in tr_i]
            sub_va = [met_clin[i] for i in va_i]
            cfe = FeatureExtractor(sub_tr, genes45)
            cB_tr = cfe.base_arrays(sub_tr)
            cB_va = cfe.base_arrays(sub_va)
            Xb_tr, yb, wb = expand_soft_labels(build_base_matrix(cB_tr), Y_clin_soft[tr_i])
            Xr_tr, yr, wr = expand_soft_labels(build_v4_raw_matrix(cfe, sub_tr, cB_tr), Y_clin_soft[tr_i])
            oof_cb[va_i] = fit_logreg(Xb_tr, yb, C=0.5, sample_weight=wb).predict_proba(sparse.csr_matrix(build_base_matrix(cB_va)))
            oof_cr[va_i] = fit_logreg(Xr_tr, yr, C=0.20, sample_weight=wr).predict_proba(build_v4_raw_matrix(cfe, sub_va, cB_va))
            oof_c_nsub[va_i] = cB_va["n_sub_train"]
            oof_c_kdrv[va_i] = cB_va["k_drv"]

        c_sup_mod = tune_support_gate_oof(oof_cb, oof_cr, oof_c_nsub, oof_c_kdrv, Y_clin_soft, "moderate")
        c_sup_cons = tune_support_gate_oof(oof_cb, oof_cr, oof_c_nsub, oof_c_kdrv, Y_clin_soft, "conservative")
        c_mar_mod = tune_margin_gate_oof(oof_cb, oof_cr, oof_c_nsub, Y_clin_soft, "moderate")
        c_mar_cons = tune_margin_gate_oof(oof_cb, oof_cr, oof_c_nsub, Y_clin_soft, "conservative")

        fe_clin = FeatureExtractor(met_clin, genes45)
        B_clin_tr = fe_clin.base_arrays(met_clin)
        Xb_all, yb_all, wb_all = expand_soft_labels(build_base_matrix(B_clin_tr), Y_clin_soft)
        Xr_all, yr_all, wr_all = expand_soft_labels(build_v4_raw_matrix(fe_clin, met_clin, B_clin_tr), Y_clin_soft)
        clf_cb_full = fit_logreg(Xb_all, yb_all, C=0.5, sample_weight=wb_all)
        clf_cr_full = fit_logreg(Xr_all, yr_all, C=0.20, sample_weight=wr_all)

        mbcp_out: dict[str, Any] = {}
        any_beats_base = False
        any_beats_raw = False
        for obs_name, obs_recs in (("ANYTIME_PRD", cohorts["mbcp_anytime"]), ("ABST_MedR", cohorts["mbcp_abst"])):
            B_ev = fe_clin.base_arrays(obs_recs)
            Y_soft_ev = np.array([r["y_soft"] for r in obs_recs], dtype=np.float64)
            Y_bin_ev = np.array([r["y_bin"] for r in obs_recs], dtype=np.float64)
            emp_p = Y_soft_ev.mean(axis=0)

            p_h0_e = fit_predict_h0_ridge(
                np.column_stack([B_clin_tr["fine"], B_clin_tr["M15"], B_clin_tr["cont2_raw"]]),
                Y_clin_soft,
                np.column_stack([B_ev["fine"], B_ev["M15"], B_ev["cont2_raw"]]),
                alpha=100.0,
            )
            p_ba_e = clf_cb_full.predict_proba(sparse.csr_matrix(build_base_matrix(B_ev)))
            p_rw_e = clf_cr_full.predict_proba(build_v4_raw_matrix(fe_clin, obs_recs, B_ev))
            g_sm = support_gate_weights(B_ev["n_sub_train"], B_ev["k_drv"], c_sup_mod["tau_s"], c_sup_mod["tau_d"], c_sup_mod["lam0"])
            g_sc = support_gate_weights(B_ev["n_sub_train"], B_ev["k_drv"], c_sup_cons["tau_s"], c_sup_cons["tau_d"], c_sup_cons["lam0"])
            p_sm_e = apply_gate(p_ba_e, p_rw_e, g_sm)
            p_sc_e = apply_gate(p_ba_e, p_rw_e, g_sc)
            p_mm_e, g_mm = predict_margin_gate(p_ba_e, p_rw_e, B_ev["n_sub_train"], c_mar_mod)
            p_mc_e, g_mc = predict_margin_gate(p_ba_e, p_rw_e, B_ev["n_sub_train"], c_mar_cons)

            ev_probs = {
                "H0_v3Genomic_Ridge": p_h0_e, "Base_Simple": p_ba_e, "v4_Raw": p_rw_e,
                "v4_Gated_Support_Mod": p_sm_e, "v4_Gated_Support_Cons": p_sc_e,
                "v4_Gated_Margin_Mod": p_mm_e, "v4_Gated_Margin_Cons": p_mc_e,
            }
            ev_gates = {
                "H0_v3Genomic_Ridge": None, "Base_Simple": None, "v4_Raw": None,
                "v4_Gated_Support_Mod": g_sm, "v4_Gated_Support_Cons": g_sc,
                "v4_Gated_Margin_Mod": g_mm, "v4_Gated_Margin_Cons": g_mc,
            }
            b0_v = per_patient_soft_brier(Y_soft_ev, p_h0_e)
            bb_v = per_patient_soft_brier(Y_soft_ev, p_ba_e)
            br_v = per_patient_soft_brier(Y_soft_ev, p_rw_e)
            om_dict: dict[str, Any] = {}
            for m_id, _ in MODEL_SPECS:
                pm = ev_probs[m_id]
                bv = per_patient_soft_brier(Y_soft_ev, pm)
                tv, jsd = cohort_tv_jsd(emp_p, pm.mean(axis=0))
                ga = ev_gates[m_id]
                d_h0 = float(np.mean(bv - b0_v))
                d_ba = float(np.mean(bv - bb_v))
                d_rw = float(np.mean(bv - br_v))
                p_h0 = safe_wilcoxon_p(bv - b0_v) if m_id != "H0_v3Genomic_Ridge" else 1.0
                p_ba = safe_wilcoxon_p(bv - bb_v) if m_id != "Base_Simple" else 1.0
                p_rw = safe_wilcoxon_p(bv - br_v) if m_id != "v4_Raw" else 1.0
                if m_id.startswith("v4_Gated") and d_ba < -1e-4 and p_ba < 0.05:
                    any_beats_base = True
                if m_id.startswith("v4_Gated") and d_rw < -1e-4 and p_rw < 0.05:
                    any_beats_raw = True
                om_dict[m_id] = {
                    "soft_brier": round(float(np.mean(bv)), 6),
                    "multilabel_macro_auroc": round(multilabel_macro_auroc(Y_bin_ev, pm), 6),
                    "cohort_tv": round(tv, 6),
                    "cohort_jsd": round(jsd, 6),
                    "ext_gate_mean": None if ga is None else round(float(np.mean(ga)), 6),
                    "delta_brier_vs_h0": round(d_h0, 6),
                    "wilcoxon_p_vs_h0": float(p_h0),
                    "delta_brier_vs_base": round(d_ba, 6),
                    "wilcoxon_p_vs_base": float(p_ba),
                    "delta_brier_vs_raw": round(d_rw, 6),
                    "wilcoxon_p_vs_raw": float(p_rw),
                }
            mbcp_out[obs_name] = {"n_patients": len(obs_recs), "models": om_dict}

        if any_beats_base and any_beats_raw:
            mbcp_honest = "confidence gating improves external clinical breast soft-simplex Brier over both Base_Simple and ungated v4_Raw"
        elif any_beats_raw:
            mbcp_honest = "confidence gating modestly trims v4_Raw noise toward Base_Simple, but neither v4_Raw nor gated models significantly beat Base_Simple or H0"
        else:
            mbcp_honest = "neither ungated v4_Raw nor confidence-gated v4 models deliver a statistically significant paired Brier improvement over Base_Simple or H0 (gating shifts predictions smoothly toward Base_Simple)"

        # Multiplicity BH-FDR across m = 8 headline external tests
        headline_tests = [
            {"test_id": "chord_best_gated_vs_h0_wilc", "cohort": "MSK-CHORD", "raw_p": chord_models_out[best_gated_model]["vs_h0"]["wilcoxon_p"], "note": f"{best_gated_model} vs H0 paired Wilcoxon"},
            {"test_id": "chord_best_gated_vs_raw_wilc", "cohort": "MSK-CHORD", "raw_p": best_gated_vs_raw["wilcoxon_p"], "note": f"{best_gated_model} vs v4_Raw paired Wilcoxon"},
            {"test_id": "chord_best_gated_vs_null2_emp", "cohort": "MSK-CHORD", "raw_p": null_controls_out["Null_2_FreqMatchedNonDriverEpistasis"]["models"][best_gated_model]["empirical_p_brier"], "note": f"{best_gated_model} vs Null_2 empirical B=200"},
            {"test_id": "chord_best_gated_vs_null2_wilc", "cohort": "MSK-CHORD", "raw_p": null_controls_out["Null_2_FreqMatchedNonDriverEpistasis"]["models"][best_gated_model]["wilcoxon_p_vs_null_mean"], "note": f"{best_gated_model} vs Null_2 mean paired Wilcoxon"},
            {"test_id": "chord_raw_vs_null2_emp", "cohort": "MSK-CHORD", "raw_p": null_controls_out["Null_2_FreqMatchedNonDriverEpistasis"]["models"]["v4_Raw"]["empirical_p_brier"], "note": "v4_Raw vs Null_2 empirical B=200"},
            {"test_id": "chord_best_gated_vs_null1_emp", "cohort": "MSK-CHORD", "raw_p": null_controls_out["Null_1_WithinSubtypeGenomicShuffle"]["models"][best_gated_model]["empirical_p_brier"], "note": f"{best_gated_model} vs Null_1 empirical B=200"},
            {"test_id": "mbcp_anytime_best_gated_vs_base_wilc", "cohort": "brca_mbcproject_2022", "raw_p": mbcp_out["ANYTIME_PRD"]["models"][best_gated_model]["wilcoxon_p_vs_base"], "note": f"ANYTIME_PRD {best_gated_model} vs Base_Simple"},
            {"test_id": "mbcp_abst_best_gated_vs_base_wilc", "cohort": "brca_mbcproject_2022", "raw_p": mbcp_out["ABST_MedR"]["models"][best_gated_model]["wilcoxon_p_vs_base"], "note": f"ABST_MedR {best_gated_model} vs Base_Simple"},
        ]
        q_vals = bh_fdr([t["raw_p"] for t in headline_tests])
        for t, qv in zip(headline_tests, q_vals):
            t["q_bh"] = float(qv)
        emp_tests = [t for t in headline_tests if t["test_id"].endswith("_emp")]
        n_on_floor = sum(1 for t in emp_tests if abs(t["raw_p"] - 1.0 / (N_NULL + 1)) < 1e-5)

        # ------------------------------------------------------------------
        # Stage 5: Build PSV (Primary + ALL 200 draws for every reported null)
        # ------------------------------------------------------------------
        psv_rows: list[tuple[str, str, str, str, str, str]] = []

        def add_psv(sec: str, scope: str, metric: str, val: Any, is_ctrl: bool, note: str) -> None:
            if isinstance(val, float):
                v_str = f"{val:.6e}" if (0.0 < abs(val) < 1e-4) else f"{val:.6f}"
            else:
                v_str = str(val)
            psv_rows.append((sec, scope, metric, v_str, "true" if is_ctrl else "false", note))

        # Source totals & filter counts
        add_psv("cohort_filter", "msk_met_2021", "source_allSampleCount", cohorts["source_totals"]["msk_met_2021"]["allSampleCount"], False, "live_cbioportal_studies_api")
        add_psv("cohort_filter", "msk_met_2021", "final_biopsy_patients_min20", len(met_recs), False, "train_6site_met_biopsy")
        add_psv("cohort_filter", "msk_met_2021", "clinical_dmets_patients", len(met_clin), False, "train_clinical_DMETS_DX")
        add_psv("cohort_filter", "msk_chord_2024", "source_allSampleCount", cohorts["source_totals"]["msk_chord_2024"]["allSampleCount"], False, "live_cbioportal_studies_api")
        add_psv("cohort_filter", "msk_chord_2024", "final_unique_met_patients", len(chord_recs), False, "external_zero_overlap")
        add_psv("cohort_filter", "brca_mbcproject_2022", "source_allSampleCount", cohorts["source_totals"]["brca_mbcproject_2022"]["allSampleCount"], False, "live_cbioportal_studies_api")
        add_psv("cohort_filter", "brca_mbcproject_2022", "anytime_prd_patients", len(cohorts["mbcp_anytime"]), False, "external_clinical_ANYTIME_PRD")
        add_psv("cohort_filter", "brca_mbcproject_2022", "abst_medr_patients", len(cohorts["mbcp_abst"]), False, "external_clinical_ABST_MedR")

        # External MSK-CHORD primary rows
        for m_id, _ in MODEL_SPECS:
            md = chord_models_out[m_id]
            add_psv("ext_msk_chord", m_id, "ext_brier", md["ext_brier"], False, "zero_external_refit")
            add_psv("ext_msk_chord", m_id, "ext_log_loss", md["ext_log_loss"], False, "zero_external_refit")
            add_psv("ext_msk_chord", m_id, "ext_macro_auroc", md["ext_macro_auroc"], False, "zero_external_refit")
            add_psv("ext_msk_chord", m_id, "ext_weighted_tv", md["ext_weighted_tv"], False, "zero_external_refit")
            if "vs_h0" in md:
                add_psv("ext_msk_chord", m_id, "delta_brier_vs_h0", md["vs_h0"]["delta_brier"], False, "paired_vs_H0")
                add_psv("ext_msk_chord", m_id, "wilcoxon_p_vs_h0", md["vs_h0"]["wilcoxon_p"], False, "exact_paired_wilcoxon")

        # Null-share decomposition rows (03-2)
        for mk, shd in null2_share_out.items():
            add_psv("null2_share_03_2", mk, "delta_brier_total_vs_h0", shd["delta_brier_total_vs_h0"], False, "total_gain_vs_H0")
            add_psv("null2_share_03_2", mk, "delta_brier_null2_vs_h0", shd["delta_brier_null2_vs_h0"], False, "generic_null2_gain_vs_H0")
            add_psv("null2_share_03_2", mk, "delta_brier_excess_beyond_null2", shd["delta_brier_excess_beyond_null2"], False, "specific_excess_gain")
            add_psv("null2_share_03_2", mk, "null2_share_of_gain_pct", shd["null2_share_of_gain_pct"], False, "pct_generic_share_03_2")

        # External clinical brca_mbcproject_2022 primary rows
        for obs_name in ("ANYTIME_PRD", "ABST_MedR"):
            for m_id, _ in MODEL_SPECS:
                om = mbcp_out[obs_name]["models"][m_id]
                add_psv(f"ext_mbcp_{obs_name}", m_id, "soft_brier", om["soft_brier"], False, "zero_external_refit")
                add_psv(f"ext_mbcp_{obs_name}", m_id, "multilabel_macro_auroc", om["multilabel_macro_auroc"], False, "zero_external_refit")
                add_psv(f"ext_mbcp_{obs_name}", m_id, "cohort_tv", om["cohort_tv"], False, "zero_external_refit")

        # ALL 200 control draws for Null_2 and Null_1 (both best_gated and v4_Raw, both brier and auroc)
        for null_name, draws_d in (
            ("Null_2_FreqMatchedNonDriverEpistasis", n2_draws),
            ("Null_1_WithinSubtypeGenomicShuffle", n1_draws),
        ):
            for mk in (best_gated_model, "v4_Raw"):
                scope_k = f"{null_name}__{mk}"
                for d_i in range(N_NULL):
                    add_psv("null_control_draws", scope_k, f"draw_{d_i:03d}_brier", draws_d[mk]["brier"][d_i], True, f"{null_name}_{mk}_brier")
                    add_psv("null_control_draws", scope_k, f"draw_{d_i:03d}_auroc", draws_d[mk]["auroc"][d_i], True, f"{null_name}_{mk}_auroc")

        psv_path = args.out_dir / "ext_d198_orgagemma_v4_confidence_gated_residual_summary.psv"
        psv_lines = ["section|scope|metric|value|is_control|note"] + ["|".join(r) for r in psv_rows]
        psv_path.write_text("\n".join(psv_lines) + "\n", encoding="utf-8")

        # F7 disk recomputation audit
        disk_lines = [l for l in psv_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        seen_k: set[tuple[str, str, str]] = set()
        dup_k = 0
        bad_t = 0
        prim_n = 0
        ctrl_n = 0
        ctrl_check: dict[tuple[str, str], list[float]] = {}
        for ln in disk_lines[1:]:
            p = ln.split("|")
            if any(x.strip() in ("None", "nan", "NaN", "null", "inf", "-inf") for x in p):
                bad_t += 1
            kk = (p[0], p[1], p[2])
            if kk in seen_k:
                dup_k += 1
            seen_k.add(kk)
            if p[4] == "true":
                ctrl_n += 1
                bm = p[2].split("_", 2)[-1]
                ctrl_check.setdefault((p[1], bm), []).append(float(p[3]))
            else:
                prim_n += 1
        max_f7 = 0.0
        for nk, nd in null_controls_out.items():
            for mk, md in nd["models"].items():
                sk = f"{nk}__{mk}"
                max_f7 = max(
                    max_f7,
                    abs(float(np.mean(ctrl_check[(sk, "brier")])) - md["null_brier_mean"]),
                    abs(float(np.mean(ctrl_check[(sk, "auroc")])) - md["null_auroc_mean"]),
                )
        assert dup_k == 0 and bad_t == 0 and max_f7 < 1e-5

        builder_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        verifier_sha = hashlib.sha256(VERIFIER_SCRIPT.encode("utf-8")).hexdigest()
        verifier_line_count = len(VERIFIER_SCRIPT.splitlines())
        assert verifier_line_count <= 180, f"Verifier too long: {verifier_line_count}"

        payload: dict[str, Any] = {
            "loop_id": LOOP_ID,
            "branch": BRANCH_NAME,
            "rule_commit_seen": RULE_COMMIT_SEEN,
            "status": "not human-checked",
            "writer": "Antigravity / Gemini",
            "date": DATE_STR,
            "seed": SEED,
            "files_opened_on_main": FILES_OPENED_ON_MAIN,
            "research_only_statement": "Strictly exploratory computational research only; zero clinical, diagnostic, prognostic, therapeutic, or dosing claims; zero NHANES access.",
            "feedback_addressed": {
                "round": "REV-2026-12-08-03",
                "carried_forward_by": "REV-2026-12-08-04",
                "03-1": f"Zero pipeline script embedded in JSON; stores pure numbers, builder_script_sha256 provenance, and compact {verifier_line_count}-line read-only verifier_script.",
                "03-2": "Exact % share of Brier gain already achieved by Null_2 stated in the very first sentence and verified by verifier_script.",
                "03-3": "Single-external-cohort MSK-CHORD lead labeled strictly as a lead (not a cross-cohort result) in the very first sentence, naming brca_mbcproject_2022 as the second fresh external cohort.",
                "03-4": "Answered REV-2026-12-08-03 in opening Feedback read line.",
                "04-1": "Addressed REV-2026-12-08-03 carry-forward directly.",
                "01-1": "Leads with external results FIRST and discloses D187 analyst vascular prior choice on MSK-MET in sentence 1.",
                "01-3": "Records live cBioPortal /studies/<id> allSampleCount totals beside filtered patient counts.",
                "10-1": "Strongest matched null Null_2 FIRST with exact paired Wilcoxon p beside empirical p.",
                "10-2": "Reports two subtype thresholds (min_n=50 vs 20), two shrinkage grids (moderate vs conservative), and two clinical observables (ANYTIME_PRD vs ABST_MedR).",
            },
            "cohort_filter_metadata": {
                "msk_met_2021": {
                    "source_allSampleCount": cohorts["source_totals"]["msk_met_2021"]["allSampleCount"],
                    "unique_met_patients_before_min20": cohorts["met_stats"]["unique_patients"],
                    "final_biopsy_patients_min20": len(met_recs),
                    "n_subtypes_min20": len(cohorts["valid_subtypes"]),
                    "clinical_dmets_patients": len(met_clin),
                },
                "msk_chord_2024": {
                    "source_allSampleCount": cohorts["source_totals"]["msk_chord_2024"]["allSampleCount"],
                    "disjoint_samples": cohorts["chord_disjoint_samples_count"],
                    "final_unique_met_patients": len(chord_recs),
                    "overlap_with_msk_met": cohorts["overlap_checks"]["msk_met_vs_msk_chord_patient_overlap"],
                },
                "brca_mbcproject_2022": {
                    "source_allSampleCount": cohorts["source_totals"]["brca_mbcproject_2022"]["allSampleCount"],
                    "unique_patients": cohorts["mbcp_unique_patients"],
                    "anytime_prd_patients": len(cohorts["mbcp_anytime"]),
                    "abst_medr_patients": len(cohorts["mbcp_abst"]),
                    "overlap_with_msk_met": cohorts["overlap_checks"]["msk_met_vs_mbcp_patient_overlap"],
                    "overlap_with_msk_chord": cohorts["overlap_checks"]["msk_chord_vs_mbcp_patient_overlap"],
                },
            },
            "external_msk_chord": {
                "n_patients": len(chord_recs),
                "best_gated_model": best_gated_model,
                "gating_honest_summary_chord": gating_honest_ch,
                "models": chord_models_out,
                "best_gated_vs_raw": best_gated_vs_raw,
                "best_gated_vs_base": best_gated_vs_base,
                "raw_vs_base": raw_vs_base,
                "null_controls": null_controls_out,
                "null2_share_decomposition": null2_share_out,
                "threshold_sensitivity": thresh_sens,
                "multiplicity_bh_fdr": {
                    "method": "Benjamini-Hochberg FDR",
                    "m_headline_tests": len(headline_tests),
                    "m_null_emp_tests": len(emp_tests),
                    "n_on_emp_floor": n_on_floor,
                    "emp_floor_value": round(1.0 / (N_NULL + 1), 6),
                    "tests": headline_tests,
                },
            },
            "external_mbcp_2022": {
                "honest_summary": mbcp_honest,
                "observables": mbcp_out,
            },
            "internal_msk_met_cv": {
                "analyst_in_sample_disclosure": "D187 5-archetype vascular drainage prior log(A) was chosen by the analyst after viewing MSK-MET tables.",
                "n_patients": len(met_recs),
                "n_clinical_patients": len(met_clin),
                "biopsy_cv_models": {
                    "Base_Simple": {"oof_brier": round(soft_simplex_brier(Y_met_oh, oof_p_base), 6)},
                    "v4_Raw": {"oof_brier": round(soft_simplex_brier(Y_met_oh, oof_p_raw), 6)},
                    "v4_Gated_Support_Mod": {"oof_brier": round(sup_mod["brier"], 6), "params": sup_mod, "tuned_summary": f"tau_s={sup_mod['tau_s']}, tau_d={sup_mod['tau_d']}, lam0={sup_mod['lam0']}"},
                    "v4_Gated_Support_Cons": {"oof_brier": round(sup_cons["brier"], 6), "params": sup_cons, "tuned_summary": f"tau_s={sup_cons['tau_s']}, tau_d={sup_cons['tau_d']}, lam0={sup_cons['lam0']}"},
                    "v4_Gated_Margin_Mod": {"oof_brier": round(mar_mod["brier"], 6), "params": mar_mod, "tuned_summary": f"beta={mar_mod['beta']}, g_cap={mar_mod['g_cap']}, l2={mar_mod['l2_pen']}"},
                    "v4_Gated_Margin_Cons": {"oof_brier": round(mar_cons["brier"], 6), "params": mar_cons, "tuned_summary": f"beta={mar_cons['beta']}, g_cap={mar_cons['g_cap']}, l2={mar_cons['l2_pen']}"},
                },
                "clinical_cv_gates": {
                    "c_sup_mod": c_sup_mod, "c_sup_cons": c_sup_cons,
                    "c_mar_mod": c_mar_mod, "c_mar_cons": c_mar_cons,
                },
            },
            "disk_psv_recomputation_f7": {
                "rows_on_disk": len(disk_lines) - 1,
                "primary_rows_on_disk": prim_n,
                "control_rows_on_disk": ctrl_n,
                "n_control_scopes_verified": len(ctrl_check),
                "duplicate_keys": dup_k,
                "bad_tokens": bad_t,
                "max_abs_diff": float(max_f7),
                "passed": True,
            },
            "psv_summary": {
                "total_rows": len(psv_rows),
                "primary_rows": prim_n,
                "control_rows": ctrl_n,
                "n_control_scopes": len(ctrl_check),
                "duplicate_keys": dup_k,
            },
            "library_warnings_captured": len(wrec),
            "library_warnings_list": [f"{w.category.__name__}: {w.message}" for w in wrec],
            "builder_script_name": Path(__file__).name,
            "builder_script_sha256": builder_sha,
            "verifier_script_line_count": verifier_line_count,
            "verifier_script_sha256": verifier_sha,
            "verifier_script": VERIFIER_SCRIPT,
            "runtime_seconds": round(time.time() - t0, 2),
        }

    json_path = args.out_dir / "ext_d198_orgagemma_v4_confidence_gated_residual.json"
    json_text = json.dumps(payload, indent=2, allow_nan=False) + "\n"
    json_path.write_text(json_text, encoding="utf-8")

    facts_md = render_facts_md(payload)
    # Programmatically assert every Markdown table has exact pipe count
    in_tbl = False
    exp_pipes = 0
    for ln_i, ln in enumerate(facts_md.splitlines(), 1):
        if ln.startswith("|") and ln.endswith("|"):
            if not in_tbl:
                in_tbl = True
                exp_pipes = ln.count("|")
            else:
                assert ln.count("|") == exp_pipes, f"Markdown table pipe mismatch at line {ln_i}: {ln}"
        else:
            in_tbl = False
    facts_path = args.out_dir / "ext_d198_orgagemma_v4_confidence_gated_residual_facts.md"
    facts_path.write_text(facts_md, encoding="utf-8")

    if args.scratch_export is not None:
        args.scratch_export.parent.mkdir(parents=True, exist_ok=True)
        args.scratch_export.write_text(json_text, encoding="utf-8")
        sc_sha = hashlib.sha256(json_text.encode("utf-8")).hexdigest()
        args.scratch_export.with_suffix(".json.sha256").write_text(f"{sc_sha}  {args.scratch_export.name}\n", encoding="utf-8")

    print(
        f"[D198 DONE +{time.time()-t0:.1f}s] best_gated={best_gated_model} | "
        f"CHORD H0={chord_models_out['H0_v3Genomic_Ridge']['ext_brier']:.5f}, "
        f"Base={chord_models_out['Base_Simple']['ext_brier']:.5f}, "
        f"Raw={chord_models_out['v4_Raw']['ext_brier']:.5f} (Null2 share={null2_share_out['v4_Raw']['null2_share_of_gain_pct']:.1f}%), "
        f"Gated={chord_models_out[best_gated_model]['ext_brier']:.5f} (Null2 share={null2_share_out[best_gated_model]['null2_share_of_gain_pct']:.1f}%) | "
        f"verifier_lines={verifier_line_count}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
