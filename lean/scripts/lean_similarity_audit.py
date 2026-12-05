#!/usr/bin/env python3
"""OrganonBio — Executable Lean 4 D101 Definitions Diff & 13-13 / 19-1 Similarity Audit.

Implements the mandatory originality gates specified in `lean/MATHLIB_CONTRIBUTION_GUIDE.md`:
  1. D101 Definitions Diff: compares every public `def` / `noncomputable def` in a candidate
     module against all prior modules in `lean/OrganonBio/` (and optional `--upstream-dir`
     containing the 44 historical `SocrateAI/*.lean` modules).
  2. Rule 13-13 Uniform 0.40 Top-3 Dual-Column Similarity Audit:
     - Top-3 Statement Jaccard similarity (uniform floor 0.40)
     - Top-3 Proof-Skeleton Jaccard similarity (uniform floor 0.40)
  3. Rule 19-1 Mandatory `shared proof pattern` column + strict 3-way review scaffold
     (`same statement restated` | `corollary` | `genuinely different`).

Usage:
  python3 -B -P lean/scripts/lean_similarity_audit.py --selftest
  python3 -B -P lean/scripts/lean_similarity_audit.py --candidate lean/OrganonBio/FiniteEdgeRestrictionEnergy.lean --corpus-dir lean/OrganonBio [--upstream-dir /path/to/SocrateAI]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

DECL_RE = re.compile(
    r"^(?:@\[[^\]]+\]\s*)?(?:noncomputable\s+)?(theorem|lemma|def|abbrev|structure)\s+([A-Za-z0-9_']+)",
    re.MULTILINE,
)
TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_']*")
STOP_TOKENS = {
    "theorem",
    "lemma",
    "def",
    "noncomputable",
    "by",
    "have",
    "intro",
    "intros",
    "fun",
    "let",
    "in",
    "where",
    "Type",
    "Prop",
    "ℝ",
}

PROOF_PATTERN_RULES: List[Tuple[str, List[str]]] = [
    ("non-negative weighted Finset sum", ["sum_nonneg", "sq_nonneg", "mul_nonneg"]),
    ("Cauchy-Schwarz on Finset", ["sum_mul_sq_le_sq_mul_sq", "sq_sum_le_card_mul_sum_sq"]),
    ("Finset triangle inequality", ["abs_sum_le_sum_abs", "abs_sub"]),
    ("Finset monotonicity via sum_le_sum", ["sum_le_sum"]),
    ("Finset partition / union additivity", ["sum_union", "sum_sdiff", "Disjoint"]),
    ("algebraic ring / field_simp / linarith", ["field_simp", "linarith", "nlinarith", "ring"]),
]


def _strip_comments(text: str) -> str:
    text = re.sub(r"/-.*?-/", " ", text, flags=re.DOTALL)
    text = re.sub(r"--[^\n]*", " ", text)
    return text


def extract_declarations(path_label: str, text: str) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    """Extract public theorems/lemmas and public defs with statement and proof-skeleton token sets."""
    clean = _strip_comments(text)
    matches = list(DECL_RE.finditer(clean))
    theorems: List[Dict[str, object]] = []
    defs: List[Dict[str, object]] = []

    for idx, m in enumerate(matches):
        kind = m.group(1)
        name = m.group(2)
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(clean)
        block = clean[start:end].strip()

        if ":=" in block:
            stmt_part, body_part = block.split(":=", 1)
        else:
            stmt_part, body_part = block, ""

        stmt_tokens = {t for t in TOKEN_RE.findall(stmt_part) if t not in STOP_TOKENS and t != name}
        body_tokens = {t for t in TOKEN_RE.findall(body_part) if t not in STOP_TOKENS and t != name}
        entry = {
            "file": path_label,
            "kind": kind,
            "name": name,
            "stmt_tokens": stmt_tokens,
            "body_tokens": body_tokens,
        }
        if kind in ("theorem", "lemma"):
            theorems.append(entry)
        else:
            defs.append(entry)
    return theorems, defs


def jaccard(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 0.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def infer_shared_proof_pattern(a_tokens: Set[str], b_tokens: Set[str]) -> str:
    shared = a_tokens & b_tokens
    hits: List[str] = []
    for label, markers in PROOF_PATTERN_RULES:
        if any(m in shared for m in markers):
            hits.append(label)
    if hits:
        return "; ".join(hits[:2])
    return "shared algebraic helper tokens" if shared else "none"


def audit_candidate(
    candidate_path: Path,
    corpus_dirs: List[Path],
    floor: float = 0.40,
) -> Dict[str, object]:
    """Run D101 definitions diff and 13-13/19-1 top-3 dual-column similarity audit."""
    cand_resolved = candidate_path.resolve()
    cand_thms, cand_defs = extract_declarations(candidate_path.name, candidate_path.read_text(encoding="utf-8"))

    prior_thms: List[Dict[str, object]] = []
    prior_defs: List[Dict[str, object]] = []
    prior_files: List[str] = []

    seen_paths: Set[Path] = set()
    for cdir in corpus_dirs:
        if not cdir.is_dir():
            continue
        for lf in sorted(cdir.glob("*.lean")):
            res = lf.resolve()
            if res == cand_resolved or res in seen_paths:
                continue
            seen_paths.add(res)
            prior_files.append(str(lf))
            t, d = extract_declarations(lf.name, lf.read_text(encoding="utf-8"))
            prior_thms.extend(t)
            prior_defs.extend(d)

    def_leads: List[Dict[str, object]] = []
    for cd in cand_defs:
        scored = []
        for pd in prior_defs:
            s_sim = jaccard(cd["stmt_tokens"], pd["stmt_tokens"])  # type: ignore[arg-type]
            b_sim = jaccard(cd["body_tokens"], pd["body_tokens"])  # type: ignore[arg-type]
            sim = max(s_sim, b_sim)
            if sim >= floor:
                scored.append((sim, pd["file"], pd["name"]))
        scored.sort(key=lambda x: (-x[0], str(x[1]), str(x[2])))
        if scored:
            def_leads.append(
                {
                    "candidate_def": cd["name"],
                    "top3": [{"score": round(s, 4), "file": f, "prior_def": n} for s, f, n in scored[:3]],
                }
            )

    thm_leads: List[Dict[str, object]] = []
    for ct in cand_thms:
        stmt_hits = []
        proof_hits = []
        for pt in prior_thms:
            s_sim = jaccard(ct["stmt_tokens"], pt["stmt_tokens"])  # type: ignore[arg-type]
            p_sim = jaccard(ct["body_tokens"], pt["body_tokens"])  # type: ignore[arg-type]
            pattern = infer_shared_proof_pattern(ct["body_tokens"], pt["body_tokens"])  # type: ignore[arg-type]
            if s_sim >= floor:
                stmt_hits.append((s_sim, pt["file"], pt["name"], pattern))
            if p_sim >= floor:
                proof_hits.append((p_sim, pt["file"], pt["name"], pattern))
        stmt_hits.sort(key=lambda x: (-x[0], str(x[1]), str(x[2])))
        proof_hits.sort(key=lambda x: (-x[0], str(x[1]), str(x[2])))
        if stmt_hits or proof_hits:
            thm_leads.append(
                {
                    "candidate_theorem": ct["name"],
                    "top3_statement": [
                        {
                            "score": round(s, 4),
                            "file": f,
                            "prior_theorem": n,
                            "shared_proof_pattern": pat,
                            "manual_classification_required": "same statement restated | corollary | genuinely different",
                        }
                        for s, f, n, pat in stmt_hits[:3]
                    ],
                    "top3_proof_skeleton": [
                        {
                            "score": round(s, 4),
                            "file": f,
                            "prior_theorem": n,
                            "shared_proof_pattern": pat,
                            "manual_classification_required": "same statement restated | corollary | genuinely different",
                        }
                        for s, f, n, pat in proof_hits[:3]
                    ],
                }
            )

    return {
        "candidate": candidate_path.name,
        "candidate_public_theorems_and_lemmas": len(cand_thms),
        "candidate_public_definitions": len(cand_defs),
        "prior_files_scanned": len(prior_files),
        "prior_theorems_scanned": len(prior_thms),
        "prior_definitions_scanned": len(prior_defs),
        "uniform_floor": floor,
        "definition_leads_ge_floor": def_leads,
        "theorem_leads_ge_floor": thm_leads,
    }


def run_selftest() -> int:
    sample_a = """
def myEnergy (E : Finset Nat) (w x : Nat -> Real) : Real :=
  Finset.sum E (fun e => w e * (x e)^2)

theorem finset_energy_nonneg (E : Finset Nat) (w x : Nat -> Real) (hw : True) :
    0 <= myEnergy E w x := by
  exact Finset.sum_nonneg (fun e _ => mul_nonneg hw (sq_nonneg _))
"""
    sample_b = """
def edgeEnergy (E : Finset Nat) (w x : Nat -> Real) : Real :=
  Finset.sum E (fun e => w e * (x e)^2)

theorem finset_edge_nonneg (E : Finset Nat) (w x : Nat -> Real) (hw : True) :
    0 <= edgeEnergy E w x := by
  exact Finset.sum_nonneg (fun e _ => mul_nonneg hw (sq_nonneg _))
"""
    ta, da = extract_declarations("A.lean", sample_a)
    tb, db = extract_declarations("B.lean", sample_b)
    assert len(ta) == 1 and len(da) == 1
    assert len(tb) == 1 and len(db) == 1
    s_sim = jaccard(ta[0]["stmt_tokens"], tb[0]["stmt_tokens"])  # type: ignore[arg-type]
    p_sim = jaccard(ta[0]["body_tokens"], tb[0]["body_tokens"])  # type: ignore[arg-type]
    assert s_sim >= 0.40 and p_sim >= 0.40
    pat = infer_shared_proof_pattern(ta[0]["body_tokens"], tb[0]["body_tokens"])  # type: ignore[arg-type]
    assert "non-negative weighted Finset sum" in pat
    print("LEAN_SIMILARITY_AUDIT_SELFTEST: PASS (3/3 checks verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="OrganonBio D101/13-13/19-1 Lean 4 similarity audit tool.")
    ap.add_argument("--selftest", action="store_true", help="Run zero-network unit tests.")
    ap.add_argument("--candidate", type=Path, help="Candidate .lean file to audit.")
    ap.add_argument("--corpus-dir", type=Path, default=Path("lean/OrganonBio"), help="Local OrganonBio corpus directory.")
    ap.add_argument("--upstream-dir", type=Path, help="Optional upstream SocrateAI/*.lean directory (44 historical modules).")
    ap.add_argument("--floor", type=float, default=0.40, help="Uniform Jaccard similarity floor (default: 0.40).")
    ap.add_argument("--json-out", type=Path, help="Optional JSON report output file.")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()
    if not args.candidate:
        ap.print_help()
        return 0

    dirs = [args.corpus_dir]
    if args.upstream_dir:
        dirs.append(args.upstream_dir)
    report = audit_candidate(args.candidate, dirs, floor=args.floor)
    if args.json_out:
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
