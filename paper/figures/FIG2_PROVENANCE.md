# Figure 2 — data provenance

Figure 2 is drawn by `make_fig2.py` (matplotlib only) from the two CSV files in this folder, so every plotted value is a
line of text a reader can check. Source: `xaviercallens/SocrateAI-Scientific-Oncology-Epigenetics`,
`origin/main` at `d6d3688`. Written by a language model (Claude) on 2026-12-05; not human-checked.

## `fig2_rounds.csv` (panel A)

| column | how it was obtained |
|---|---|
| `round`, `rev_id` | row order of `program/REVIEW-ROUNDS.psv` (19 rows); `REV-NN` in this repository is the row number |
| `packages_merged` | column `merged` of the same file |
| `numbered_instructions` | number of instruction identifiers `NN-k` (with `NN` = the round number) that are *defined* in bold or as a heading in `results/review-feedback/FEEDBACK-<rev_id>.md`. Rounds 1–4 have no feedback file (`nan`). One identifier, `15-6`, is cited in round 15's file but never defined, and is not counted |
| `defect_reappeared` | `1` if a defect already written in `program/WRITER-INSTRUCTIONS.md` reappeared in a package merged that round, `0` if none did, `nan` if no package was merged. Round 15's file is headed *"no defect reappeared"* and is the first such round, so rounds 5–13 with merged packages are `1`; round 17 is `1` (defect 12 returned in D125); rounds 18 and 19 are `0` |

## `fig2_lean.csv` (panel B)

| column | how it was obtained |
|---|---|
| `modules_through`, `cumulative_theorems` | sums over `lean/MODULE_REGISTRY.psv` of modules whose `origin_package` is at or before the package named |
| `reviewer_confirmed_duplicates` | theorems of that package's new module that the reviewer confirmed as restatements of merged theorems: D89 `11/20`, D97 `2/20` (both in `program/WRITER-INSTRUCTIONS.md`), D105 `4` ("8 independent and 4 duplicated", same file). Later packages were not counted by the reviewer (`nan`); their writers report `0`, and the reviewer judged one D133 pair to be corollary-level (instruction `19-1`) |
| `v4341_compile` | `1` if the module was compiled by the reviewer on the pinned `leanprover/lean4:v4.34.1` with `20/20` theorems on exactly `[propext, Classical.choice, Quot.sound]`. D117 (between D113 and D121) **fails** on this toolchain at line 174 and is not plotted |
