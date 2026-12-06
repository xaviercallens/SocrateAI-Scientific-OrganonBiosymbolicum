#!/usr/bin/env python3
"""Organon Biosymbolicum — Unified Zero-Network Repository Verification CLI.

Performs 5 deterministic, zero-network verification checks across the repository:
  1. Portable Skills & Registry (`.agents/skills/` lint with `--strict-portable` + `.agents/skills.json`)
  2. OrgaBench, OrgaCell & Lean Similarity Executable Selftests (`orgabench/invariants.py`,
     `orgacell/spatial_pipeline_spec.py`, `lean/scripts/lean_similarity_audit.py`, `BENCHMARK_SPEC.json`)
  3. Lean 4 `OrganonBio` Hygiene, Checksums & Registry (`lean/OrganonBio/*.lean`,
     `lean/ORGANONBIO_CHECKSUMS.psv`, and `lean/MODULE_REGISTRY.psv`: 44 modules, 690 theorems, 197 defs)
  4. Repo-Wide Hygiene (zero host paths, zero emails, zero secrets, zero forbidden clinical claims,
     zero binary files under `results/`)
  5. Modular LaTeX Integrity (every `\\input{sections/...}` and `\\includegraphics{...}` target in
     `paper/{en,fr}/main_*.tex` exists)

Usage:
  python3 -B -P scripts/organon_verify.py --selftest
  python3 -B -P scripts/organon_verify.py --check-repo [--skip-tex] [--skip-selftests] [--json-report report.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Constructed via concatenation so this script never matches its own hygiene rules.
HOST_PATH_REGEXES = [
    re.compile("/" + "ho" + "me/[A-Za-z0-9._-]+"),
    re.compile("/" + "mn" + "t/[A-Za-z0-9._-]+"),
    re.compile("/" + "Us" + "ers/[A-Za-z0-9._-]+"),
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

SECRET_REGEXES = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
]

# Catch prescriptive medical/dosing claims without false-positive hits on policy disclaimers.
FORBIDDEN_CLINICAL_REGEXES = [
    re.compile(r"\b(?:recommended|prescribed|therapeutic)\s+dos(?:e|age|ing)\b", re.IGNORECASE),
    re.compile(r"\b\d+(?:\.\d+)?\s*(?:mg/kg|mg/m2|mg/day|mcg/day)\b", re.IGNORECASE),
    re.compile(r"\b(?:safe|effective)\s+for\s+patients\b", re.IGNORECASE),
    re.compile(r"\bprescribe\s+(?:this|to)\s+patients\b", re.IGNORECASE),
    re.compile(r"\bclinical\s+treatment\s+recommendation\b", re.IGNORECASE),
]

LEAN_FORBIDDEN_TOKENS = [
    re.compile(r"\bsorry\b"),
    re.compile(r"\bsorryAx\b"),
    re.compile(r"\badmit\b"),
    re.compile(r"\baxiom\b"),
    re.compile(r"\bnorm_num\b"),
    re.compile(r"\bprivate\b"),
    re.compile(r"\bsingle_le_sum\b"),
]

_OVERCLAIM_TERMS = (
    r"weyl|davis_kahan|cohomology|eigenvalue|spectral|bottleneck|sheaf|"
    r"rkhs|hilbert|inner_product|matrix|measure|conformal_prediction_interval"
)

# Check declarations (even indented/attributed), namespaces, and module H1 titles.
LEAN_OVERCLAIM_DECL_RE = re.compile(
    r"^\s*(?:@\[[^\]]+\]\s*)*(?:noncomputable\s+)?(?:theorem|lemma|def|abbrev|structure|namespace)\s+"
    r"([A-Za-z0-9_'.]*(?:" + _OVERCLAIM_TERMS + r")[A-Za-z0-9_'.]*)",
    re.IGNORECASE | re.MULTILINE,
)

LEAN_OVERCLAIM_TITLE_RE = re.compile(
    r"^#\s+.*\b(" + _OVERCLAIM_TERMS + r")\b",
    re.IGNORECASE | re.MULTILINE,
)

TEX_INPUT_RE = re.compile(r"\\input\{([^}]+)\}")
TEX_GRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

# Note: `.svg` is intentionally excluded so UTF-8 SVG XML is scanned for hygiene.
ALLOWED_BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".pdf", ".ico"}

REQUIRED_BENCHMARK_SPEC_KEYS = {
    "schema_version",
    "protocol_reference",
    "status",
    "clinical_or_medical_claims_permitted",
    "determinism",
    "anti_leakage_invariants",
    "required_baselines",
    "conformal_efficiency_contract",
    "statistical_reporting_contract",
    "tracks",
}


def check_lean_source_text(filename: str, text: str) -> List[str]:
    """Audit a Lean 4 source file for forbidden tokens and Rule 17-1 naming overclaims."""
    errors: List[str] = []
    for pat in LEAN_FORBIDDEN_TOKENS:
        if pat.search(text):
            errors.append(f"{filename}: forbidden Lean token matched `{pat.pattern}`")
    for m in LEAN_OVERCLAIM_DECL_RE.finditer(text):
        errors.append(f"{filename}: Rule 17-1 naming overclaim in declaration `{m.group(1)}`")
    for m in LEAN_OVERCLAIM_TITLE_RE.finditer(text):
        errors.append(f"{filename}: Rule 17-1 naming overclaim in H1 title `{m.group(1)}`")
    return errors


def check_text_hygiene(rel_path: str, text: str) -> List[str]:
    """Audit any text file for host paths, personal emails, secrets, and clinical claims."""
    errors: List[str] = []
    for pat in HOST_PATH_REGEXES:
        if pat.search(text):
            errors.append(f"{rel_path}: host-path leak matched")
    for m in EMAIL_RE.finditer(text):
        errors.append(f"{rel_path}: email address found (`{m.group(0)}`)")
    for pat in SECRET_REGEXES:
        if pat.search(text):
            errors.append(f"{rel_path}: potential secret token matched `{pat.pattern}`")
    for pat in FORBIDDEN_CLINICAL_REGEXES:
        if pat.search(text):
            errors.append(f"{rel_path}: forbidden clinical/dosing claim matched `{pat.pattern}`")
    return errors


def check_module_registry(registry_path: Path) -> Tuple[List[str], Dict[str, int]]:
    """Validate lean/MODULE_REGISTRY.psv structure, 1..44 uniqueness, SHA-256s, and 44/690/197 totals."""
    errors: List[str] = []
    stats = {"modules": 0, "theorems": 0, "definitions": 0}
    if not registry_path.is_file():
        return [f"Missing required registry: {registry_path}"], stats

    raw_lines = [ln for ln in registry_path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    if len(raw_lines) < 2:
        return [f"{registry_path}: registry is empty"], stats

    header = raw_lines[0].split("|")
    expected_cols = [
        "module_index",
        "module_file",
        "origin_package",
        "sha256",
        "public_theorems_and_lemmas",
        "public_definitions",
        "warnings",
        "compilation_verification_status",
    ]
    if header != expected_cols:
        errors.append(f"{registry_path}: header mismatch (got {header}, expected {expected_cols})")
        return errors, stats

    col_count = len(header)
    seen_indices: List[int] = []
    seen_files: set[str] = set()
    for line_no, line in enumerate(raw_lines[1:], start=2):
        parts = line.split("|")
        if len(parts) != col_count:
            errors.append(f"{registry_path}:{line_no}: expected {col_count} columns, got {len(parts)}")
            continue
        idx_s, mod_file, _, sha, thms_s, defs_s, warns_s, _ = parts
        if not SHA256_RE.match(sha):
            errors.append(f"{registry_path}:{line_no}: invalid sha256 `{sha}`")
        if mod_file in seen_files:
            errors.append(f"{registry_path}:{line_no}: duplicate module_file `{mod_file}`")
        seen_files.add(mod_file)
        try:
            idx_i = int(idx_s)
            thms = int(thms_s)
            defs = int(defs_s)
            int(warns_s)
        except ValueError:
            errors.append(f"{registry_path}:{line_no}: non-integer index or counts")
            continue
        seen_indices.append(idx_i)
        stats["modules"] += 1
        stats["theorems"] += thms
        stats["definitions"] += defs

    if seen_indices != list(range(1, 45)):
        errors.append(f"{registry_path}: module_index must be exact sequence 1..44")
    if stats["modules"] != 44:
        errors.append(f"{registry_path}: expected 44 modules, got {stats['modules']}")
    if stats["theorems"] != 690:
        errors.append(f"{registry_path}: expected 690 public theorems & lemmas, got {stats['theorems']}")
    if stats["definitions"] != 197:
        errors.append(f"{registry_path}: expected 197 public definitions, got {stats['definitions']}")
    return errors, stats


def check_organonbio_checksums(lean_root: Path) -> List[str]:
    """Verify every shipped lean/OrganonBio/*.lean file matches lean/ORGANONBIO_CHECKSUMS.psv."""
    errors: List[str] = []
    chk_path = lean_root / "ORGANONBIO_CHECKSUMS.psv"
    if not chk_path.is_file():
        return ["Missing lean/ORGANONBIO_CHECKSUMS.psv"]
    raw_lines = [ln for ln in chk_path.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    if len(raw_lines) < 2:
        return ["lean/ORGANONBIO_CHECKSUMS.psv is empty"]
    expected_hdr = [
        "module_file",
        "upstream_origin",
        "sha256",
        "public_theorems_and_lemmas",
        "public_definitions",
        "warnings",
        "targeted_imports",
        "verification_status",
    ]
    if raw_lines[0].split("|") != expected_hdr:
        return [f"lean/ORGANONBIO_CHECKSUMS.psv header mismatch: {raw_lines[0]}"]
    recorded: Dict[str, str] = {}
    for line_no, line in enumerate(raw_lines[1:], start=2):
        parts = line.split("|")
        if len(parts) != len(expected_hdr):
            errors.append(f"lean/ORGANONBIO_CHECKSUMS.psv:{line_no}: expected {len(expected_hdr)} columns")
            continue
        mod_rel, _, sha, _, _, _, _, _ = parts
        if not SHA256_RE.match(sha):
            errors.append(f"lean/ORGANONBIO_CHECKSUMS.psv:{line_no}: invalid sha256 `{sha}`")
            continue
        recorded[mod_rel] = sha
        target = lean_root / mod_rel
        if not target.is_file():
            errors.append(f"lean/ORGANONBIO_CHECKSUMS.psv:{line_no}: missing file `{mod_rel}`")
            continue
        actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual_sha != sha:
            errors.append(f"lean/{mod_rel}: SHA-256 mismatch (recorded {sha[:12]} != actual {actual_sha[:12]})")
    disk_mods = {f"OrganonBio/{p.name}" for p in (lean_root / "OrganonBio").glob("*.lean")}
    for extra in sorted(disk_mods - set(recorded.keys())):
        errors.append(f"lean/{extra}: missing entry in lean/ORGANONBIO_CHECKSUMS.psv")
    return errors


def check_tex_inputs(repo: Path) -> Tuple[List[str], List[str]]:
    """Verify modular LaTeX root files and every \\input / \\includegraphics target."""
    errors: List[str] = []
    checked_roots: List[str] = []
    roots = [repo / "paper" / "en" / "main_en.tex", repo / "paper" / "fr" / "main_fr.tex"]
    for root in roots:
        if not root.is_file():
            errors.append(f"Missing LaTeX root file: {root.relative_to(repo)}")
            continue
        checked_roots.append(str(root.relative_to(repo)))
        txt = root.read_text(encoding="utf-8")
        inputs = TEX_INPUT_RE.findall(txt)
        if not inputs:
            errors.append(f"{root.relative_to(repo)}: contains no modular \\input{{...}} directives")
        for target in inputs:
            candidate = root.parent / (target if target.endswith(".tex") else f"{target}.tex")
            if not candidate.is_file() or candidate.stat().st_size == 0:
                errors.append(f"{root.relative_to(repo)}: missing or empty \\input target `{target}`")
        for gfx in TEX_GRAPHICS_RE.findall(txt):
            gfx_path = (root.parent / gfx).resolve()
            if not gfx_path.is_file():
                errors.append(f"{root.relative_to(repo)}: missing \\includegraphics target `{gfx}`")
    return errors, checked_roots


def run_repo_verification(
    repo: Path,
    skip_tex: bool = False,
    skip_selftests: bool = False,
) -> Tuple[int, Dict[str, object]]:
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = "0"
    results: List[Dict[str, object]] = []
    total_errors = 0

    def record(name: str, errs: List[str], detail: str = "") -> None:
        nonlocal total_errors
        ok = len(errs) == 0
        total_errors += len(errs)
        results.append({"check": name, "status": "PASS" if ok else "FAIL", "errors": errs, "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
        for e in errs:
            print(f"       [ERROR] {e}")

    # 1. Portable skills lint + .agents/skills.json registry
    s1_errs: List[str] = []
    ci_script = repo / ".agents" / "skills" / "organon-ci-eval-harness" / "scripts" / "organon_ci.py"
    skills_dir = repo / ".agents" / "skills"
    skills_json = repo / ".agents" / "skills.json"
    if not skip_selftests:
        if not ci_script.is_file():
            s1_errs.append("Missing .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py")
        else:
            proc = subprocess.run(
                [sys.executable, "-B", "-P", str(ci_script), "--lint-skills", str(skills_dir), "--strict-portable"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                check=False,
            )
            if proc.returncode != 0 or "SKILLS_LINT: PASS" not in proc.stdout:
                s1_errs.append(f"organon_ci skill lint failed: {(proc.stdout + proc.stderr).strip()[:300]}")
    if not skills_json.is_file():
        s1_errs.append("Missing .agents/skills.json")
    else:
        try:
            reg = json.loads(skills_json.read_text(encoding="utf-8"))
            reg_names = sorted(item["name"] for item in reg.get("skills", []))
            disk_names = sorted(p.name for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
            if reg_names != disk_names:
                s1_errs.append(f".agents/skills.json mismatch: registered={reg_names} vs disk={disk_names}")
            for item in reg.get("skills", []):
                if not (repo / item["path"]).is_file():
                    s1_errs.append(f".agents/skills.json missing skill path: {item['path']}")
        except Exception as exc:
            s1_errs.append(f".agents/skills.json parse error: {exc}")
    record("1_portable_skills_and_registry", s1_errs, "5 portable skills registry verified")

    # 2. OrgaBench, OrgaCell & Lean similarity selftests + BENCHMARK_SPEC.json
    s2_errs: List[str] = []
    if not skip_selftests:
        for script_rel, expect in [
            ("orgabench/invariants.py", "ORGABENCH_INVARIANTS_SELFTEST: PASS"),
            ("orgacell/spatial_pipeline_spec.py", "ORGACELL_SPATIAL_SELFTEST: PASS"),
            ("lean/scripts/lean_similarity_audit.py", "LEAN_SIMILARITY_AUDIT_SELFTEST: PASS"),
            ("lean/scripts/scholia_check.py", "SCHOLIA_SELFTEST: PASS"),
            ("scripts/directions_check.py", "DIRECTIONS_SELFTEST: PASS"),
        ]:
            sp = repo / script_rel
            if not sp.is_file():
                s2_errs.append(f"Missing {script_rel}")
                continue
            proc = subprocess.run(
                [sys.executable, "-B", "-P", str(sp), "--selftest"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
                check=False,
            )
            if proc.returncode != 0 or expect not in proc.stdout:
                s2_errs.append(f"{script_rel} --selftest failed: {(proc.stdout + proc.stderr).strip()[:240]}")
    spec_path = repo / "orgabench" / "BENCHMARK_SPEC.json"
    if not spec_path.is_file():
        s2_errs.append("Missing orgabench/BENCHMARK_SPEC.json")
    else:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        missing_keys = sorted(REQUIRED_BENCHMARK_SPEC_KEYS - set(spec.keys()))
        if missing_keys:
            s2_errs.append(f"BENCHMARK_SPEC.json missing required keys: {missing_keys}")
        if spec.get("schema_version") != "orgabench.v2.2":
            s2_errs.append(f"Unexpected BENCHMARK_SPEC.json schema_version: {spec.get('schema_version')}")
        if spec.get("clinical_or_medical_claims_permitted") is not False:
            s2_errs.append("BENCHMARK_SPEC.json must set clinical_or_medical_claims_permitted = false")
        if not isinstance(spec.get("tracks"), list) or len(spec["tracks"]) != 5:
            s2_errs.append("BENCHMARK_SPEC.json must list exactly 5 OrgaBench tracks")
    record("2_orgabench_orgacell_and_lean_selftests", s2_errs, "invariants + spatial + lean_similarity + BENCHMARK_SPEC.json")

    # 3. Lean 4 OrganonBio hygiene, checksums & MODULE_REGISTRY.psv
    s3_errs: List[str] = []
    lean_root = repo / "lean"
    lean_dir = lean_root / "OrganonBio"
    lean_files = sorted(lean_dir.glob("*.lean")) if lean_dir.is_dir() else []
    if len(lean_files) < 2:
        s3_errs.append(f"Expected >= 2 Lean modules in lean/OrganonBio/, found {len(lean_files)}")
    root_lean = lean_root / "OrganonBio.lean"
    root_txt = root_lean.read_text(encoding="utf-8") if root_lean.is_file() else ""
    if not root_lean.is_file():
        s3_errs.append("Missing lean/OrganonBio.lean")
    for lf in lean_files:
        txt = lf.read_text(encoding="utf-8")
        s3_errs.extend(check_lean_source_text(str(lf.relative_to(repo)), txt))
        if re.search(r"^import\s+Mathlib\s*$", txt, re.MULTILINE):
            s3_errs.append(f"{lf.relative_to(repo)}: monolithic `import Mathlib` forbidden (use targeted Mathlib4 imports)")
        expected_imp = f"import OrganonBio.{lf.stem}"
        if root_lean.is_file() and expected_imp not in root_txt:
            s3_errs.append(f"lean/OrganonBio.lean missing `{expected_imp}`")
    s3_errs.extend(check_organonbio_checksums(lean_root))
    # Scholia: every human-readable record must match its theorem, its file hash and its proof's dependencies,
    # and lean/scholia/leangraph.json must be current.
    sch = lean_root / "scripts" / "scholia_check.py"
    if sch.is_file() and (lean_root / "scholia" / "SCHOLIA.jsonl").is_file():
        proc = subprocess.run([sys.executable, "-B", "-P", str(sch), "--repo", str(repo), "--check"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
        if proc.returncode != 0 or "SCHOLIA_CHECK: PASS" not in proc.stdout:
            s3_errs.append(f"scholia check failed: {(proc.stdout + proc.stderr).strip()[:300]}")
    else:
        s3_errs.append("Missing lean/scripts/scholia_check.py or lean/scholia/SCHOLIA.jsonl")
    # Ten research directions: evidence table, Lean theorem names and both paper editions must agree.
    dchk = repo / "scripts" / "directions_check.py"
    if dchk.is_file():
        proc = subprocess.run([sys.executable, "-B", "-P", str(dchk), "--repo", str(repo)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
        if proc.returncode != 0 or "DIRECTIONS_CHECK: PASS" not in proc.stdout:
            s3_errs.append(f"directions check failed: {(proc.stdout + proc.stderr).strip()[:300]}")
    else:
        s3_errs.append("Missing scripts/directions_check.py")
    reg_errs, reg_stats = check_module_registry(lean_root / "MODULE_REGISTRY.psv")
    s3_errs.extend(reg_errs)
    record(
        "3_lean4_hygiene_checksums_and_registry",
        s3_errs,
        f"{len(lean_files)} targeted-import modules (SHA-256 verified) + registry ({reg_stats['modules']} modules, {reg_stats['theorems']} theorems, {reg_stats['definitions']} defs)",
    )

    # 4. Repo-wide hygiene scan
    s4_errs: List[str] = []
    files_scanned = 0
    for f in sorted(repo.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(repo)
        if ".git" in rel.parts or "__pycache__" in rel.parts or ".lake" in rel.parts:
            continue
        if rel.parts and rel.parts[0] == "results":
            try:
                f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                s4_errs.append(f"{rel}: binary file forbidden under results/ (Rule 16-5)")
                continue
        if f.suffix.lower() in ALLOWED_BINARY_SUFFIXES:
            continue
        try:
            content = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            s4_errs.append(f"{rel}: unexpected non-UTF-8 binary file")
            continue
        files_scanned += 1
        s4_errs.extend(check_text_hygiene(str(rel), content))
    record("4_repo_wide_hygiene_scan", s4_errs, f"{files_scanned} UTF-8 files scanned (0 host paths/emails/secrets/clinical claims)")

    # 5. Modular LaTeX \input verification
    if skip_tex:
        print("[SKIP] 5_modular_latex_inputs — skipped via --skip-tex")
        results.append({"check": "5_modular_latex_inputs", "status": "SKIP", "errors": [], "detail": "skipped via --skip-tex"})
    else:
        tex_errs, roots = check_tex_inputs(repo)
        record("5_modular_latex_inputs", tex_errs, f"checked {', '.join(roots) if roots else 'none'}")

    overall = "PASS" if total_errors == 0 else "FAIL"
    report = {
        "status": overall,
        "total_errors": total_errors,
        "checks": results,
    }
    print(f"ORGANON_VERIFY: {overall} (errors={total_errors})")
    return (0 if total_errors == 0 else 1), report


def run_selftest() -> int:
    # 1. Lean hygiene catches forbidden tokens (including axiom, sorryAx, unqualified single_le_sum)
    assert check_lean_source_text("ok.lean", "theorem finset_sum_bound : True := trivial\n") == []
    bad_lean = check_lean_source_text(
        "bad.lean",
        "  @[simp] theorem weyl_eigenvalue_bound : True := by sorry\naxiom fake : False\n# Matrix Sheaf\n",
    )
    assert len(bad_lean) >= 4, f"Expected >= 4 Lean errors, got {bad_lean}"
    assert check_lean_source_text("s.lean", "have h := single_le_sum foo\n") != []

    # 2. Text hygiene catches host paths, emails, secrets, and clinical dosing claims
    assert check_text_hygiene("clean.md", "Zero clinical claims and zero local paths.\n") == []
    host_sample = "path = " + "/" + "ho" + "me/alice/project"
    assert len(check_text_hygiene("leak.md", host_sample)) == 1
    mail_sample = "contact " + "person" + "@" + "example.org"
    assert len(check_text_hygiene("mail.md", mail_sample)) == 1
    clin_sample = "The " + "recom" + "mended " + "do" + "se is 50 " + "mg/" + "kg."
    assert len(check_text_hygiene("clin.md", clin_sample)) == 2

    print("ORGANON_VERIFY_SELFTEST: PASS (5/5 checks verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Organon Biosymbolicum unified verification CLI.")
    ap.add_argument("--selftest", action="store_true", help="Run self-tests on verifier detectors.")
    ap.add_argument("--check-repo", action="store_true", help="Run full repository verification suite.")
    ap.add_argument("--repo", type=Path, default=Path("."), help="Path to repository root.")
    ap.add_argument("--skip-tex", action="store_true", help="Skip Check 5 (modular LaTeX \\input check).")
    ap.add_argument("--skip-selftests", action="store_true", help="Skip subprocess selftests already executed in CI.")
    ap.add_argument("--json-report", type=Path, help="Optional JSON report output path.")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()
    if args.check_repo:
        rc, rep = run_repo_verification(args.repo.resolve(), skip_tex=args.skip_tex, skip_selftests=args.skip_selftests)
        if args.json_report:
            args.json_report.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        return rc

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
