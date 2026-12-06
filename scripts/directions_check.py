"""Check the evidence behind the ten research directions of paper Section 8.

paper/data/directions_evidence.psv lists, for each direction, the numbers it rests on, the source file and line
in the non-public source repository, the SHA-256 of that file, the commit, the quote, and the Lean theorems that
check the decision arithmetic on those numbers (lean/OrganonBio/DirectionEvidence.lean).

This script checks the bookkeeping, not the science:
  1. the table has the right columns, every status is one of the allowed words, every hash is a SHA-256 or empty;
  2. every direction 1..10 has at least one row;
  3. every theorem named in the table exists in the Lean module, and every `dNN_` theorem of the module is named;
  4. the theorem and definition counts written in the module header equal the real counts;
  5. both language editions of Section 8 carry the ten direction labels dir:01 .. dir:10.
It does not open the source repository (not public) and does not run Lean; the kernel check is a separate step
(see lean/README.md).

Usage:
  python3 -B -P scripts/directions_check.py --selftest
  python3 -B -P scripts/directions_check.py --repo .
"""
import argparse
import re
import sys
from pathlib import Path

COLS = ["direction", "quantity", "value", "lower", "upper", "source_file", "source_line", "source_sha256",
        "source_commit", "quote", "lean_theorems", "status"]
STATUS = {"from_log", "from_facts_file", "recomputed_from_psv", "not_reverified_in_this_session"}
SHA = re.compile(r"^[0-9a-f]{64}$")
THM = re.compile(r"^theorem\s+([A-Za-z0-9_']+)", re.MULTILINE)
DEF = re.compile(r"^def\s+([A-Za-z0-9_']+)", re.MULTILINE)
SPEC = re.compile(r"^d(\d\d)_")


def check(psv_text, lean_text, tex_texts):
    errs = []
    lines = [x for x in psv_text.splitlines() if x.strip()]
    if not lines or lines[0].split("|") != COLS:
        return ["directions_evidence.psv: header differs from the expected columns"]
    seen = set()
    named = set()
    for n, line in enumerate(lines[1:], start=2):
        f = line.split("|")
        if len(f) != len(COLS):
            errs.append(f"psv line {n}: {len(f)} fields, expected {len(COLS)}")
            continue
        row = dict(zip(COLS, f))
        if not row["direction"].isdigit() or not 1 <= int(row["direction"]) <= 10:
            errs.append(f"psv line {n}: direction `{row['direction']}` is not 1..10")
        else:
            seen.add(int(row["direction"]))
        if row["status"] not in STATUS:
            errs.append(f"psv line {n}: status `{row['status']}` not allowed")
        for h in filter(None, row["source_sha256"].split(";")):
            if not SHA.match(h):
                errs.append(f"psv line {n}: bad sha256")
        if row["status"] in ("from_log", "from_facts_file") and not (row["source_line"].isdigit() and row["quote"]):
            errs.append(f"psv line {n}: a row taken from a file needs a line number and a quote")
        for t in [x.strip() for x in row["lean_theorems"].split(";") if x.strip()]:
            named.add(t)
    missing_dirs = sorted(set(range(1, 11)) - seen)
    if missing_dirs:
        errs.append(f"psv: no row for direction(s) {missing_dirs}")
    thms = THM.findall(lean_text)
    defs = DEF.findall(lean_text)
    for t in sorted(named):
        if t not in thms:
            errs.append(f"psv names theorem `{t}` which is not in DirectionEvidence.lean")
    for t in thms:
        if SPEC.match(t) and t not in named:
            errs.append(f"theorem `{t}` is not named by any psv row")
    m = re.search(r"## Public Theorems \((\d+):", lean_text)
    if not m or int(m.group(1)) != len(thms):
        errs.append(f"module header says {m.group(1) if m else '?'} theorems, file has {len(thms)}")
    m = re.search(r"## Public Definitions \((\d+)\)", lean_text)
    if not m or int(m.group(1)) != len(defs):
        errs.append(f"module header says {m.group(1) if m else '?'} definitions, file has {len(defs)}")
    for name, tx in tex_texts.items():
        for i in range(1, 11):
            if tx.count(f"\\label{{dir:{i:02d}") != 1:
                errs.append(f"{name}: label dir:{i:02d} must appear exactly once")
    return errs


def selftest():
    rows = ["|".join(COLS)]
    for i in range(1, 11):
        rows.append("|".join([str(i), "q", "1", "", "", "f", "3", "a" * 64, "abc", "quote", "d%02d_x" % i, "from_log"]))
    psv = "\n".join(rows) + "\n"
    lean = "/-!\n## Public Definitions (1)\n## Public Theorems (10: 0 generic, 10 specific)\n-/\ndef k : Nat := 0\n" + "".join(
        "theorem d%02d_x : True := trivial\n" % i for i in range(1, 11))
    tex = {"en": "".join("\\label{dir:%02d}" % i for i in range(1, 11))}
    ok = check(psv, lean, tex) == []
    bad = []
    bad.append(check(psv.replace("from_log", "invented", 1), lean, tex) != [])                   # unknown status
    bad.append(check("\n".join(psv.splitlines()[:-1]) + "\n", lean, tex) != [])                    # direction 10 missing
    bad.append(check(psv, lean + "theorem d11_y : True := trivial\n", tex) != [])                  # orphan theorem + count
    bad.append(check(psv, lean.replace("theorem d03_x", "theorem d03_z"), tex) != [])              # unknown theorem named
    bad.append(check(psv, lean, {"en": tex["en"].replace("dir:05", "dir:55")}) != [])              # label missing
    bad.append(check(psv.replace("a" * 64, "zz", 1), lean, tex) != [])                             # bad hash
    print("DIRECTIONS_SELFTEST:", "PASS" if ok and all(bad) else "FAIL", f"(clean ok={ok}, mutations caught {sum(bad)}/{len(bad)})")
    return 0 if ok and all(bad) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    r = Path(a.repo)
    paths = {
        "psv": r / "paper/data/directions_evidence.psv",
        "lean": r / "lean/OrganonBio/DirectionEvidence.lean",
        "en": r / "paper/en/sections/05b_nulls_counterexamples_directions.tex",
        "fr": r / "paper/fr/sections/05b_nuls_contre_exemples_directions.tex",
    }
    for k, p in paths.items():
        if not p.is_file():
            print(f"DIRECTIONS_CHECK: FAIL missing {p}")
            return 1
    errs = check(paths["psv"].read_text(encoding="utf-8"), paths["lean"].read_text(encoding="utf-8"),
                 {k: paths[k].read_text(encoding="utf-8") for k in ("en", "fr")})
    for e in errs:
        print("  -", e)
    print("DIRECTIONS_CHECK:", "PASS" if not errs else f"FAIL ({len(errs)})")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
