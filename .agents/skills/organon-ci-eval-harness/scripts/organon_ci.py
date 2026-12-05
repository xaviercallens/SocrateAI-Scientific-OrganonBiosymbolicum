#!/usr/bin/env python3
"""Unified read-only CI, Skill Linter & Regression Eval Harness for Organon Biosymbolicum.

Synthesizes engineering patterns from:
  - addyosmani/agent-skills (validate-skills, validate-reference-links, staged-secret-scan, evals)
  - google/skills (link-checker & index hygiene)
  - google/elephant-goldfish-model (pr-scope-advisory & dual-lens verification)
  - google/agents-cli (code-first agent evaluation & CLI gates)

Usage:
  python3 -B -P organon_ci.py --selftest
  python3 -B -P organon_ci.py --lint-skills /path/to/skills [--strict-portable]
  python3 -B -P organon_ci.py --repo /path/to/repo --run-evals
  python3 -B -P organon_ci.py --repo /path/to/repo --audit-branch ext/D126-slug [--json-report out.json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

MAX_SKILL_MD_BYTES = 24_000
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# Check both `./...` and `../...` relative markdown links
REL_LINK_RE = re.compile(r"\[[^\]]+\]\((\.\.?/[^)#\s]+)\)")
HOST_PATH_PATTERNS = [
    "/" + "ho" + "me/[A-Za-z0-9._-]+",
    "/" + "mn" + "t/[A-Za-z0-9._-]+",
    "/" + "Us" + "ers/[A-Za-z0-9._-]+",
]
SECRET_PATTERNS = [
    r"ghp_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"AIza[0-9A-Za-z_-]{35}",
    r"sk-[A-Za-z0-9]{20,}",
]


def _det_env() -> Dict[str, str]:
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = "0"
    return env


def parse_frontmatter(md_text: str) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    lines = md_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing opening YAML frontmatter `---`"
    end_idx = None
    for idx in range(1, min(len(lines), 40)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "missing closing YAML frontmatter `---`"
    fm: Dict[str, str] = {}
    cur_key = None
    for raw in lines[1:end_idx]:
        if re.match(r"^[A-Za-z0-9_-]+\s*:", raw):
            k, v = raw.split(":", 1)
            cur_key = k.strip()
            fm[cur_key] = v.strip()
        elif cur_key and (raw.startswith(" ") or raw.startswith("\t")):
            fm[cur_key] = (fm[cur_key] + " " + raw.strip()).strip()
    return fm, None


def lint_skills_dir(skills_root: Path, strict_portable: bool = False) -> Tuple[int, dict]:
    errors: List[str] = []
    warnings: List[str] = []
    checked_skills: List[str] = []
    selftests_run: List[str] = []
    env = _det_env()

    if not skills_root.is_dir():
        return 2, {"status": "ERROR", "errors": [f"skills root not found: {skills_root}"]}

    skill_dirs = sorted([p for p in skills_root.iterdir() if p.is_dir() and not p.name.startswith(".")])
    if not skill_dirs:
        return 1, {"status": "FAIL", "errors": [f"no skill subdirectories found in {skills_root}"]}

    for sdir in skill_dirs:
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{sdir.name}: missing required SKILL.md")
            continue
        checked_skills.append(sdir.name)
        raw_bytes = skill_md.read_bytes()
        if len(raw_bytes) > MAX_SKILL_MD_BYTES:
            errors.append(f"{sdir.name}/SKILL.md: exceeds {MAX_SKILL_MD_BYTES} bytes ({len(raw_bytes)})")
        text = raw_bytes.decode("utf-8")
        fm, fm_err = parse_frontmatter(text)
        if fm_err or fm is None:
            errors.append(f"{sdir.name}/SKILL.md: {fm_err}")
        else:
            name = fm.get("name", "").strip("'\"")
            desc = fm.get("description", "").strip("'\"")
            if not name:
                errors.append(f"{sdir.name}/SKILL.md: missing frontmatter `name`")
            elif not NAME_RE.match(name):
                errors.append(f"{sdir.name}/SKILL.md: invalid `name` {name!r} (must be lowercase-hyphenated)")
            elif name != sdir.name:
                warnings.append(f"{sdir.name}/SKILL.md: frontmatter name {name!r} != directory {sdir.name!r}")
            if not desc or len(desc) < 20:
                errors.append(f"{sdir.name}/SKILL.md: missing or overly short frontmatter `description`")

        # Validate relative markdown links (`./...` and `../...`) across all markdown files in skill
        for md_file in sorted(sdir.rglob("*.md")):
            md_txt = md_file.read_text(encoding="utf-8")
            for m in REL_LINK_RE.finditer(md_txt):
                rel_target = m.group(1)
                resolved = (md_file.parent / rel_target).resolve()
                if not resolved.exists():
                    errors.append(f"{md_file.relative_to(skills_root)}: broken relative link {rel_target!r}")

        # Secret & host-path scan across all text files in skill
        for f in sorted(sdir.rglob("*")):
            if not f.is_file() or "__pycache__" in f.parts:
                continue
            try:
                content = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                warnings.append(f"{f.relative_to(skills_root)}: binary file inside skill directory")
                continue
            for pat in SECRET_PATTERNS:
                if re.search(pat, content):
                    errors.append(f"{f.relative_to(skills_root)}: potential secret matched `{pat}`")
            if strict_portable:
                for pat in HOST_PATH_PATTERNS:
                    if re.search(pat, content):
                        errors.append(f"{f.relative_to(skills_root)}: non-portable host path matched `{pat}`")

        # Run --selftest deterministically on any Python script under scripts/
        scripts_dir = sdir / "scripts"
        if scripts_dir.is_dir():
            for py in sorted(scripts_dir.glob("*.py")):
                py_txt = py.read_text(encoding="utf-8")
                if "--selftest" in py_txt:
                    proc = subprocess.run(
                        [sys.executable, "-B", "-P", str(py), "--selftest"],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        env=env,
                        check=False,
                    )
                    selftests_run.append(str(py.relative_to(skills_root)))
                    if proc.returncode != 0 or "PASS" not in proc.stdout:
                        errors.append(
                            f"{py.relative_to(skills_root)}: --selftest FAILED (rc={proc.returncode}): "
                            f"{(proc.stdout + proc.stderr).strip()[:200]}"
                        )

    report = {
        "check": "lint_skills",
        "skills_checked": checked_skills,
        "selftests_run": selftests_run,
        "errors": errors,
        "warnings": warnings,
        "status": "PASS" if not errors else "FAIL",
    }
    print(
        f"SKILLS_LINT: {report['status']} "
        f"(skills={len(checked_skills)}, selftests={len(selftests_run)}, errors={len(errors)}, warnings={len(warnings)})"
    )
    for e in errors:
        print(f"  [ERROR] {e}")
    for w in warnings:
        print(f"  [WARN]  {w}")
    return (0 if not errors else 1), report


def find_loop_preflight(repo: Path) -> Optional[Path]:
    cands = [
        Path(__file__).resolve().parents[2] / "closed-loop-peer-review" / "scripts" / "loop_preflight.py",
        repo / ".agents" / "skills" / "closed-loop-peer-review" / "scripts" / "loop_preflight.py",
    ]
    for c in cands:
        if c.is_file():
            return c
    return None


def run_regression_evals(repo: Path) -> Tuple[int, dict]:
    """Run deterministic regression evals tailored to the repository layout.

    - In the companion research-package repository (`sim/writer_selfcheck.py` + `results/ext_d*`):
      runs the 6 historical `REV-05..REV-17` regression evals (`D119`, `D120`, `D121`, `D125`).
    - In the open Organon Biosymbolicum protocol repository (`scripts/organon_verify.py` +
      `orgabench/` + `orgacell/` + `lean/OrganonBio/`):
      runs the 6 protocol-level executable & detector regression evals.
    """
    lp = find_loop_preflight(repo)
    if lp is None:
        return 2, {"status": "ERROR", "errors": ["loop_preflight.py not found"]}

    env = _det_env()
    is_companion_repo = (repo / "sim" / "writer_selfcheck.py").is_file() and (repo / "results").is_dir()

    if is_companion_repo:
        suite_mode = "companion_research_packages_rev05_rev17"
        cases = [
            {
                "id": "eval_writer_selfcheck_23",
                "cmd": [sys.executable, "-B", "-P", str(repo / "sim" / "writer_selfcheck.py"), "--selftest"],
                "expect_rc": 0,
                "expect_substr": ["SELFTEST PASS"],
                "forbid_substr": [],
            },
            {
                "id": "eval_loop_preflight_7",
                "cmd": [sys.executable, "-B", "-P", str(lp), "--selftest"],
                "expect_rc": 0,
                "expect_substr": ["SELFTEST: PASS (7/7"],
                "forbid_substr": [],
            },
            {
                "id": "eval_d119_catches_13_24_and_15_3",
                "cmd": [sys.executable, "-B", "-P", str(lp), "--repo", str(repo), "--prefix", "results/ext_d119_"],
                "expect_rc": 0,
                "expect_substr": ["13-24", "15-3"],
                "forbid_substr": ["[BLOCK]"],
            },
            {
                "id": "eval_d120_zero_false_positive_on_shuffled_null",
                "cmd": [sys.executable, "-B", "-P", str(lp), "--repo", str(repo), "--prefix", "results/ext_d120_"],
                "expect_rc": 0,
                "expect_substr": ["PREFLIGHT: PASS"],
                "forbid_substr": ["forbidden Python/null token", "[BLOCK]"],
            },
            {
                "id": "eval_d121_catches_15_4_15_5_and_docstring_nearmiss",
                "cmd": [sys.executable, "-B", "-P", str(lp), "--repo", str(repo), "--prefix", "results/ext_d121_"],
                "expect_rc": 0,
                "expect_substr": ["15-4", "15-5", "docstring"],
                "forbid_substr": ["[BLOCK]"],
            },
            {
                "id": "eval_d125_catches_17_1_weyl_overclaim",
                "cmd": [sys.executable, "-B", "-P", str(lp), "--repo", str(repo), "--prefix", "results/ext_d125_"],
                "expect_rc": 0,
                "expect_substr": ["17-1 naming overclaim"],
                "forbid_substr": ["[BLOCK]"],
            },
        ]
    else:
        suite_mode = "organon_protocol_repo_evals"
        cases = [
            {
                "id": "eval_loop_preflight_7",
                "cmd": [sys.executable, "-B", "-P", str(lp), "--selftest"],
                "expect_rc": 0,
                "expect_substr": ["SELFTEST: PASS (7/7"],
                "forbid_substr": [],
            },
            {
                "id": "eval_organon_verify_detectors",
                "cmd": [sys.executable, "-B", "-P", str(repo / "scripts" / "organon_verify.py"), "--selftest"],
                "expect_rc": 0,
                "expect_substr": ["ORGANON_VERIFY_SELFTEST: PASS"],
                "forbid_substr": [],
            },
            {
                "id": "eval_orgabench_invariants",
                "cmd": [sys.executable, "-B", "-P", str(repo / "orgabench" / "invariants.py"), "--selftest"],
                "expect_rc": 0,
                "expect_substr": ["ORGABENCH_INVARIANTS_SELFTEST: PASS"],
                "forbid_substr": [],
            },
            {
                "id": "eval_orgacell_spatial_primitives",
                "cmd": [sys.executable, "-B", "-P", str(repo / "orgacell" / "spatial_pipeline_spec.py"), "--selftest"],
                "expect_rc": 0,
                "expect_substr": ["ORGACELL_SPATIAL_SELFTEST: PASS"],
                "forbid_substr": [],
            },
            {
                "id": "eval_lean_similarity_auditor",
                "cmd": [sys.executable, "-B", "-P", str(repo / "lean" / "scripts" / "lean_similarity_audit.py"), "--selftest"],
                "expect_rc": 0,
                "expect_substr": ["LEAN_SIMILARITY_AUDIT_SELFTEST: PASS"],
                "forbid_substr": [],
            },
            {
                "id": "eval_repo_hygiene_and_lean_checksums",
                "cmd": [sys.executable, "-B", "-P", str(repo / "scripts" / "organon_verify.py"), "--check-repo", "--repo", str(repo), "--skip-selftests"],
                "expect_rc": 0,
                "expect_substr": ["ORGANON_VERIFY: PASS (errors=0)"],
                "forbid_substr": ["[FAIL]"],
            },
        ]

    results = []
    failed = 0
    for c in cases:
        proc = subprocess.run(c["cmd"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, check=False)
        out = proc.stdout + proc.stderr
        ok = proc.returncode == c["expect_rc"]
        missing = [s for s in c["expect_substr"] if s not in out]
        forbidden_hit = [s for s in c["forbid_substr"] if s in out]
        if missing or forbidden_hit:
            ok = False
        if not ok:
            failed += 1
        results.append({
            "id": c["id"],
            "pass": ok,
            "rc": proc.returncode,
            "missing": missing,
            "forbidden_hit": forbidden_hit,
        })
        tag = "PASS" if ok else "FAIL"
        print(f"  [{tag}] {c['id']}" + (f" (missing={missing}, forbid={forbidden_hit})" if not ok else ""))

    report = {
        "check": "regression_evals",
        "mode": suite_mode,
        "total": len(cases),
        "passed": len(cases) - failed,
        "failed": failed,
        "cases": results,
        "status": "PASS" if failed == 0 else "FAIL",
    }
    print(f"EVALS ({suite_mode}): {report['status']} ({report['passed']}/{report['total']})")
    return (0 if failed == 0 else 1), report


def audit_branch_all_gates(repo: Path, branch: str) -> Tuple[int, dict]:
    """Run all 4 mechanical CI gates on an ext/D## branch in the companion research-package repo."""
    if not (repo / "sim" / "writer_selfcheck.py").is_file():
        msg = "Companion research-package scripts (`sim/writer_selfcheck.py`) not present in this repository."
        print(f"BRANCH_CI ({branch}): ERROR — {msg}")
        return 2, {"check": "branch_ci", "branch": branch, "status": "ERROR", "errors": [msg]}

    lp = find_loop_preflight(repo)
    env = _det_env()
    gates = []
    failed = 0

    def run_step(name: str, cmd: List[str], required_substr: str):
        nonlocal failed
        proc = subprocess.run(cmd, cwd=str(repo), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, check=False)
        out = proc.stdout + proc.stderr
        ok = (proc.returncode == 0) and (required_substr in out)
        if not ok:
            failed += 1
        gates.append({"gate": name, "pass": ok, "rc": proc.returncode, "tail": out.strip().splitlines()[-4:]})
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} (rc={proc.returncode})")

    run_step(
        "gate1_writer_selfcheck",
        [sys.executable, "-B", "-P", "sim/writer_selfcheck.py", "--branch", branch],
        "SELFCHECK: PASS",
    )
    if lp is not None:
        run_step(
            "gate2_loop_preflight",
            [sys.executable, "-B", "-P", str(lp), "--repo", str(repo), "--branch", branch],
            "PREFLIGHT: PASS",
        )
    branch_lit = repr(branch)
    run_step(
        "gate3_ext_pr_check",
        [
            sys.executable,
            "-B",
            "-P",
            "-c",
            "import subprocess, sys; sys.path.insert(0, 'sim'); import ext_pr_check; "
            f"b = {branch_lit}; "
            "raw = subprocess.check_output(['git', 'diff', '--name-status', 'origin/main...' + b], text=True).splitlines(); "
            "changes = [tuple(ln.split('\\t', 1)) for ln in raw if '\\t' in ln]; "
            "read = lambda p: subprocess.check_output(['git', 'show', b + ':' + p], text=True); "
            "bad = ext_pr_check.check(changes, read); "
            "print('FORM OK' if not bad else f'REJECT: {bad}'); sys.exit(0 if not bad else 1)",
        ],
        "FORM OK",
    )
    run_step(
        "gate4_check_ledger",
        [sys.executable, "-B", "-P", "sim/check_ledger.py"],
        "VERDICT: ACCEPTED",
    )

    report = {
        "check": "branch_ci",
        "branch": branch,
        "gates": gates,
        "status": "PASS" if failed == 0 else "FAIL",
    }
    print(f"BRANCH_CI ({branch}): {report['status']} ({len(gates) - failed}/{len(gates)})")
    return (0 if failed == 0 else 1), report


def run_selftest() -> int:
    # 1. Valid frontmatter parsing
    fm, err = parse_frontmatter("---\nname: demo-skill\ndescription: >-\n  Valid description for testing.\n---\n# Hi\n")
    assert err is None and fm is not None and fm["name"] == "demo-skill"

    # 2. Missing frontmatter rejected
    fm2, err2 = parse_frontmatter("# No frontmatter\n")
    assert fm2 is None and err2 is not None

    # 3. Name regex validation
    assert NAME_RE.match("closed-loop-peer-review") is not None
    assert NAME_RE.match("Bad_Name") is None

    # 4. Relative link extraction (`./...` and `../...`)
    links = REL_LINK_RE.findall("See [ref](./references/doc.md), [up](../README.md), and [ext](https://example.com).")
    assert links == ["./references/doc.md", "../README.md"]

    print("SELFTEST: PASS (4/4 organon_ci checks verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Organon unified CI, skill linter & eval harness.")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--lint-skills", type=Path, help="Directory containing skill folders to lint.")
    ap.add_argument("--strict-portable", action="store_true", help="Fail if any host path appears inside skills.")
    ap.add_argument("--repo", type=Path, default=Path("."), help="Path to Organon git repository.")
    ap.add_argument("--run-evals", action="store_true", help="Run repository-appropriate regression evals.")
    ap.add_argument("--audit-branch", type=str, help="Run all 4 mechanical CI gates on an ext/D## branch (companion repo).")
    ap.add_argument("--json-report", type=Path, help="Optional path to write structured JSON CI report.")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()

    overall_rc = 0
    reports = []
    if args.lint_skills:
        rc, rep = lint_skills_dir(args.lint_skills, strict_portable=args.strict_portable)
        overall_rc = max(overall_rc, rc)
        reports.append(rep)
    if args.run_evals:
        rc, rep = run_regression_evals(args.repo)
        overall_rc = max(overall_rc, rc)
        reports.append(rep)
    if args.audit_branch:
        rc, rep = audit_branch_all_gates(args.repo, args.audit_branch)
        overall_rc = max(overall_rc, rc)
        reports.append(rep)

    if args.json_report and reports:
        args.json_report.write_text(json.dumps({"reports": reports}, indent=2) + "\n", encoding="utf-8")

    if not reports:
        ap.print_help()
    return overall_rc


if __name__ == "__main__":
    sys.exit(main())
