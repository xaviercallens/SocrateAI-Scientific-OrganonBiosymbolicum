#!/usr/bin/env python3
"""Read-only, zero-network pre-flight auditor for the closed-loop Writer-Reviewer protocol.

Complements `sim/writer_selfcheck.py` by checking the high-leverage methodological and
loop-closure invariants distilled from review rounds REV-2026-12-04-01 through
REV-2026-12-05-04 (D36-D121 + PR #142):
  - Feedback inventory across BOTH `origin/main` AND unmerged `origin/feedback/REV-*` branches
  - Numbered instruction extraction (`> **15-2.**`, etc.) and `Feedback read:` coverage
  - Binary payload detection (prevents UTF-8 crash, instruction 16-5)
  - Token-anchored PSV check for Python nulls (avoids `F0_label_shuffled_null` false positive)
  - Forbidden-word & host-path / identity leak scan
  - Comment-stripped Lean 4 tactic & declaration-accounting checks (15-4, 15-5, 13-13)
  - Embedded Python checks for API scope/pagination (15-3, 13-24) & conformal/baseline signals

Usage:
  python3 -P loop_preflight.py --selftest
  python3 -P loop_preflight.py --repo /path/to/repo --inventory
  python3 -P loop_preflight.py --repo /path/to/repo --branch ext/D122-slug
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

FORBIDDEN_WORDS = [
    r"\bvalidated\b",
    r"\bvalidation\b",
    r"\bfrozen\b",
    r"\bpre-registered\b",
    r"\bpre-registration\b",
    r"\bproves\b",
    r"\bPROVED\b",
    r"\bkernel-verified\b",
    r"\bbreakthrough\b",
    r"\blocked holdout\b",
    r"\bdiscovery\b",
    r"\bverdict\b",
    r"\bguaranteed\b",
    r"\bcompletely original\b",
    r"\b100% original\b",
    r"\breplication\b",
    r"\bdose-response\b",
]

IDENTITY_PATTERNS = [
    "/" + "ho" + "me/" + r"[a-zA-Z0-9._-]+",
    "/" + "mn" + "t/" + r"[a-zA-Z0-9._-]+",
    "/" + "Us" + "ers/" + r"[a-zA-Z0-9._-]+",
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
]

PSV_BAD_CELL_TOKENS = {"None", "nan", "NaN", "null", "NULL", "<NA>", "inf", "-inf"}

INSTR_RE = re.compile(r"(?m)^(?:>\s*)?\*\*(\d{2}-\d+)\.(?:\*\*|\s)([^\n]+)")
REV_FILE_RE = re.compile(r"FEEDBACK-(REV-\d{4}-\d{2}-\d{2}-\d{2})\.md$")


def run_git(repo: Path, args: List[str]) -> Tuple[int, bytes, bytes]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def is_binary_bytes(data: bytes) -> bool:
    if b"\x00" in data[:8192]:
        return True
    try:
        data.decode("utf-8")
        return False
    except UnicodeDecodeError:
        return True


def strip_lean_comments(src: str) -> str:
    """Remove Lean 4 block comments `/- ... -/` (including nested) and line comments `-- ...`."""
    out: List[str] = []
    i = 0
    n = len(src)
    depth = 0
    in_str = False
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if depth == 0 and not in_str and ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == "/" and nxt == "-":
            depth += 1
            i += 2
            continue
        if depth > 0 and ch == "-" and nxt == "/":
            depth -= 1
            i += 2
            continue
        if depth == 0 and ch == "-" and nxt == "-":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if depth == 0:
            out.append(ch)
        i += 1
    return "".join(out)


def check_psv_cells(text: str) -> List[str]:
    """Check pipe-delimited cells strictly by token equality (never substring match)."""
    issues: List[str] = []
    header_cols = None
    for idx, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cells = [c.strip() for c in raw.split("|")]
        if header_cols is None:
            header_cols = len(cells)
        elif len(cells) != header_cols:
            issues.append(f"PSV line {idx}: field count {len(cells)} != header {header_cols}")
        for col_i, cell in enumerate(cells):
            if cell in PSV_BAD_CELL_TOKENS:
                issues.append(f"PSV line {idx} col {col_i + 1}: forbidden Python/null token {cell!r}")
    return issues


def extract_instructions(md_text: str) -> List[Tuple[str, str]]:
    return [(m.group(1), m.group(2).strip()) for m in INSTR_RE.finditer(md_text)]


def collect_feedback_inventory(repo: Path) -> Dict[str, dict]:
    """Collect latest FEEDBACK-REV-* files from origin/main AND unmerged origin/feedback/REV-* branches."""
    found: Dict[str, dict] = {}
    rc, out, _ = run_git(repo, ["ls-tree", "-r", "--name-only", "origin/main", "results/review-feedback"])
    if rc == 0:
        for rel in out.decode("utf-8", errors="replace").splitlines():
            m = REV_FILE_RE.search(rel)
            if not m:
                continue
            rev_id = m.group(1)
            rc2, raw, _ = run_git(repo, ["show", f"origin/main:{rel}"])
            if rc2 == 0 and not is_binary_bytes(raw):
                instrs = extract_instructions(raw.decode("utf-8"))
                found[rev_id] = {
                    "rev_id": rev_id,
                    "ref": "origin/main",
                    "path": rel,
                    "on_main": True,
                    "instruction_ids": [i[0] for i in instrs],
                }

    rc_b, out_b, _ = run_git(repo, ["branch", "-r", "--no-merged", "origin/main"])
    if rc_b == 0:
        for b in [ln.strip() for ln in out_b.decode("utf-8", errors="replace").splitlines()]:
            if not b.startswith("origin/feedback/REV-"):
                continue
            rc_ls, out_ls, _ = run_git(repo, ["ls-tree", "-r", "--name-only", b, "results/review-feedback"])
            if rc_ls != 0:
                continue
            for rel in out_ls.decode("utf-8", errors="replace").splitlines():
                m = REV_FILE_RE.search(rel)
                if not m:
                    continue
                rev_id = m.group(1)
                if rev_id in found:
                    continue
                rc2, raw, _ = run_git(repo, ["show", f"{b}:{rel}"])
                if rc2 == 0 and not is_binary_bytes(raw):
                    instrs = extract_instructions(raw.decode("utf-8"))
                    found[rev_id] = {
                        "rev_id": rev_id,
                        "ref": b,
                        "path": rel,
                        "on_main": False,
                        "instruction_ids": [i[0] for i in instrs],
                    }
    return dict(sorted(found.items()))


def check_forbidden_and_identity(text: str, label: str) -> Tuple[List[str], List[str]]:
    blocks: List[str] = []
    warns: List[str] = []
    # Exclude reviewer-appended section when back-testing merged packages
    writer_text = re.split(r"(?m)^## Corrections after review\b", text, maxsplit=1)[0]
    for pat in IDENTITY_PATTERNS:
        for m in re.finditer(pat, writer_text):
            val = m.group(0)
            if "noreply@" in val or "example.com" in val:
                continue
            blocks.append(f"{label}: identity/path leak matched {val!r}")
    for pat in FORBIDDEN_WORDS:
        for m in re.finditer(pat, writer_text, flags=re.IGNORECASE):
            # Allow explicit negation inside policy quotes like "no verdict" / "not a verdict"
            ctx = writer_text[max(0, m.start() - 25): min(len(writer_text), m.end() + 25)]
            if re.search(r"\b(no|not a|non-|never|zero|without|none of this is a)\s+" + re.escape(m.group(0)), ctx, flags=re.IGNORECASE):
                continue
            warns.append(f"{label}: forbidden word {m.group(0)!r} in context {ctx.strip()!r}")
    return blocks, warns


LEAN_OVERCLAIM_RULES = [
    # (pattern in theorem name or H1 title, required object tokens in Lean code, rule explanation)
    (r"\b(weyl|eigenvalue|spectral_gap)\b", r"\b(Matrix|IsHermitian|eigenvalues|Module\.End)\b", "Weyl/eigenvalue"),
    (r"\b(davis_kahan)\b", r"\b(InnerProductSpace|Submodule|orthogonalProjection|Matrix)\b", "Davis-Kahan/subspace"),
    (r"\b(cohomology)\b", r"\b(HomologicalComplex|CochainComplex|cohomology)\b", "cohomology complex"),
    (r"\b(bottleneck)\b", r"\b(iInf|sInf|Equiv\.Perm)\b", "bottleneck infimum over matchings"),
]


def audit_lean_source(lean_src: str, facts_text: str, label: str) -> Tuple[List[str], List[str]]:
    blocks: List[str] = []
    warns: List[str] = []
    writer_facts = re.split(r"(?m)^## Corrections after review\b", facts_text, maxsplit=1)[0]
    code_only = strip_lean_comments(lean_src)
    for bad_tactic in ("sorry", "sorryAx", "admit", "axiom", "norm_num", "single_le_sum"):
        if re.search(rf"\b{bad_tactic}\b", code_only):
            blocks.append(f"{label}: Lean code contains forbidden tactic/keyword `{bad_tactic}`")
        elif re.search(rf"\b{bad_tactic}\b", lean_src):
            warns.append(
                f"{label}: `{bad_tactic}` appears inside a Lean comment/docstring "
                "(remove from docstring to prevent naive reviewer regex near-miss, REV-15)"
            )
    if re.search(r"(?m)^\s*private\s+(?:noncomputable\s+)?(theorem|lemma|def|abbrev|structure)\b", code_only):
        warns.append(f"{label}: contains `private` declaration")

    n_thms = len(re.findall(r"(?m)^\s*(theorem|lemma)\s+", code_only))
    n_defs = len(re.findall(r"(?m)^\s*(noncomputable\s+)?def\s+", code_only))
    if n_defs > 0 and re.search(r"\bpublic declarations\b", writer_facts, flags=re.IGNORECASE):
        if not re.search(r"\bpublic theorems and lemmas\b", writer_facts, flags=re.IGNORECASE):
            warns.append(
                f"{label}: Lean module has {n_thms} theorems/lemmas and {n_defs} definitions — "
                "say `public theorems and lemmas` separately from `public definitions` (instruction 15-4)"
            )
    if "reconstruct" not in writer_facts.lower():
        warns.append(f"{label}: missing explicit `origin/main` reconstruction sentence for root build (15-5)")

    # 17-1: Check theorem names and facts H1 title against actual Lean objects defined/imported
    thm_names = " ".join(re.findall(r"(?m)^\s*(?:theorem|lemma)\s+([A-Za-z0-9_']+)", code_only))
    h1_line = next((ln for ln in writer_facts.splitlines() if ln.startswith("# ")), "")
    for name_pat, req_pat, desc in LEAN_OVERCLAIM_RULES:
        hit_thm = re.search(name_pat, thm_names, flags=re.IGNORECASE)
        hit_h1 = re.search(name_pat, h1_line, flags=re.IGNORECASE)
        if (hit_thm or hit_h1) and not re.search(req_pat, code_only):
            where = f"theorem `{hit_thm.group(0)}`" if hit_thm else f"H1 title `{hit_h1.group(0)}`"
            warns.append(
                f"{label}: 17-1 naming overclaim — {where} invokes {desc} without matching object in Lean code; "
                "use honest finite-sum/Finset naming in both theorem names and title"
            )
    return blocks, warns


def audit_python_source(py_src: str, facts_text: str, label: str) -> Tuple[List[str], List[str]]:
    blocks: List[str] = []
    warns: List[str] = []
    if "clinical-data" in py_src:
        if "clinicalDataType" not in py_src:
            warns.append(f"{label}: cBioPortal clinical-data fetch missing explicit `clinicalDataType` parameter (15-3)")
        if "pageNumber" not in py_src:
            warns.append(f"{label}: cBioPortal clinical-data fetch missing `pageNumber` pagination loop (13-24)")
        if "clinicalDataType" not in facts_text:
            warns.append(f"{label}: `_facts.md` should state `clinicalDataType` beside clinical row counts (15-3)")
    if "mapie" in py_src.lower() or "conformal" in py_src.lower():
        if "width_to_marginal_ratio" not in py_src and "vacuous" not in py_src.lower():
            warns.append(
                f"{label}: conformal script missing `width_to_marginal_ratio` or `vacuous` audit (13-15/13-24)"
            )
    return blocks, warns


def audit_files(repo: Path, ref: str, files: List[str], label_target: str) -> int:
    inv = collect_feedback_inventory(repo)
    latest_revs = list(inv.keys())[-2:] if inv else []

    blocks: List[str] = []
    warns: List[str] = []

    if len(files) != 3:
        blocks.append(f"Expected exactly 3 files in ext/D package, found {len(files)}: {files}")

    facts_text = ""
    payload = None
    for rel in files:
        if not rel.startswith("results/ext_d"):
            blocks.append(f"Out-of-scope path (owner-gated): {rel}")
        rc_s, raw, _ = run_git(repo, ["show", f"{ref}:{rel}"])
        if rc_s != 0:
            blocks.append(f"Could not read {ref}:{rel}")
            continue
        if is_binary_bytes(raw):
            blocks.append(f"Binary / non-UTF-8 file detected under results/: {rel} (instruction 16-5)")
            continue
        text = raw.decode("utf-8")
        if rel.endswith("_facts.md"):
            facts_text = text
            b, w = check_forbidden_and_identity(text, rel)
            blocks.extend(b)
            warns.extend(w)
            head = "\n".join(text.splitlines()[:25])
            if "not human-checked" not in head.lower():
                blocks.append(f"{rel}: missing `not human-checked` in header")
            if "**Feedback read:**" not in text:
                blocks.append(f"{rel}: missing `> **Feedback read:**` line")
            else:
                fb_line = next((ln for ln in text.splitlines() if "**Feedback read:**" in ln), "")
                if latest_revs and not any(r in fb_line for r in latest_revs):
                    warns.append(f"{rel}: Feedback read line does not mention latest round(s) {latest_revs}")
            # Verify Files opened paths exist on origin/main
            in_fo = False
            for ln in text.splitlines():
                if ln.startswith("## Files opened"):
                    in_fo = True
                    continue
                if in_fo and ln.startswith("## "):
                    in_fo = False
                if in_fo:
                    for m in re.finditer(r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]+)`", ln):
                        cand = m.group(1)
                        if "/" not in cand:
                            continue
                        rc_chk, _, _ = run_git(repo, ["cat-file", "-e", f"origin/main:{cand}"])
                        if rc_chk != 0:
                            blocks.append(f"{rel}: path in `Files opened` does not exist on origin/main: {cand}")
        elif rel.endswith(".psv"):
            blocks.extend(check_psv_cells(text))
            b, _ = check_forbidden_and_identity(text, rel)
            blocks.extend(b)
        elif rel.endswith(".json"):
            try:
                payload = json.loads(text)
            except json.JSONDecodeError as exc:
                blocks.append(f"{rel}: invalid JSON ({exc})")
            b, _ = check_forbidden_and_identity(text, rel)
            blocks.extend(b)

    if isinstance(payload, dict):
        # Inspect embedded sources (Python or Lean)
        def walk_sources(obj, prefix=""):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if isinstance(v, str) and len(v) > 200:
                        kl = k.lower()
                        if "lean" in kl and ("import " in v or "theorem " in v):
                            b, w = audit_lean_source(v, facts_text, f"{prefix}{k}")
                            blocks.extend(b)
                            warns.extend(w)
                        elif ("script" in kl or "source" in kl or "python" in kl) and ("def " in v or "import " in v):
                            b, w = audit_python_source(v, facts_text, f"{prefix}{k}")
                            blocks.extend(b)
                            warns.extend(w)
                    elif isinstance(v, (dict, list)):
                        walk_sources(v, prefix=f"{prefix}{k}.")
            elif isinstance(obj, list):
                for idx, item in enumerate(obj):
                    if isinstance(item, (dict, list)):
                        walk_sources(item, prefix=f"{prefix}[{idx}].")

        walk_sources(payload)

    print(f"Target audited: {label_target}")
    print(f"Files: {len(files)} | Latest feedback on repo: {latest_revs}")
    print(f"Blocking: {len(blocks)} | Warnings: {len(warns)}")
    for item in blocks:
        print(f"  [BLOCK] {item}")
    for item in warns:
        print(f"  [WARN]  {item}")
    status = "PASS" if not blocks else "FAIL"
    print(f"PREFLIGHT: {status}")
    return 0 if not blocks else 1


def audit_branch(repo: Path, branch: str) -> int:
    rc, out, err = run_git(repo, ["diff", "--name-only", f"origin/main...{branch}"])
    if rc != 0:
        print(f"PREFLIGHT: ERROR — git diff failed for {branch}: {err.decode('utf-8', errors='replace').strip()}")
        return 2
    files = [f.strip() for f in out.decode("utf-8", errors="replace").splitlines() if f.strip()]
    return audit_files(repo, branch, files, branch)


def audit_prefix_on_main(repo: Path, prefix: str) -> int:
    rc, out, err = run_git(repo, ["ls-tree", "-r", "--name-only", "origin/main", "results/"])
    if rc != 0:
        print(f"PREFLIGHT: ERROR — ls-tree failed: {err.decode('utf-8', errors='replace').strip()}")
        return 2
    files = [f.strip() for f in out.decode("utf-8", errors="replace").splitlines() if f.strip().startswith(prefix)]
    return audit_files(repo, "origin/main", files, f"origin/main:{prefix}*")


def run_selftest() -> int:
    # 1. Binary guard (16-5)
    assert is_binary_bytes(b"\x1f\x8b\x08\x00gzip") is True
    assert is_binary_bytes("plain utf-8 text".encode("utf-8")) is False

    # 2. PSV token-anchored check (REV-15 near-miss #2: must NOT flag F0_label_shuffled_null)
    good_psv = "arm|val\nF0_label_shuffled_null|0.123\nA1|NA\n"
    assert check_psv_cells(good_psv) == []
    bad_psv = "arm|val\nA1|None\nA2|null\n"
    assert len(check_psv_cells(bad_psv)) == 2

    # 3. Lean comment stripper (REV-15 near-miss #3: `sorry` in docstring -> WARN, not BLOCK; in code -> BLOCK)
    lean_doc_only = "/- 0 sorry, 0 admit, 0 norm_num -/\ntheorem foo : True := by trivial\n"
    b1, w1 = audit_lean_source(lean_doc_only, "reconstruct from origin/main", "doc_only")
    assert len(b1) == 0 and len(w1) == 3
    lean_real_sorry = "theorem bar : False := by sorry\n"
    b2, _ = audit_lean_source(lean_real_sorry, "reconstruct from origin/main", "real_sorry")
    assert len(b2) == 1

    # 4. Lean 15-4 public definitions separation
    lean_with_def = "def myMetric (x : Nat) : Nat := x\ntheorem t1 : True := by trivial\n"
    _, w3 = audit_lean_source(
        lean_with_def, "630 public declarations; reconstruct from origin/main", "def_check"
    )
    assert any("15-4" in w for w in w3)

    # 5. Instruction extraction
    sample_md = "> **15-2.** Publish complement.\n> **16-6.** State residual rank.\n"
    assert [i[0] for i in extract_instructions(sample_md)] == ["15-2", "16-6"]

    # 6. Python API check (15-3, 13-24)
    py_bad = "url = 'https://www.cbioportal.org/api/studies/x/clinical-data?pageSize=50000'"
    _, w4 = audit_python_source(py_bad, "51528 rows fetched", "py_bad")
    assert len(w4) == 3

    # 7. Lean 17-1 overclaim naming guard (weyl/davis_kahan without Matrix/InnerProductSpace)
    lean_overclaim = "theorem weyl_perturbation_bound : True := by trivial\n"
    _, w5 = audit_lean_source(lean_overclaim, "# D125 Weyl bound\nreconstruct from origin/main", "overclaim")
    assert any("17-1" in w for w in w5)

    print("SELFTEST: PASS (7/7 check groups verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Closed-loop Writer-Reviewer pre-flight auditor.")
    ap.add_argument("--selftest", action="store_true", help="Run built-in unit checks.")
    ap.add_argument("--repo", type=Path, default=Path("."), help="Path to git repository.")
    ap.add_argument("--inventory", action="store_true", help="List all FEEDBACK-REV-* rounds and instruction IDs.")
    ap.add_argument("--branch", type=str, help="Git ref/branch of an ext/D## package to audit.")
    ap.add_argument("--prefix", type=str, help="Merged package prefix on origin/main (e.g. results/ext_d121_).")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()
    if args.inventory:
        inv = collect_feedback_inventory(args.repo)
        print(f"Feedback rounds discovered: {len(inv)}")
        for rev_id, meta in inv.items():
            loc = "origin/main" if meta["on_main"] else f"OFF-MAIN ({meta['ref']})"
            ids = ", ".join(meta["instruction_ids"]) if meta["instruction_ids"] else "(none)"
            print(f"  {rev_id}  [{loc}]  items: {ids}")
        return 0
    if args.branch:
        return audit_branch(args.repo, args.branch)
    if args.prefix:
        return audit_prefix_on_main(args.repo, args.prefix)

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
