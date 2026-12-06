"""Organon Scholia: check the human-readable records attached to Lean 4 theorems and emit a theorem graph.

A scholion is one JSON line in lean/scholia/SCHOLIA.jsonl. It does not change the Lean source, so the
published checksums stay valid. This script checks that every record points at a theorem that exists, that
the file hash it quotes is the published one, and that every `depends_on` is a name the theorem's proof
actually mentions. It then writes lean/scholia/leangraph.json (nodes and edges, LeanGraph-style keys).

The edges are TEXTUAL: a theorem name found in another theorem's proof text of the same module. They are
not read from the Lean kernel. The record says so in `edge_derivation`.

Usage:
  python3 -B -P lean/scripts/scholia_check.py --selftest
  python3 -B -P lean/scripts/scholia_check.py --repo .          # check, and rewrite leangraph.json
  python3 -B -P lean/scripts/scholia_check.py --repo . --check  # check only; fail if leangraph.json is stale
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

REQUIRED = ["id", "lean_name", "module_file", "module_sha256", "statement_plain", "narrative", "formalises",
            "does_not_say", "proved_by", "certification", "references", "example", "depends_on", "tier"]
CERT_KEYS = ["toolchain", "compiled_by", "date", "axioms", "human_check"]
DECL = re.compile(r"^(?:theorem|lemma)\s+([A-Za-z0-9_']+)", re.MULTILINE)


def parse_module(text):
    """Return {theorem_name: proof_text} for the top-level theorems and lemmas of one Lean file."""
    text = re.sub(r"/-.*?-/", "", text, flags=re.DOTALL)      # drop doc and block comments
    text = re.sub(r"--[^\n]*", "", text)                      # drop line comments
    hits = list(DECL.finditer(text))
    out = {}
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        out[m.group(1)] = text[m.end():end]
    return out


def textual_edges(decls):
    """(user, used) pairs: `used` is a theorem of the module whose name appears in the text of `user`."""
    names = sorted(decls)
    edges = []
    for user in names:
        for used in names:
            if used != user and re.search(r"(?<![A-Za-z0-9_'])" + re.escape(used) + r"(?![A-Za-z0-9_'])",
                                          decls[user]):
                edges.append((user, used))
    return edges


def check_records(records, modules, hashes):
    """modules: {module_file: {name: proof_text}}; hashes: {module_file: sha256}. Returns a list of errors."""
    errors, seen = [], set()
    for n, r in enumerate(records, 1):
        tag = r.get("id", f"line {n}")
        missing = [k for k in REQUIRED if k not in r or r[k] in ("", None)]
        if missing:
            errors.append(f"{tag}: missing or empty fields {missing}")
            continue
        if r["id"] in seen:
            errors.append(f"{tag}: duplicate id")
        seen.add(r["id"])
        mod = r["module_file"]
        if mod not in modules:
            errors.append(f"{tag}: unknown module_file {mod}")
            continue
        if r["lean_name"] not in modules[mod]:
            errors.append(f"{tag}: theorem {r['lean_name']} not found in {mod}")
            continue
        if r["module_sha256"] != hashes[mod]:
            errors.append(f"{tag}: module_sha256 does not match the file")
        missing_c = [k for k in CERT_KEYS if not r["certification"].get(k)]
        if missing_c:
            errors.append(f"{tag}: certification lacks {missing_c}")
        if not isinstance(r["references"], list) or not r["references"]:
            errors.append(f"{tag}: at least one reference is required")
        derived = {b for a, b in textual_edges(modules[mod]) if a == r["lean_name"]}
        for dep in r["depends_on"]:
            if dep not in derived:
                errors.append(f"{tag}: depends_on {dep} is not mentioned in the proof text")
        for dep in sorted(derived - set(r["depends_on"])):
            errors.append(f"{tag}: proof mentions {dep} but depends_on omits it")
    return errors


def build_graph(records, modules):
    by_name = {(r["module_file"], r["lean_name"]): r for r in records}
    nodes, edges = [], []
    for mod in sorted(modules):
        for name in sorted(modules[mod]):
            r = by_name.get((mod, name))
            nodes.append({"id": name, "module": mod, "decl_type": "theorem", "has_scholion": r is not None,
                          "scholion_id": r["id"] if r else None,
                          "statement_plain": r["statement_plain"] if r else None})
        for user, used in textual_edges(modules[mod]):
            edges.append({"source": user, "target": used, "kind": "proof"})
    return {"format": "Organon.Scholia.Graph.v1", "edge_derivation": "textual: theorem name found in proof text",
            "metrics": {"nodes": len(nodes), "edges": len(edges),
                        "nodes_with_scholion": sum(1 for x in nodes if x["has_scholion"])},
            "nodes": nodes, "edges": edges}


def load(repo):
    lean = repo / "lean"
    modules, hashes = {}, {}
    for f in sorted((lean / "OrganonBio").glob("*.lean")):
        rel = f"OrganonBio/{f.name}"
        raw = f.read_bytes()
        modules[rel] = parse_module(raw.decode("utf-8"))
        hashes[rel] = hashlib.sha256(raw).hexdigest()
    lines = (lean / "scholia" / "SCHOLIA.jsonl").read_text(encoding="utf-8").splitlines()
    records = [json.loads(x) for x in lines if x.strip()]
    return records, modules, hashes


def selftest():
    src = ("theorem a_base (x : Nat) : x = x := rfl\n\n"
           "theorem b_uses (x : Nat) : x = x := by\n  exact a_base x\n\n"
           "theorem a_base_long (x : Nat) : x = x := rfl\n")
    src += "/-- mentions b_uses in a comment only -/\ntheorem c_alone (x : Nat) : x = x := rfl  -- b_uses\n"
    mods = {"M.lean": parse_module(src)}
    assert sorted(mods["M.lean"]) == ["a_base", "a_base_long", "b_uses", "c_alone"]
    assert textual_edges(mods["M.lean"]) == [("b_uses", "a_base")]   # no hit on a longer name or a comment
    good = {k: "x" for k in REQUIRED}
    good.update(id="S1", lean_name="b_uses", module_file="M.lean", module_sha256="h", references=["r"],
                depends_on=["a_base"], certification={k: "x" for k in CERT_KEYS})
    h = {"M.lean": "h"}
    assert check_records([good], mods, h) == []
    assert check_records([dict(good, lean_name="nope")], mods, h)            # theorem that does not exist
    assert check_records([dict(good, module_sha256="other")], mods, h)       # stale hash
    assert check_records([dict(good, depends_on=[])], mods, h)               # dependency left out
    assert check_records([dict(good, depends_on=["a_base", "a_base_long"])], mods, h)   # dependency invented
    assert check_records([dict(good, references=[])], mods, h)               # no reference
    g = build_graph([good], mods)
    assert g["metrics"] == {"nodes": 4, "edges": 1, "nodes_with_scholion": 1}
    print("SCHOLIA_SELFTEST: PASS (8/8 checks verified)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--check", action="store_true", help="do not write; fail if leangraph.json is stale")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    records, modules, hashes = load(a.repo.resolve())
    errors = check_records(records, modules, hashes)
    out = a.repo / "lean" / "scholia" / "leangraph.json"
    text = json.dumps(build_graph(records, modules), indent=1, ensure_ascii=False) + "\n"
    if a.check:
        if not out.is_file() or out.read_text(encoding="utf-8") != text:
            errors.append("lean/scholia/leangraph.json is missing or stale; run without --check")
    elif not errors:
        out.write_text(text, encoding="utf-8")
    for e in errors:
        print("ERROR", e)
    g = json.loads(text)["metrics"]
    print(f"SCHOLIA_CHECK: {'PASS' if not errors else 'FAIL'} ({len(records)} scholia; graph {g['nodes']} "
          f"theorems, {g['edges']} textual edges)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
