#!/usr/bin/env bash
# Organon Biosymbolicum — 3-Stage Staged Peer Review Runner (Claude Code Opus)
#
# Executes three independent, zero-persistence read-only peer-review passes
# (`--no-session-persistence --allowedTools ...`) writing structured reports
# into `reviews/opus_stage{1,2,3}.md` and enforcing fail-fast `STAGE_VERDICT: PASS`
# gates between stages (matching `protocol/REVIEW_LOOP_SCHEMA.md`).
#
# Prerequisites:
#   - Claude Code CLI (`claude`) installed and authenticated (`claude /login`)
#   - Run from anywhere inside or outside the repository; resolves root cleanly.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REVIEWS_DIR="${REPO_ROOT}/reviews"
mkdir -p "${REVIEWS_DIR}"

if ! command -v claude >/dev/null 2>&1; then
  echo "ERROR: 'claude' CLI not found in PATH. Install Claude Code and run 'claude /login'." >&2
  exit 1
fi

cd "${REPO_ROOT}"

# Only the repository's own checks may run; `python3 *` would let the reviewer execute arbitrary code.
ALLOWED_READONLY_TOOLS="Read,Grep,Glob,Bash(sha256sum *),Bash(bash -n *),Bash(python3 -B -P scripts/organon_verify.py --check-repo*),Bash(python3 -B -P scripts/organon_verify.py --selftest),Bash(python3 -B -P orgabench/invariants.py --selftest),Bash(python3 -B -P orgacell/spatial_pipeline_spec.py --selftest),Bash(python3 -B -P lean/scripts/lean_similarity_audit.py --selftest),Bash(python3 -B -P .agents/skills/organon-ci-eval-harness/scripts/organon_ci.py *)"

run_stage() {
  local stage_num="$1"
  local stage_name="$2"
  local out_file="$3"
  local prompt="$4"

  echo "[Stage ${stage_num}/3] Running ${stage_name}..."
  claude -p --model opus --no-session-persistence --allowedTools "${ALLOWED_READONLY_TOOLS}" "${prompt}" \
    > "${out_file}"
  echo "  -> Wrote ${out_file}"

  if grep -Eq "^STAGE_VERDICT:[[:space:]]*PASS[[:space:]]*$" "${out_file}"; then
    echo "  -> Stage ${stage_num} verdict: PASS"
    return 0
  else
    echo "ERROR: Stage ${stage_num} (${stage_name}) did NOT emit 'STAGE_VERDICT: PASS'. Inspect ${out_file} and fix all findings before proceeding." >&2
    return 1
  fi
}

echo "=== Organon Biosymbolicum 3-Stage Staged Peer Review (Opus) ==="
echo "Repository root: ${REPO_ROOT}"
echo "Output directory: ${REVIEWS_DIR}"

# ---------------------------------------------------------------------------
# Stage 1: Epistemic, Statistical & Methodological Audit
# ---------------------------------------------------------------------------
STAGE1_PROMPT=$(cat <<'EOF'
You are Stage 1 of the Organon Biosymbolicum 3-Stage Staged Peer Review Protocol (Epistemic, Statistical & Methodological Auditor).
Audit the repository files in `protocol/`, `orgabench/`, `orgacell/`, `README.md`, `CONTRIBUTING.md`, `GOVERNANCE_AND_POLICY.md`, and `paper/{en,fr}/sections/05_*.tex`.

Verify rigorously:
1. Anti-leakage invariants (`features_only_within_sample_z`, `assert_lodo_lopo_disjoint`, warm-start POT FGW envelope guard).
2. Honest statistical reporting rules: strongest comparator first (18-1), coverage beside width (18-2), over-coverage > +0.04 disclosure (19-2), mean beside win count when they disagree (19-3), effective sample size in headlines (18-3), title-level data gap disclosure (19-4).
3. Defect taxonomy consistency: for every count the documents state (packages, rounds, defects, intercepted
   criticals), find the committed file that supports it. Report any count that no committed file supports.
4. Strict non-clinical research-only boundary and scientific modesty on biological demonstrations.

Do not read `reviews/`: earlier reports must not anchor this one. You are a language model reviewing work
produced by language models; say so in the report header, and do not call the review independent or human.

Emit a blunt Markdown report structured as:
- `## [CRITICAL] Findings` (with exact file & line evidence)
- `## [MINOR] Findings`
- `## [CLEAN] Verified Checks`
- Final line: `STAGE_VERDICT: PASS` or `STAGE_VERDICT: REVISE`
EOF
)
run_stage 1 "Epistemic, Statistical & Methodological Audit" "${REVIEWS_DIR}/opus_stage1.md" "${STAGE1_PROMPT}"

# ---------------------------------------------------------------------------
# Stage 2: Lean 4 Formalization, Executable Code, Skills & Reproducibility Audit
# ---------------------------------------------------------------------------
STAGE2_PROMPT=$(cat <<'EOF'
You are Stage 2 of the Organon Biosymbolicum 3-Stage Staged Peer Review Protocol (Lean 4, Executable Code, Skills & Reproducibility Auditor).
Audit `lean/`, `orgabench/`, `orgacell/`, `.agents/`, `agents/`, `scripts/`, and `.github/workflows/organon-ci.yml`.

Execute read-only verification commands (`python3 -B -P scripts/organon_verify.py --check-repo`, `--selftest` on all executable scripts, and `organon_ci.py --repo . --run-evals`) and verify rigorously:
1. `lean/OrganonBio/FiniteWeightedConformalShift.lean` and `lean/OrganonBio/FiniteEdgeRestrictionEnergy.lean`: Rule 17-1/18-4 naming honesty, targeted Mathlib4 imports (no monolithic `import Mathlib`), zero `sorry`/`sorryAx`/`admit`/`axiom`/`norm_num`/`private`/`single_le_sum` even in docstrings, exact SHA-256 parity with `lean/ORGANONBIO_CHECKSUMS.psv`, and honest `v4.34.1`/`v4.36.0` disclosure.
2. `lean/MODULE_REGISTRY.psv`: count the modules and sum the theorem and definition columns yourself; report
   the numbers you find and every place in README.md or paper/ that states a different number. Check SHA-256
   format and `lean/scripts/lean_similarity_audit.py`.
3. `orgabench/invariants.py` and `orgacell/spatial_pipeline_spec.py`: exact Spearman cohort permutation floor (`p_two_sided >= attainable_floor_two_sided`), finite-value validation, square-matrix & index guards.
4. `.agents/skills/`, `.agents/skills.json`, `scripts/organon_verify.py`, and `.github/workflows/organon-ci.yml`: strict portability, zero host paths, zero secrets, deterministic execution (`PYTHONHASHSEED=0`), zero false bypasses.

Do not read `reviews/`: earlier reports must not anchor this one. You are a language model reviewing work
produced by language models; say so in the report header, and do not call the review independent or human.

Emit a blunt Markdown report structured as:
- `## [CRITICAL] Findings` (with exact file & line evidence)
- `## [MINOR] Findings`
- `## [CLEAN] Verified Checks`
- Final line: `STAGE_VERDICT: PASS` or `STAGE_VERDICT: REVISE`
EOF
)
run_stage 2 "Lean 4 Formalization, Executable Code, Skills & Reproducibility Audit" "${REVIEWS_DIR}/opus_stage2.md" "${STAGE2_PROMPT}"

# ---------------------------------------------------------------------------
# Stage 3: Bilingual Publication Gate (English & French Whitepapers)
# ---------------------------------------------------------------------------
STAGE3_PROMPT=$(cat <<'EOF'
You are Stage 3 of the Organon Biosymbolicum 3-Stage Staged Peer Review Protocol (Bilingual Publication Gate).
Audit `paper/en/`, `paper/fr/`, `paper/figures/`, and `CITATION.cff` against `protocol/`, `orgabench/`, `orgacell/`, and `lean/`.

Verify rigorously:
1. Numerical parity: list every number stated in `paper/en/` and check that `paper/fr/` states the same one,
   then check each against the file in this repository that should support it (registry, CSV, protocol).
   Do not assume any number is correct because it is repeated.
2. Every `\input{sections/...}` and `\includegraphics{...}` target exists and aligns across both languages.
3. Method-first framing, strict modesty on biological demonstrations, zero clinical/dosing claims, zero host paths or personal emails.
4. Publication-grade academic clarity and visual layout parity in both English and French PDFs.

Do not read `reviews/`: earlier reports must not anchor this one. You are a language model reviewing work
produced by language models; say so in the report header, and do not call the review independent or human.

Emit a blunt Markdown report structured as:
- `## [CRITICAL] Findings` (with exact file & line evidence)
- `## [MINOR] Findings`
- `## [CLEAN] Verified Checks`
- Final line: `STAGE_VERDICT: PASS` or `STAGE_VERDICT: REVISE`
EOF
)
run_stage 3 "Bilingual Publication Gate (EN & FR Whitepapers)" "${REVIEWS_DIR}/opus_stage3.md" "${STAGE3_PROMPT}"

echo "=== All 3 Opus Peer Review Stages PASSED ==="
ls -lh "${REVIEWS_DIR}"/opus_stage*.md
