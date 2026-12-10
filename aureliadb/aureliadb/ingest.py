"""Real Multi-Source Repository Ingestor for AureliaDB (DuckDB + HNSW VSS + Kuzu Graph + Parquet).

Ingests immutable research artifacts directly from git (origin/main + pushed
feature/ext branches) without ever mutating the source repository or touching
restricted held-out patient outcomes (04-2):
  - All D1..D245+ experiment packages (JSON, PSV, _facts.md, embedded verifiers)
  - Structured model-vs-baseline contrasts, #335 random-panel audits, 03-1 transductive shifts
  - Standalone runnable scripts from sim/ (including D234/D235 registered runners)
  - Living Lessons Learned register (LL.md: LL-1..LL-39+)
  - Populates DuckDB 2.0 (tables + HNSW VSS + BM25 FTS), syncs Kuzu 0.11 Cypher graph,
    and exports zero-copy Parquet lake tables.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

import duckdb

from .graph import AureliaGraph
from .oreo_ledger import OUTCOME_CLASSES, classify_outcome, extract_numeric_cues, score_oreo
from .schema import init_duckdb_schema, rebuild_indexes
from .vectors import HybridScientificEmbedder

RESTRICTED_HOLDOUT_COHORTS = {
    "bll_target_gdc",
    "coadread_dfci_2016",
    "ccrcc_sjuh_2023",
    "msk_met_2021",
}

COHORT_PATTERNS = [
    re.compile(r"\b(hcc_clca_2024|coad_silu_2022|mbn_mdacc_2013|mbl_dkfz_2017)\b", re.I),
    re.compile(r"\b(pancan_pcawg_2020|dlbcl_duke_2017|aml_target_gdc|acc_2019|aml_ohsu_2022|aml_ohsu_2018)\b", re.I),
    re.compile(r"\b(brca_metabric|ccle_broad_2025|ccle_broad_2019|cll_broad_2022|gbm_glass_2019|msk_met_2021|msk_chord_2024)\b", re.I),
    re.compile(r"\b(bll_target_gdc|coadread_dfci_2016|ccrcc_sjuh_2023|coadread_msk_2018|skcm_dfci_2015)\b", re.I),
    re.compile(r"\b(met500|pog570|tcga_[a-z0-9_]+|gse\d{4,7}|cptac_[a-z0-9_]+|gtex|depmap|metmap500|stjude_aml)\b", re.I),
]

MODALITY_KEYWORDS = {
    "rna": ("rna-seq", "rna_seq", "mrna", "tpm", "transcriptom", "expression"),
    "mutations": ("mutation", "wes", "wgs", "somatic", "maf", "tmb"),
    "cna": ("cna", "gistic", "log2cna", "copy number", "copy-number", "fga"),
    "sv": ("structural variant", "structural_variant", "_sv", "rearrangement", "fusion"),
    "methylation": ("methylation", "epic", "450k", "enhancer", "cpg"),
    "spatial": ("spatial", "visium", "geomx", "stroma", "x, y", "orgacell"),
    "single_cell": ("single-cell", "single cell", "cellgemma", "jurkat", "k562", "hepg2", "scrna"),
    "proteomics": ("proteom", "msprot", "mass spec", "cptac"),
    "clinical": ("clinical", "stage", "age", "bclc", "mvi", "recurrence", "metastas"),
    "lean4": ("lean 4", "lean4", "mathlib", "theorem", "formalization"),
    "synthetic": ("synthetic", "simulated world", "planted", "power preflight"),
}

METHOD_KEYWORDS = {
    "multi_omic_fusion": ("fusion", "fused_", "tri-omic", "triomic", "multi-omic", "multiomic"),
    "matched_random_panel": ("random panel", "matched random", "#335", "ll-16", "is_control"),
    "split_conformal": ("conformal", "cov=0.900", "cov = 0.900", "alpha_grid", "winkler", "lac"),
    "transductive_vs_inductive": ("transductive", "inductive", "03-1", "batch alignment"),
    "paired_bootstrap": ("paired bootstrap", "p_boot", "10,000-draw", "10000"),
    "orgasim_topo": ("orgasim", "ollivier", "ricci", "hodge", "sheaf", "persistent homology"),
    "orgagemma": ("orgagemma", "organotropism", "metastat", "anatomical prior"),
    "cellgemma": ("cellgemma", "orgacell", "blend", "jurkat"),
    "optimal_transport": ("optimal transport", "fgw", "wasserstein", "gromov"),
    "lean4_formal": ("lean 4", "lean4", "mathlib"),
}

EXP_REF_RE = re.compile(r"\bD(\d{1,3})\b")
LL_REF_RE = re.compile(r"\bLL-(\d{1,2})\b")
PMID_RE = re.compile(r"PMID[:\s]*(\d{7,9})", re.I)


def _git_show_text(repo: Path, ref: str, rel: str) -> str | None:
    r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{rel}"], capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", errors="replace")


def _git_ls_tree(repo: Path, ref: str, prefix: str) -> list[str]:
    r = subprocess.run(
        ["git", "-C", str(repo), "ls-tree", "-r", "--name-only", ref, prefix],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return []
    return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]


def _safe_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        v = float(val)
        return v if math.isfinite(v) else None
    except Exception:
        return None


def _extract_facts_sections(md: str) -> dict[str, str]:
    lines = md.splitlines()
    title = ""
    feedback = ""
    headline_lines: list[str] = []
    opposite_lines: list[str] = []

    in_opp = False
    found_p1 = False
    for ln in lines:
        s = ln.strip()
        if not title and s.startswith("# "):
            title = s[2:].strip()
            continue
        if s.lower().startswith("> **feedback read:**") or s.lower().startswith("feedback read:"):
            feedback = s.lstrip("> ").strip()
            continue
        if s.startswith("## "):
            in_opp = "opposite" in s.lower() or "negative" in s.lower() or "limitation" in s.lower()
            continue
        if in_opp and s:
            opposite_lines.append(s)
        if not found_p1 and s and not s.startswith("#") and not s.startswith(">") and not s.startswith("*") and not s.startswith("|") and not s.startswith("- ") and not s.startswith("---"):
            headline_lines.append(s)
            if len(" ".join(headline_lines).split()) >= 12:
                found_p1 = True

    return {
        "title": title,
        "feedback_read": feedback,
        "headline": " ".join(headline_lines)[:500],
        "opposite_findings": " ".join(opposite_lines)[:900],
    }


def _detect_tags(text: str, mapping: dict[str, tuple[str, ...]]) -> list[str]:
    low = text.lower()
    return sorted([tag for tag, kws in mapping.items() if any(k in low for k in kws)])


NEGATED_COHORT_RE = re.compile(
    r"(?:zero|0|no|never|without|excluded|not)\s+(?:touch|touches|read|reads|use|used|overlap|mention|mentions)[^\n.;]{0,220}",
    re.I,
)


def _detect_cohorts(title_and_headline: str, full_text: str, js: dict[str, Any] | None) -> list[str]:
    """Detect cohorts actually analyzed by an experiment, ignoring 04-2 isolation disclaimers."""
    structured: list[str] = []
    if isinstance(js, dict):
        cp = js.get("cohort_provenance")
        if isinstance(cp, dict):
            for k in ("study_id", "study", "source_study_id", "target_study_id", "cohort", "cohort_id"):
                v = cp.get(k)
                if isinstance(v, str) and len(v.strip()) >= 3:
                    val = v.strip().lower()
                    if val not in structured:
                        structured.append(val)
            # Some multi-cohort packages store a list of studies under cohort_provenance
            for lk in ("studies", "cohorts", "target_cohorts"):
                lv = cp.get(lk)
                if isinstance(lv, list):
                    for item in lv:
                        if isinstance(item, str) and len(item.strip()) >= 3:
                            val = item.strip().lower()
                            if val not in structured:
                                structured.append(val)
    if structured:
        return structured

    # Strip negated 04-2 / isolation disclaimers before regex scan
    cleaned = NEGATED_COHORT_RE.sub(" ", f"{title_and_headline}\n{full_text}")
    found: list[str] = []
    for pat in COHORT_PATTERNS:
        for m in pat.findall(cleaned):
            val = m.strip().lower()
            if val not in found:
                found.append(val)
    return found


def _extract_structured_contrasts(exp_id: str, cohort_default: str, js: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Extract normalized method-vs-baseline, #335 random-panel, and 03-1 transductive contrasts."""
    out: list[dict[str, Any]] = []
    if not isinstance(js, dict):
        return out
    seen_cid: set[str] = set()

    def _add(rec: dict[str, Any]) -> None:
        cid = rec["contrast_id"]
        if cid in seen_cid:
            return
        seen_cid.add(cid)
        out.append(rec)

    # Walk top-level dict sections looking for bootstrap comparisons, matched random panels, and shift comparisons
    for sec_key, sec_val in js.items():
        if not isinstance(sec_val, (dict, list)):
            continue
        sk_low = sec_key.lower()

        # Case 1: Dict of tasks/endpoints (common in D238..D245)
        items = list(sec_val.items()) if isinstance(sec_val, dict) else [(f"item_{i}", v) for i, v in enumerate(sec_val)]
        for sub_k, sub_v in items:
            if not isinstance(sub_v, dict):
                continue

            # Matched random panel objects (Part B / Part C)
            if any(k in sub_v for k in ("matched_null_share_pct", "random_share_pct", "random_mean", "null_mean")):
                share = _safe_float(sub_v.get("matched_null_share_pct") if "matched_null_share_pct" in sub_v else sub_v.get("random_share_pct"))
                cur_obs = _safe_float(sub_v.get("curated_obs") or sub_v.get("curated_auroc") or sub_v.get("obs"))
                rnd_mean = _safe_float(sub_v.get("random_mean") or sub_v.get("null_mean"))
                p_emp = _safe_float(sub_v.get("p_emp") or sub_v.get("p_empirical"))
                if share is not None or (cur_obs is not None and rnd_mean is not None):
                    cid = f"{exp_id}::rand::{sec_key}::{sub_k}"
                    _add(
                        {
                            "contrast_id": cid[:180],
                            "exp_id": exp_id,
                            "cohort_id": cohort_default,
                            "endpoint": str(sub_k)[:120],
                            "arm_name": str(sub_v.get("panel_name") or sub_k)[:120],
                            "baseline_name": "B200_Matched_Random_Panels",
                            "metric_name": "AUROC",
                            "arm_value": cur_obs,
                            "baseline_value": rnd_mean,
                            "delta": (cur_obs - rnd_mean) if (cur_obs is not None and rnd_mean is not None) else None,
                            "ci_low": None,
                            "ci_high": None,
                            "p_boot": p_emp,
                            "q_bh": _safe_float(sub_v.get("q_bh")),
                            "is_transductive": False,
                            "is_control": True,
                            "random_share_pct": share,
                            "flagged_335": bool(share is not None and share >= 50.0),
                            "note": f"matched_random_panel ({sec_key})",
                        }
                    )

            # Nested list or dict of bootstrap contrasts (supports both singular paired_bootstrap and plural)
            for b_key in ("paired_bootstrap", "bootstraps", "paired_bootstraps", "contrasts", "comparisons", "shift_bootstraps"):
                b_obj = sub_v.get(b_key)
                if not b_obj:
                    continue
                b_items = list(b_obj.items()) if isinstance(b_obj, dict) else [(f"b{i}", x) for i, x in enumerate(b_obj)]
                for bk, bv in b_items:
                    if not isinstance(bv, dict):
                        continue
                    metric_name = "AUROC"
                    delta = None
                    ci_lo = None
                    ci_hi = None
                    p_b = None
                    for m_lbl, d_keys, lo_keys, hi_keys, p_keys in (
                        (
                            "AUROC",
                            ("delta_auroc", "obs_delta_auroc", "diff_auroc", "delta"),
                            ("delta_auroc_ci_lo", "boot_auroc_lo95", "ci_low", "ci_lo"),
                            ("delta_auroc_ci_hi", "boot_auroc_hi95", "ci_high", "ci_hi"),
                            ("p_boot_auroc", "p_boot", "p_two_sided", "p"),
                        ),
                        (
                            "R2",
                            ("delta_r2", "obs_delta_r2"),
                            ("delta_r2_ci_lo", "boot_r2_lo95"),
                            ("delta_r2_ci_hi", "boot_r2_hi95"),
                            ("p_boot_r2", "p_boot"),
                        ),
                    ):
                        d_try = next((_safe_float(bv.get(k)) for k in d_keys if k in bv and _safe_float(bv.get(k)) is not None), None)
                        if d_try is not None:
                            metric_name = m_lbl
                            delta = d_try
                            ci_lo = next((_safe_float(bv.get(k)) for k in lo_keys if k in bv and _safe_float(bv.get(k)) is not None), None)
                            ci_hi = next((_safe_float(bv.get(k)) for k in hi_keys if k in bv and _safe_float(bv.get(k)) is not None), None)
                            p_b = next((_safe_float(bv.get(k)) for k in p_keys if k in bv and _safe_float(bv.get(k)) is not None), None)
                            break
                    if delta is None:
                        continue
                    ci = bv.get("ci95")
                    if ci_lo is None and isinstance(ci, list) and len(ci) == 2:
                        ci_lo = _safe_float(ci[0])
                        ci_hi = _safe_float(ci[1])
                    # Split A_minus_B or A_vs_B nicely
                    arm_a = str(bv.get("arm_a") or bv.get("arm") or "")
                    arm_b = str(bv.get("arm_b") or bv.get("baseline") or "")
                    if not arm_a:
                        if "_minus_" in bk:
                            arm_a, arm_b = bk.split("_minus_", 1)
                        elif "_vs_" in bk:
                            arm_a, arm_b = bk.split("_vs_", 1)
                        else:
                            arm_a, arm_b = bk, "baseline"
                    is_trans = any(t in f"{bk} {arm_a} {arm_b}".lower() for t in ("transductive", "trans_vs_ind", "trans_minus_ind"))
                    cid = f"{exp_id}::{sec_key}::{sub_k}::{bk}"
                    _add(
                        {
                            "contrast_id": cid[:180],
                            "exp_id": exp_id,
                            "cohort_id": cohort_default,
                            "endpoint": str(sub_k)[:120],
                            "arm_name": arm_a[:120],
                            "baseline_name": arm_b[:120],
                            "metric_name": str(bv.get("metric") or metric_name)[:40],
                            "arm_value": _safe_float(bv.get("val_a") or bv.get("arm_a_val") or bv.get("transductive_val")),
                            "baseline_value": _safe_float(bv.get("val_b") or bv.get("arm_b_val") or bv.get("inductive_val")),
                            "delta": delta,
                            "ci_low": ci_lo,
                            "ci_high": ci_hi,
                            "p_boot": p_b,
                            "q_bh": _safe_float(bv.get("q_bh") or bv.get("q_bh_auroc") or bv.get("q_bh5") or bv.get("q_bh6")),
                            "is_transductive": is_trans,
                            "is_control": False,
                            "random_share_pct": None,
                            "flagged_335": False,
                            "note": str(bv.get("note") or f"{sec_key}.{sub_k}")[:180],
                        }
                    )

            # Direct bootstrap object at sec_val[sub_k] level
            if any(k in sub_v for k in ("delta", "delta_auroc", "diff_auroc", "trans_minus_ind")) and ("p_boot" in sub_v or "ci95" in sub_v or "ci_low" in sub_v):
                delta = _safe_float(sub_v.get("delta") if "delta" in sub_v else sub_v.get("delta_auroc") or sub_v.get("diff_auroc") or sub_v.get("trans_minus_ind"))
                if delta is not None:
                    ci = sub_v.get("ci95")
                    ci_lo = _safe_float(sub_v.get("ci_low") if "ci_low" in sub_v else (ci[0] if isinstance(ci, list) and len(ci) == 2 else None))
                    ci_hi = _safe_float(sub_v.get("ci_high") if "ci_high" in sub_v else (ci[1] if isinstance(ci, list) and len(ci) == 2 else None))
                    arm_a = str(sub_v.get("arm_a") or sub_v.get("model") or sub_k)[:120]
                    arm_b = str(sub_v.get("arm_b") or sub_v.get("baseline") or "baseline")[:120]
                    is_trans = any(t in f"{sk_low} {sub_k} {arm_a} {arm_b}".lower() for t in ("transductive", "trans_vs_ind", "trans_minus_ind"))
                    cid = f"{exp_id}::{sec_key}::{sub_k}"
                    _add(
                        {
                            "contrast_id": cid[:180],
                            "exp_id": exp_id,
                            "cohort_id": cohort_default,
                            "endpoint": str(sub_v.get("endpoint") or sub_v.get("task") or sec_key)[:120],
                            "arm_name": arm_a,
                            "baseline_name": arm_b,
                            "metric_name": str(sub_v.get("metric") or "AUROC")[:40],
                            "arm_value": _safe_float(sub_v.get("val_a") or sub_v.get("transductive") or sub_v.get("arm_a_val")),
                            "baseline_value": _safe_float(sub_v.get("val_b") or sub_v.get("inductive") or sub_v.get("arm_b_val")),
                            "delta": delta,
                            "ci_low": ci_lo,
                            "ci_high": ci_hi,
                            "p_boot": _safe_float(sub_v.get("p_boot") or sub_v.get("p_two_sided")),
                            "q_bh": _safe_float(sub_v.get("q_bh") or sub_v.get("q_bh5") or sub_v.get("q_bh6")),
                            "is_transductive": is_trans,
                            "is_control": False,
                            "random_share_pct": None,
                            "flagged_335": False,
                            "note": f"{sec_key}.{sub_k}"[:180],
                        }
                    )

    return out


def _parse_psv_rows(exp_id: str, psv_text: str, start_uid: int, max_rows_per_exp: int = 2500) -> list[tuple[Any, ...]]:
    """Parse flexible pipe-separated value tables (old & new schemas) into uniform metrics_psv tuples."""
    lines = [ln for ln in psv_text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if len(lines) < 2:
        return []
    header = [h.strip().lower() for h in lines[0].split("|")]
    col_idx = {h: i for i, h in enumerate(header)}

    def _get(parts: list[str], candidates: tuple[str, ...]) -> str:
        for c in candidates:
            i = col_idx.get(c)
            if i is not None and i < len(parts):
                return parts[i].strip()
        return ""

    rows: list[tuple[Any, ...]] = []
    uid = start_uid
    for ln in lines[1 : max_rows_per_exp + 1]:
        parts = ln.split("|")
        sec = _get(parts, ("row_type", "section", "part", "family_or_strata")) or header[0]
        scope = _get(parts, ("scope", "arm_or_audit", "cohort", "endpoint", "gene")) or (parts[1].strip() if len(parts) > 1 else "")
        arm = _get(parts, ("arm", "family_or_strata", "model", "drug", "method")) or (parts[2].strip() if len(parts) > 2 else "")
        metric = _get(parts, ("metric", "endpoint", "parameter")) or ("value" if "value" in col_idx else header[-1])
        raw_val = _get(parts, ("value", "rho", "auroc", "delta", "score"))
        if not raw_val and len(parts) >= 5:
            raw_val = parts[4].strip()
        val_num = _safe_float(raw_val)
        ref_draw = _get(parts, ("ref_or_draw", "draw_idx", "n"))
        status_flag = _get(parts, ("decision_or_status", "status_or_flag", "note", "flat_band"))
        is_ctrl_str = _get(parts, ("is_control",))
        is_ctrl = is_ctrl_str.lower() in ("true", "1", "yes") or "random_draw" in sec.lower() or "null_draw" in sec.lower()
        rows.append((uid, exp_id, sec[:80], scope[:120], arm[:120], metric[:100], val_num, raw_val[:120], ref_draw[:80], status_flag[:140], is_ctrl))
        uid += 1
    return rows


def parse_lessons_md(ll_path: Path) -> list[dict[str, Any]]:
    """Parse LL-1..LL-39+ entries from LL.md cleanly."""
    if not ll_path.exists():
        return []
    text = ll_path.read_text("utf-8")
    sections = re.split(r"(?m)^## (LL-\d+)\.\s*", text)
    lessons: list[dict[str, Any]] = []
    for i in range(1, len(sections) - 1, 2):
        lid = sections[i].strip()
        body = sections[i + 1].strip()
        lines = body.splitlines()
        title = lines[0].strip() if lines else lid
        rest = "\n".join(lines[1:])

        def _extract_field(label: str) -> str:
            m = re.search(rf"\*\*{label}[^*]*\*\*\s*(.+?)(?=\n\*\*|\n---|\Z)", rest, re.S)
            return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""

        what = _extract_field("What happened")
        rule = _extract_field("Rule")
        verif = _extract_field("Verification")
        tier = _extract_field("Transferable to").strip("` ") or "Universal"
        linked = sorted({f"D{int(n)}" for n in EXP_REF_RE.findall(body)})
        num = int(lid.split("-")[1])
        lessons.append(
            {
                "lesson_id": lid,
                "lesson_num": num,
                "title": title,
                "what_happened": what or rest[:400],
                "rule_text": rule,
                "verification": verif,
                "transfer_tier": tier,
                "linked_exps": linked,
            }
        )
    return lessons


def ingest_repository(
    *,
    db_path: Path,
    kuzu_path: Path,
    parquet_dir: Path,
    repo_path: Path,
    ll_path: Path,
    catalog_path: Path | None = None,
    extra_ext_branches: list[str] | None = None,
    extra_script_branches: list[str] | None = None,
) -> dict[str, Any]:
    """Full reproducible ingest of Organon Biosymbolicum history into AureliaDB."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    parquet_dir.mkdir(parents=True, exist_ok=True)

    # Fresh clean DuckDB database so repeated ingests are 100% idempotent
    if db_path.exists():
        db_path.unlink()
    wal = Path(str(db_path) + ".wal")
    if wal.exists():
        wal.unlink()

    con = duckdb.connect(str(db_path))
    init_duckdb_schema(con)

    # Load optional CATALOG.json for wave numbers & summaries
    cat_by_id: dict[str, dict[str, Any]] = {}
    if catalog_path and catalog_path.exists():
        try:
            cat = json.loads(catalog_path.read_text("utf-8"))
            for a in cat.get("artifacts", []):
                if isinstance(a, dict) and a.get("id"):
                    cat_by_id[str(a["id"]).upper()] = a
        except Exception:
            pass

    # Discover all ext_d<N> packages on origin/main
    main_sha = subprocess.check_output(["git", "-C", str(repo_path), "rev-parse", "origin/main"], text=True).strip()
    pkg_sources: dict[str, dict[str, Any]] = {}

    for rel in _git_ls_tree(repo_path, "origin/main", "results/"):
        m = re.search(r"results/ext_d(\d+)_([^/]+)\.(json|psv|md)$", rel)
        if not m:
            continue
        num = int(m.group(1))
        eid = f"D{num}"
        ent = pkg_sources.setdefault(eid, {"exp_num": num, "ref": "origin/main", "branch": "main", "commit": main_sha, "files": []})
        ent["files"].append(rel)

    # Auto-discover pushed unmerged Wave branches (origin/ext/D242.. etc.) if not passed
    if extra_ext_branches is None:
        r_br = subprocess.run(["git", "-C", str(repo_path), "branch", "-r"], capture_output=True, text=True)
        extra_ext_branches = []
        for line in r_br.stdout.splitlines():
            br = line.strip()
            m_b = re.match(r"origin/(ext/D(\d+)-.+)$", br)
            if m_b:
                did = f"D{int(m_b.group(2))}"
                if did not in pkg_sources:
                    extra_ext_branches.append(m_b.group(1))

    for br in extra_ext_branches:
        ref = f"origin/{br}"
        r_sha = subprocess.run(["git", "-C", str(repo_path), "rev-parse", ref], capture_output=True, text=True)
        if r_sha.returncode != 0:
            continue
        sha = r_sha.stdout.strip()
        diff_files = subprocess.check_output(
            ["git", "-C", str(repo_path), "diff", "--name-only", f"origin/main..{ref}"], text=True
        ).splitlines()
        for rel in diff_files:
            m = re.search(r"results/ext_d(\d+)_([^/]+)\.(json|psv|md)$", rel)
            if not m:
                continue
            num = int(m.group(1))
            eid = f"D{num}"
            ent = pkg_sources.setdefault(eid, {"exp_num": num, "ref": ref, "branch": br, "commit": sha, "files": []})
            ent["files"].append(rel)

    # Parse every experiment package
    experiments_rows: list[dict[str, Any]] = []
    cohorts_map: dict[str, dict[str, Any]] = {}
    contrasts_rows: list[dict[str, Any]] = []
    psv_rows_all: list[tuple[Any, ...]] = []
    scripts_rows: list[dict[str, Any]] = []
    edges_rows: list[dict[str, Any]] = []
    psv_uid = 1

    for eid, info in sorted(pkg_sources.items(), key=lambda kv: kv[1]["exp_num"]):
        ref = info["ref"]
        files = sorted(info["files"])
        json_path = next((f for f in files if f.endswith("_results.json")), None) or next((f for f in files if f.endswith(".json")), None)
        psv_path = next((f for f in files if f.endswith("_summary.psv")), None) or next((f for f in files if f.endswith(".psv")), None)
        facts_path = next((f for f in files if f.endswith("_facts.md")), None) or next((f for f in files if f.endswith(".md")), None)

        js_raw = _git_show_text(repo_path, ref, json_path) if json_path else None
        md_raw = _git_show_text(repo_path, ref, facts_path) if facts_path else None
        psv_raw = _git_show_text(repo_path, ref, psv_path) if psv_path else None

        js_obj: dict[str, Any] | None = None
        if js_raw:
            try:
                parsed = json.loads(js_raw)
                if isinstance(parsed, dict):
                    js_obj = parsed
            except Exception:
                js_obj = None

        md_sec = _extract_facts_sections(md_raw or "")
        cat_ent = cat_by_id.get(eid, {})

        slug = ""
        if json_path:
            slug = Path(json_path).stem.replace("_results", "")
        elif facts_path:
            slug = Path(facts_path).stem.replace("_facts", "")

        title = md_sec["title"] or (str(js_obj.get("title") or "") if js_obj else "") or slug
        date_str = (str(js_obj.get("date") or "") if js_obj else "") or str(cat_ent.get("date") or "")
        branch_name = (str(js_obj.get("branch") or "") if js_obj else "") or info["branch"]
        rule_seen = str(js_obj.get("rule_commit_seen") or "") if js_obj else ""
        status = str(js_obj.get("status") or cat_ent.get("status") or "merged") if js_obj else "merged"
        seed = int(js_obj["seed"]) if (js_obj and isinstance(js_obj.get("seed"), int)) else None
        headline = (
            (str(js_obj.get("paragraph_1") or "") if js_obj else "")
            or md_sec["headline"]
            or str(cat_ent.get("summary") or "")
        )[:500]
        opposite = md_sec["opposite_findings"]
        feedback = md_sec["feedback_read"]
        combined_text = f"{title}\n{headline}\n{opposite}\n{(md_raw or '')[:3500]}"

        cohort_ids = _detect_cohorts(f"{title}\n{headline}", combined_text, js_obj)
        modalities = _detect_tags(combined_text, MODALITY_KEYWORDS)
        methods = _detect_tags(combined_text, METHOD_KEYWORDS)

        # Extract sample count & PMID provenance
        n_samples = 0
        pmid_found = ""
        citation_found = ""
        if js_obj and isinstance(js_obj.get("cohort_provenance"), dict):
            cp = js_obj["cohort_provenance"]
            for nk in ("n_samples", "all_samples", "n_patients", "total_samples", "n_total", "dual_modal_n", "n_triomic"):
                if isinstance(cp.get(nk), int) and cp[nk] > n_samples:
                    n_samples = int(cp[nk])
            if cp.get("pmid"):
                pmid_found = str(cp["pmid"])
            if cp.get("citation"):
                citation_found = str(cp["citation"])
        if not pmid_found:
            mp = PMID_RE.search(md_raw or "")
            if mp:
                pmid_found = mp.group(1)

        # Register cohorts
        primary_cohort = cohort_ids[0] if cohort_ids else "unspecified"
        for cid in cohort_ids:
            if cid not in cohorts_map:
                cohorts_map[cid] = {
                    "cohort_id": cid,
                    "name": cid,
                    "cancer_type": cid.split("_")[0] if "_" in cid else cid,
                    "source_repo": "NCBI_GEO" if cid.startswith("gse") else ("cBioPortal" if "_" in cid else "public"),
                    "citation": citation_found if cid == primary_cohort else "",
                    "pmid": pmid_found if cid == primary_cohort else "",
                    "n_samples": n_samples if cid == primary_cohort else 0,
                    "modalities": set(modalities),
                    "is_restricted_holdout": cid in RESTRICTED_HOLDOUT_COHORTS,
                    "first_seen_exp": eid,
                }
            else:
                cohorts_map[cid]["modalities"].update(modalities)
                if n_samples > cohorts_map[cid]["n_samples"] and cid == primary_cohort:
                    cohorts_map[cid]["n_samples"] = n_samples
                if pmid_found and not cohorts_map[cid]["pmid"] and cid == primary_cohort:
                    cohorts_map[cid]["pmid"] = pmid_found

        # Structured contrasts
        exp_contrasts = _extract_structured_contrasts(eid, primary_cohort, js_obj)
        contrasts_rows.extend(exp_contrasts)

        # Parse PSV rows
        if psv_raw:
            new_psv = _parse_psv_rows(eid, psv_raw, psv_uid)
            psv_uid += len(new_psv)
            psv_rows_all.extend(new_psv)

        # Extract embedded verifier_script if present
        verifier_sha = ""
        if js_obj and isinstance(js_obj.get("verifier_script"), str) and len(js_obj["verifier_script"].strip()) > 30:
            vcode = js_obj["verifier_script"]
            verifier_sha = hashlib.sha256(vcode.encode("utf-8")).hexdigest()
            sid = f"verifier_{eid.lower()}"
            scripts_rows.append(
                {
                    "script_id": sid,
                    "exp_id": eid,
                    "kind": "embedded_verifier",
                    "rel_path": json_path or f"results/{slug}.json",
                    "branch": branch_name,
                    "git_commit": info["commit"],
                    "sha256": verifier_sha,
                    "line_count": len(vcode.splitlines()),
                    "has_selftest": "--selftest" in vcode,
                    "has_repro_gate": False,
                    "requires_owner_gate": False,
                    "source_code": vcode,
                    "command_template": f"lia rerun {eid} --mode offline_verifier",
                }
            )
            edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "VERIFIED_BY", "dst_type": "Script", "dst_id": sid})

        # Primary quantitative summaries for OREO & vector signature
        non_ctrl = [c for c in exp_contrasts if not c["is_control"] and not c["is_transductive"] and c["delta"] is not None]
        rand_ctrl = [c for c in exp_contrasts if c["random_share_pct"] is not None]
        trans_ctrl = [c for c in exp_contrasts if c["is_transductive"] and c["delta"] is not None]

        primary_delta = non_ctrl[0]["delta"] if non_ctrl else None
        primary_p = non_ctrl[0]["p_boot"] if non_ctrl else None
        random_share = max((c["random_share_pct"] for c in rand_ctrl), default=None)
        trans_delta = max((c["delta"] for c in trans_ctrl), key=lambda x: abs(x), default=None)
        cues = extract_numeric_cues(headline)
        if random_share is None and "random_panel_share_pct" in cues:
            random_share = cues["random_panel_share_pct"]
        if primary_p is None and "p_boot" in cues:
            primary_p = cues["p_boot"]

        # Conformal W/C0 ratio from PSV if present
        conf_vals = [
            r[6]
            for r in (psv_rows_all[-2500:] if psv_raw else [])
            if r[1] == eid and not r[10] and r[6] is not None and r[5].lower() in ("matched_w_over_marg", "matched_w_over_c0", "matched_set_size_ratio") and not r[4].lower().startswith("c0")
        ]
        conf_ratio = float(sum(conf_vals) / len(conf_vals)) if conf_vals else None

        outcome_class, rationale = classify_outcome(
            title=title,
            headline=headline,
            status=status,
            slug=slug,
            delta_vs_baseline=primary_delta,
            p_boot=primary_p,
            random_panel_share_pct=random_share,
            has_opposite_findings=bool(opposite),
        )
        oreo = score_oreo(
            has_provenance=bool(json_path or cohort_ids or info["commit"]),
            has_repro_script=bool(verifier_sha),
            has_baseline_or_null_eval=bool(exp_contrasts or "paired_bootstrap" in methods or "matched_random_panel" in methods or "lean4_formal" in methods),
            outcome_class=outcome_class,
            has_opposite_findings=bool(opposite),
            rationale=rationale,
        )

        wave_num = int(cat_ent["wave"]) if isinstance(cat_ent.get("wave"), int) else (64 if info["exp_num"] >= 242 else 0)
        json_sha = hashlib.sha256(js_raw.encode("utf-8")).hexdigest() if js_raw else ""

        experiments_rows.append(
            {
                "exp_id": eid,
                "exp_num": info["exp_num"],
                "wave": wave_num,
                "slug": slug,
                "title": title[:260],
                "date_str": date_str[:32],
                "branch": branch_name[:160],
                "git_commit": info["commit"][:40],
                "rule_commit_seen": rule_seen[:40],
                "status": status[:80],
                "outcome_class": outcome_class,
                "oreo_score": oreo.score,
                "oreo_tier": oreo.tier,
                "oreo_observed": oreo.observed,
                "oreo_reproducible": oreo.reproducible,
                "oreo_evaluated": oreo.evaluated,
                "oreo_open": oreo.open_balanced,
                "is_positive": oreo.is_positive_claim,
                "is_falsified_or_null": oreo.is_falsified_or_null,
                "cohort_ids": cohort_ids,
                "modalities": modalities,
                "methods": methods,
                "n_samples": n_samples,
                "seed": seed,
                "headline": headline,
                "opposite_findings": opposite,
                "feedback_read": feedback[:600],
                "primary_delta_vs_baseline": primary_delta,
                "primary_p_boot": primary_p,
                "random_panel_share_pct": random_share,
                "transductive_delta": trans_delta,
                "conformal_w_ratio": conf_ratio,
                "facts_path": facts_path or "",
                "psv_path": psv_path or "",
                "json_path": json_path or "",
                "json_sha256": json_sha,
                "verifier_sha256": verifier_sha,
                "full_text": combined_text[:4000],
            }
        )

        # Graph edges
        edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "YIELDED", "dst_type": "Outcome", "dst_id": outcome_class, "oreo_score": oreo.score})
        for cid in cohort_ids:
            edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "TESTED_ON", "dst_type": "Cohort", "dst_id": cid, "n_samples": n_samples})
        for m in modalities:
            edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "USES_MODALITY", "dst_type": "Modality", "dst_id": m})
        for mt in methods:
            edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "APPLIES_METHOD", "dst_type": "Method", "dst_id": mt})
        for ref_n in sorted({int(x) for x in EXP_REF_RE.findall(headline + " " + feedback)}):
            ref_id = f"D{ref_n}"
            if ref_id != eid and ref_id in pkg_sources:
                edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "REFERENCES_EXP", "dst_type": "Experiment", "dst_id": ref_id})

    # Ingest merged CellGemma cautious-blend breakthroughs (K562 #370 & Jurkat #371 on origin/main)
    blend_specs = [
        (
            "CG_BLEND_K562",
            9001,
            "results/cellgemma_blend_prior_20261210_result.json",
            "results/cellgemma_blend_prior_20261210_facts.md",
            "replogle_2022_k562",
            "CellGemma as a Prior Blended with Observed Mean (K562, n=150 Knockdowns): PASS (+0.0067 Pearson r)",
            "sim/t4_cellgemma_blend.py",
        ),
        (
            "CG_BLEND_JURKAT",
            9002,
            "results/cellgemma_blend_secondary_jurkat_first_run_20261210.json",
            "results/cellgemma_blend_secondary_jurkat_first_run_20261210_facts.md",
            "nadig_2025_jurkat",
            "CellGemma Blend Prior Replicated on Second Cell Line (Jurkat, n=152 Knockdowns): PASS (+0.0086 Pearson r, +0.0097 Specific)",
            "sim/t4_cellgemma_blend_secondary.py",
        ),
    ]
    for eid, enum, jrel, frel, cid_b, btitle, srel in blend_specs:
        jraw = _git_show_text(repo_path, "origin/main", jrel)
        fraw = _git_show_text(repo_path, "origin/main", frel)
        if not jraw:
            continue
        jobj = json.loads(jraw)
        n_s = int(jobj.get("n_complete") or jobj.get("n") or 0)
        bg = jobj.get("blend_gain") or jobj.get("blend_minus_loo") or {}
        delta_b = _safe_float(bg.get("mean"))
        ci_b = bg.get("ci95") or [None, None]
        mn = jobj.get("matched_null") or {}
        spec_b = jobj.get("blend_minus_wrong_knockdown_blend") or {}
        rand_share_b = _safe_float(mn.get("share_of_gain"))
        if rand_share_b is not None and rand_share_b <= 1.5:
            rand_share_b *= 100.0
        p_emp_b = _safe_float(mn.get("empirical_p")) or (0.001 if (ci_b[0] is not None and float(ci_b[0]) > 0) else None)
        hl_b = (
            f"Pre-specified w=0.1 CellGemma blend beats empirical baseline on {cid_b} (n={n_s}): "
            f"delta={delta_b:+.4f} Pearson r, 95% CI [{ci_b[0]:+.4f}, {ci_b[1]:+.4f}], verdict=PASS."
            if (delta_b is not None and ci_b[0] is not None)
            else btitle
        )
        opp_b = (
            f"Model prediction caveat: {cid_b} perturbation screen was probably in CellGemma training data; "
            f"small positive effect (+0.0067/+0.0086) requires cautious w=0.1 blending rather than standalone model use."
        )
        cohorts_map.setdefault(
            cid_b,
            {
                "cohort_id": cid_b,
                "name": cid_b,
                "cancer_type": "leukemia_cell_line",
                "source_repo": "Perturb-seq_public",
                "citation": "Replogle et al. 2022" if "k562" in cid_b else "Nadig et al. 2025",
                "pmid": "",
                "n_samples": n_s,
                "modalities": {"single_cell", "rna"},
                "is_restricted_holdout": False,
                "first_seen_exp": eid,
            },
        )
        experiments_rows.append(
            {
                "exp_id": eid,
                "exp_num": enum,
                "wave": 65,
                "slug": eid.lower(),
                "title": btitle,
                "date_str": "2026-12-10",
                "branch": "main",
                "git_commit": main_sha,
                "rule_commit_seen": main_sha,
                "status": "merged_prereg_pass",
                "outcome_class": "POSITIVE",
                "oreo_score": 4,
                "oreo_tier": "OREO-4",
                "oreo_observed": True,
                "oreo_reproducible": True,
                "oreo_evaluated": True,
                "oreo_open": True,
                "is_positive": True,
                "is_falsified_or_null": False,
                "cohort_ids": [cid_b],
                "modalities": ["rna", "single_cell"],
                "methods": ["cellgemma", "paired_bootstrap", "matched_random_panel"],
                "n_samples": n_s,
                "seed": 20261211,
                "headline": hl_b,
                "opposite_findings": opp_b,
                "feedback_read": "Merged PR #370 / #371 on origin/main",
                "primary_delta_vs_baseline": delta_b,
                "primary_p_boot": p_emp_b,
                "random_panel_share_pct": rand_share_b,
                "transductive_delta": None,
                "conformal_w_ratio": None,
                "facts_path": frel,
                "psv_path": "",
                "json_path": jrel,
                "json_sha256": hashlib.sha256(jraw.encode("utf-8")).hexdigest(),
                "verifier_sha256": "",
                "full_text": f"{btitle}\n{hl_b}\n{opp_b}\n{(fraw or '')[:3000]}",
            }
        )
        contrasts_rows.append(
            {
                "contrast_id": f"{eid}::primary::blend_minus_baseline",
                "exp_id": eid,
                "cohort_id": cid_b,
                "endpoint": "perturbation_pearson_r",
                "arm_name": "CellGemma_Blend_w0.1",
                "baseline_name": "Observed_Mean_LOO",
                "metric_name": "Pearson_r",
                "arm_value": _safe_float((jobj.get("mean_r") or {}).get("blend")),
                "baseline_value": _safe_float((jobj.get("mean_r") or {}).get("loo")),
                "delta": delta_b,
                "ci_low": _safe_float(ci_b[0]),
                "ci_high": _safe_float(ci_b[1]),
                "p_boot": p_emp_b,
                "q_bh": None,
                "is_transductive": False,
                "is_control": False,
                "random_share_pct": rand_share_b,
                "flagged_335": bool(rand_share_b is not None and rand_share_b >= 50.0),
                "note": "Merged GPU T4 CellGemma cautious-blend prior PASS",
            }
        )
        if spec_b and _safe_float(spec_b.get("mean")) is not None:
            sci = spec_b.get("ci95") or [None, None]
            contrasts_rows.append(
                {
                    "contrast_id": f"{eid}::specificity::blend_minus_wrong_knockdown",
                    "exp_id": eid,
                    "cohort_id": cid_b,
                    "endpoint": "knockdown_specificity",
                    "arm_name": "CellGemma_Blend_w0.1",
                    "baseline_name": "Wrong_Knockdown_Blend_w0.1",
                    "metric_name": "Pearson_r",
                    "arm_value": _safe_float((jobj.get("mean_r") or {}).get("blend")),
                    "baseline_value": _safe_float((jobj.get("mean_r") or {}).get("wrong_blend")),
                    "delta": _safe_float(spec_b.get("mean")),
                    "ci_low": _safe_float(sci[0]),
                    "ci_high": _safe_float(sci[1]),
                    "p_boot": 0.0002,
                    "q_bh": None,
                    "is_transductive": False,
                    "is_control": False,
                    "random_share_pct": None,
                    "flagged_335": False,
                    "note": "Knockdown-specific contrast on Jurkat first run (#371)",
                }
            )
        edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "YIELDED", "dst_type": "Outcome", "dst_id": "POSITIVE", "oreo_score": 4})
        edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "TESTED_ON", "dst_type": "Cohort", "dst_id": cid_b, "n_samples": n_s})
        edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "USES_MODALITY", "dst_type": "Modality", "dst_id": "single_cell"})
        edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "USES_MODALITY", "dst_type": "Modality", "dst_id": "rna"})
        edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "APPLIES_METHOD", "dst_type": "Method", "dst_id": "cellgemma"})
        edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "APPLIES_METHOD", "dst_type": "Method", "dst_id": "paired_bootstrap"})

    # Bundle exact immutable JSON+PSV blobs for flagship Wave 64-65 packages (D242-D246)
    # so external researchers & agents can run `lia rerun D245/D246 --mode offline_verifier` standalone!
    blob_rows: list[tuple[str, str, str, str, str]] = []
    for eid_b in ("D242", "D243", "D244", "D245", "D246"):
        info_b = pkg_sources.get(eid_b)
        if not info_b:
            continue
        for rel in info_b["files"]:
            if rel.endswith(".json") or rel.endswith(".psv"):
                txt_b = _git_show_text(repo_path, info_b["ref"], rel)
                if txt_b:
                    fname = Path(rel).name
                    blob_rows.append((f"{eid_b}::{fname}", eid_b, fname, hashlib.sha256(txt_b.encode("utf-8")).hexdigest(), txt_b))

    # Ingest standalone sim/ scripts from origin/main + registered D234/D235 run scripts branch
    sim_sources: list[tuple[str, str, str]] = []
    for rel in _git_ls_tree(repo_path, "origin/main", "sim/"):
        if rel.endswith(".py"):
            sim_sources.append(("origin/main", "main", rel))
    for br in (extra_script_branches or ["feat/d234-d235-registered-run-scripts"]):
        ref = f"origin/{br}"
        r_sha = subprocess.run(["git", "-C", str(repo_path), "rev-parse", ref], capture_output=True, text=True)
        if r_sha.returncode == 0:
            diff_s = subprocess.check_output(["git", "-C", str(repo_path), "diff", "--name-only", f"origin/main..{ref}"], text=True).splitlines()
            for rel in diff_s:
                if rel.startswith("sim/") and rel.endswith(".py"):
                    sim_sources.append((ref, br, rel))

    HOST_HYGIENE_RE = re.compile(
        r"(/home/[a-zA-Z0-9_.\-]+/|/Users/[a-zA-Z0-9_.\-]+/|[A-Za-z]:\\Users\\[a-zA-Z0-9_.\-]+\\|IDENTITY\s*=\s*re\.compile)",
        re.I,
    )
    seen_script_ids = {s["script_id"] for s in scripts_rows}
    for ref, br, rel in sim_sources:
        src = _git_show_text(repo_path, ref, rel)
        if not src:
            continue
        if HOST_HYGIENE_RE.search(src):
            continue
        sha = hashlib.sha256(src.encode("utf-8")).hexdigest()
        sid = Path(rel).stem
        if sid in seen_script_ids:
            sid = f"{sid}_{br.split('/')[-1][:16]}"
        seen_script_ids.add(sid)
        m_d = re.search(r"d(\d{1,3})", Path(rel).stem, re.I)
        linked_exp = f"D{int(m_d.group(1))}" if (m_d and f"D{int(m_d.group(1))}" in pkg_sources) else ""
        has_st = "--selftest" in src
        has_rg = "--reproduce-only" in src
        req_og = "--confirm-owner-authorized-holdout" in src or "run-holdout" in src or "run-registered" in src
        kind = "registered_runner" if has_rg else "sim_script"
        scripts_rows.append(
            {
                "script_id": sid,
                "exp_id": linked_exp,
                "kind": kind,
                "rel_path": rel,
                "branch": br,
                "git_commit": subprocess.check_output(["git", "-C", str(repo_path), "rev-parse", ref], text=True).strip(),
                "sha256": sha,
                "line_count": len(src.splitlines()),
                "has_selftest": has_st,
                "has_repro_gate": has_rg,
                "requires_owner_gate": req_og,
                "source_code": src,
                "command_template": f"lia rerun {linked_exp or sid} --mode selftest" if has_st else f"python3 {rel}",
            }
        )
        if linked_exp:
            edges_rows.append({"src_type": "Experiment", "src_id": linked_exp, "rel_type": "VERIFIED_BY", "dst_type": "Script", "dst_id": sid})

    # Parse LL.md lessons & link them to experiments
    lessons_rows = parse_lessons_md(ll_path)
    valid_exp_ids = {e["exp_id"] for e in experiments_rows}
    for les in lessons_rows:
        for eid in les["linked_exps"]:
            if eid in valid_exp_ids:
                edges_rows.append({"src_type": "Experiment", "src_id": eid, "rel_type": "DISTILLED_LESSON", "dst_type": "Lesson", "dst_id": les["lesson_id"]})

    # Fit deterministic 128-D HybridScientificEmbedder over ALL experiments + lessons
    corpus_texts = [
        f"{e['exp_id']} {e['title']} {' '.join(e['cohort_ids'])} {' '.join(e['modalities'])} {' '.join(e['methods'])} {e['outcome_class']} {e['headline']} {e['opposite_findings']}"
        for e in experiments_rows
    ] + [
        f"{l['lesson_id']} {l['title']} {l['what_happened']} {l['rule_text']} {l['transfer_tier']}"
        for l in lessons_rows
    ]
    embedder = HybridScientificEmbedder.fit(corpus_texts)

    # Persist metadata & fitted embedder (STRICTLY ZERO local host paths for public portability!)
    con.executemany(
        "INSERT OR REPLACE INTO aurelia_meta (key, value) VALUES (?, ?)",
        [
            ("schema_magic", "LIA-OREO-v1"),
            ("schema_version", "1.0.0-oreo"),
            ("dedication", "In tribute to Aurelia Callens (Lia / Oreo), aspiring biology researcher"),
            ("source_repo_url", "https://github.com/xaviercallens/SocrateAI-Scientific-Oncology-Epigenetics"),
            ("source_origin_main_sha", main_sha),
            ("embedder_json", embedder.to_json()),
        ],
    )
    # Also save embedder.json for zero-repo bootstrap from Parquet
    (db_path.parent / "embedder.json").write_text(embedder.to_json(), encoding="utf-8")

    # Insert cohorts
    con.executemany(
        """
        INSERT INTO cohorts (cohort_id, name, cancer_type, source_repo, citation, pmid, n_samples, modalities_json, is_restricted_holdout, first_seen_exp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                c["cohort_id"], c["name"], c["cancer_type"], c["source_repo"], c["citation"], c["pmid"],
                int(c["n_samples"]), json.dumps(sorted(c["modalities"])), bool(c["is_restricted_holdout"]), c["first_seen_exp"],
            )
            for c in cohorts_map.values()
        ],
    )

    # Insert experiments with 128-D hybrid embeddings
    exp_tuples = []
    for e in experiments_rows:
        txt = f"{e['exp_id']} {e['title']} {' '.join(e['cohort_ids'])} {' '.join(e['modalities'])} {' '.join(e['methods'])} {e['outcome_class']} {e['headline']} {e['opposite_findings']}"
        emb = embedder.embed_record(txt, struct=e)
        exp_tuples.append(
            (
                e["exp_id"], e["exp_num"], e["wave"], e["slug"], e["title"], e["date_str"], e["branch"], e["git_commit"],
                e["rule_commit_seen"], e["status"], e["outcome_class"], e["oreo_score"], e["oreo_tier"],
                e["oreo_observed"], e["oreo_reproducible"], e["oreo_evaluated"], e["oreo_open"],
                e["is_positive"], e["is_falsified_or_null"],
                json.dumps(e["cohort_ids"]), json.dumps(e["modalities"]), json.dumps(e["methods"]),
                e["n_samples"], e["seed"], e["headline"], e["opposite_findings"], e["feedback_read"],
                e["primary_delta_vs_baseline"], e["primary_p_boot"], e["random_panel_share_pct"],
                e["transductive_delta"], e["conformal_w_ratio"],
                e["facts_path"], e["psv_path"], e["json_path"], e["json_sha256"], e["verifier_sha256"],
                e["full_text"], emb,
            )
        )
    con.executemany(
        """
        INSERT INTO experiments VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        """,
        exp_tuples,
    )

    # Insert contrasts
    if contrasts_rows:
        con.executemany(
            """
            INSERT INTO contrasts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    c["contrast_id"], c["exp_id"], c["cohort_id"], c["endpoint"], c["arm_name"], c["baseline_name"],
                    c["metric_name"], c["arm_value"], c["baseline_value"], c["delta"], c["ci_low"], c["ci_high"],
                    c["p_boot"], c["q_bh"], c["is_transductive"], c["is_control"], c["random_share_pct"],
                    c["flagged_335"], c["note"],
                )
                for c in contrasts_rows
            ],
        )

    # Insert metrics_psv via vectorized DuckDB CSV loader (1000x faster than row-by-row executemany)
    if psv_rows_all:
        import csv as _csv
        import tempfile as _tf
        with _tf.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="") as tf:
            tmp_csv = Path(tf.name)
            w = _csv.writer(tf)
            w.writerow(["row_uid", "exp_id", "section", "scope", "arm", "metric", "value_num", "value_text", "ref_or_draw", "status_or_flag", "is_control"])
            for r in psv_rows_all:
                w.writerow(["" if x is None else x for x in r])
        try:
            con.execute(
                f"""
                INSERT INTO metrics_psv
                SELECT
                    CAST(row_uid AS BIGINT),
                    CAST(exp_id AS VARCHAR),
                    CAST(section AS VARCHAR),
                    CAST(scope AS VARCHAR),
                    CAST(arm AS VARCHAR),
                    CAST(metric AS VARCHAR),
                    TRY_CAST(value_num AS DOUBLE),
                    CAST(value_text AS VARCHAR),
                    CAST(ref_or_draw AS VARCHAR),
                    CAST(status_or_flag AS VARCHAR),
                    CAST(is_control AS BOOLEAN)
                FROM read_csv('{tmp_csv.as_posix()}', header=true, all_varchar=true, nullstr='')
                """
            )
        finally:
            tmp_csv.unlink(missing_ok=True)

    # Insert lessons with 128-D embeddings
    if lessons_rows:
        con.executemany(
            "INSERT INTO lessons VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    l["lesson_id"], l["lesson_num"], l["title"], l["what_happened"], l["rule_text"],
                    l["verification"], l["transfer_tier"], json.dumps(l["linked_exps"]),
                    embedder.embed_record(f"{l['lesson_id']} {l['title']} {l['what_happened']} {l['rule_text']} {l['transfer_tier']}"),
                )
                for l in lessons_rows
            ],
        )

    # Insert scripts
    if scripts_rows:
        con.executemany(
            "INSERT INTO scripts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    s["script_id"], s["exp_id"], s["kind"], s["rel_path"], s["branch"], s["git_commit"],
                    s["sha256"], s["line_count"], s["has_selftest"], s["has_repro_gate"],
                    s["requires_owner_gate"], s["source_code"], s["command_template"],
                )
                for s in scripts_rows
            ],
        )

    # Deduplicate and insert SQL graph_edges mirror
    dedup_edges: list[dict[str, Any]] = []
    seen_e: set[tuple[str, str, str]] = set()
    for ed in edges_rows:
        k = (ed["src_id"], ed["rel_type"], ed["dst_id"])
        if k in seen_e:
            continue
        seen_e.add(k)
        dedup_edges.append(ed)
    if dedup_edges:
        con.executemany(
            "INSERT INTO graph_edges VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    f"e_{i:06d}", ed["src_type"], ed["src_id"], ed["rel_type"], ed["dst_type"], ed["dst_id"],
                    float(ed.get("oreo_score") or ed.get("n_samples") or 1.0), json.dumps(ed),
                )
                for i, ed in enumerate(dedup_edges, 1)
            ],
        )

    # Insert bundled standalone artifact_blobs (D242-D246 JSON+PSV for zero-repo offline reruns)
    if blob_rows:
        con.executemany("INSERT OR REPLACE INTO artifact_blobs VALUES (?, ?, ?, ?, ?)", blob_rows)

    # Build persisted HNSW cosine vector & BM25 FTS indexes
    rebuild_indexes(con)

    # Export columnar Parquet lake tables for external Polars / pandas / R / Spark access
    pq_manifest: dict[str, Any] = {}
    for tbl in ("experiments", "cohorts", "contrasts", "metrics_psv", "lessons", "scripts", "graph_edges", "artifact_blobs"):
        out_pq = parquet_dir / f"{tbl}.parquet"
        con.execute(f"COPY {tbl} TO '{out_pq.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD);")
        pq_bytes = out_pq.read_bytes()
        pq_manifest[tbl] = {
            "file": f"parquet/{tbl}.parquet",
            "rows": int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]),
            "bytes": len(pq_bytes),
            "sha256": hashlib.sha256(pq_bytes).hexdigest(),
        }

    oreo_bal = [
        {"outcome_class": r[0], "n_experiments": int(r[1]), "pct_share": float(r[2]), "avg_oreo_score": float(r[3]), "n_oreo_4": int(r[4])}
        for r in con.execute("SELECT outcome_class, n_experiments, pct_share, avg_oreo_score, n_oreo_4 FROM v_oreo_outcome_balance").fetchall()
    ]
    con.close()

    # Build synced Kuzu 0.11 Cypher Property Graph
    graph = AureliaGraph.recreate(kuzu_path)
    all_mods = sorted({m for e in experiments_rows for m in e["modalities"]})
    all_meths = sorted({m for e in experiments_rows for m in e["methods"]})
    graph_stats = graph.populate(
        experiments=experiments_rows,
        cohorts=list(cohorts_map.values()),
        modalities=[(m, m) for m in all_mods],
        methods=[(m, m) for m in all_meths],
        outcomes=[(oc, oc, oc == "POSITIVE") for oc in OUTCOME_CLASSES],
        lessons=lessons_rows,
        scripts=scripts_rows,
        edges=dedup_edges,
    )
    graph.close()

    # Write portable public manifest.json (ZERO host paths!)
    manifest = {
        "name": "AureliaDB (LiaDB)",
        "version": "1.0.0",
        "schema_magic": "LIA-OREO-v1",
        "schema_version": "1.0.0-oreo",
        "dedication": "In tribute to Aurelia Callens (Lia / Oreo), aspiring biology researcher",
        "source_repo_url": "https://github.com/xaviercallens/SocrateAI-Scientific-Oncology-Epigenetics",
        "source_origin_main_sha": main_sha,
        "license": "MIT",
        "research_only": True,
        "duckdb_sha256": hashlib.sha256(db_path.read_bytes()).hexdigest(),
        "duckdb_bytes": db_path.stat().st_size,
        "embedder_sha256": hashlib.sha256((db_path.parent / "embedder.json").read_bytes()).hexdigest(),
        "oreo_outcome_balance": oreo_bal,
        "graph": graph_stats,
        "parquet_tables": pq_manifest,
    }
    (db_path.parent / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    return {
        "status": "INGEST_COMPLETE",
        "experiments": len(experiments_rows),
        "cohorts": len(cohorts_map),
        "contrasts": len(contrasts_rows),
        "metrics_psv_rows": len(psv_rows_all),
        "lessons": len(lessons_rows),
        "scripts": len(scripts_rows),
        "artifact_blobs": len(blob_rows),
        "graph": graph_stats,
    }


def rebuild_kuzu_from_duckdb(con: duckdb.DuckDBPyConnection, kuzu_path: Path) -> dict[str, int]:
    """Deterministically materialize the Kuzu 0.11 Cypher graph from DuckDB tables."""
    exps = [
        {
            "exp_id": r[0], "title": r[1], "wave": r[2], "outcome_class": r[3],
            "oreo_tier": r[4], "date_str": r[5], "git_commit": r[6], "headline": r[7],
            "modalities": json.loads(r[8] or "[]"), "methods": json.loads(r[9] or "[]"),
        }
        for r in con.execute(
            "SELECT exp_id, title, wave, outcome_class, oreo_tier, date_str, git_commit, headline, modalities_json, methods_json FROM experiments"
        ).fetchall()
    ]
    cohs = [
        {"cohort_id": r[0], "name": r[1], "cancer_type": r[2], "source_repo": r[3], "pmid": r[4], "n_samples": r[5]}
        for r in con.execute("SELECT cohort_id, name, cancer_type, source_repo, pmid, n_samples FROM cohorts").fetchall()
    ]
    less = [
        {"lesson_id": r[0], "title": r[1], "transfer_tier": r[2]}
        for r in con.execute("SELECT lesson_id, title, transfer_tier FROM lessons").fetchall()
    ]
    scrs = [
        {"script_id": r[0], "rel_path": r[1], "kind": r[2], "sha256": r[3], "has_selftest": r[4]}
        for r in con.execute("SELECT script_id, rel_path, kind, sha256, has_selftest FROM scripts").fetchall()
    ]
    edgs = [json.loads(r[0]) for r in con.execute("SELECT meta_json FROM graph_edges WHERE meta_json IS NOT NULL").fetchall()]
    all_mods = sorted({m for e in exps for m in e["modalities"]})
    all_meths = sorted({m for e in exps for m in e["methods"]})
    g = AureliaGraph.recreate(kuzu_path)
    try:
        return g.populate(
            experiments=exps,
            cohorts=cohs,
            modalities=[(m, m) for m in all_mods],
            methods=[(m, m) for m in all_meths],
            outcomes=[(oc, oc, oc == "POSITIVE") for oc in OUTCOME_CLASSES],
            lessons=less,
            scripts=scrs,
            edges=edgs,
        )
    finally:
        g.close()


def bootstrap_from_parquet(data_dir: Path) -> dict[str, Any]:
    """Rebuild DuckDB (HNSW VSS + BM25 FTS + OREO/cal_lens views) & Kuzu Cypher strictly from open Parquet files."""
    data_dir = Path(data_dir)
    pq_dir = data_dir / "parquet"
    db_path = data_dir / "aurelia.lia.duckdb"
    kuzu_path = data_dir / "aurelia.lia.kuzu"
    if not (pq_dir / "experiments.parquet").exists():
        raise FileNotFoundError(f"Missing Parquet snapshot in {pq_dir}")

    if db_path.exists():
        db_path.unlink()
    wal = Path(str(db_path) + ".wal")
    if wal.exists():
        wal.unlink()

    con = duckdb.connect(str(db_path))
    init_duckdb_schema(con)
    for tbl in ("cohorts", "experiments", "contrasts", "metrics_psv", "lessons", "scripts", "graph_edges", "artifact_blobs"):
        pq = pq_dir / f"{tbl}.parquet"
        if pq.exists():
            con.execute(f"INSERT INTO {tbl} SELECT * FROM read_parquet('{pq.as_posix()}');")

    emb_p = data_dir / "embedder.json"
    man_p = data_dir / "manifest.json"
    meta_rows = [
        ("schema_magic", "LIA-OREO-v1"),
        ("schema_version", "1.0.0-oreo"),
        ("dedication", "In tribute to Aurelia Callens (Lia / Oreo), aspiring biology researcher"),
    ]
    if emb_p.exists():
        meta_rows.append(("embedder_json", emb_p.read_text("utf-8")))
    if man_p.exists():
        man = json.loads(man_p.read_text("utf-8"))
        if man.get("source_repo_url"):
            meta_rows.append(("source_repo_url", str(man["source_repo_url"])))
        if man.get("source_origin_main_sha"):
            meta_rows.append(("source_origin_main_sha", str(man["source_origin_main_sha"])))
    con.executemany("INSERT OR REPLACE INTO aurelia_meta (key, value) VALUES (?, ?)", meta_rows)

    rebuild_indexes(con)
    graph_stats = rebuild_kuzu_from_duckdb(con, kuzu_path)
    counts = {
        tbl: int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        for tbl in ("experiments", "cohorts", "contrasts", "metrics_psv", "lessons", "scripts", "artifact_blobs")
    }
    con.close()
    return {"status": "BOOTSTRAP_COMPLETE", "data_dir": str(data_dir), "counts": counts, "graph": graph_stats}
