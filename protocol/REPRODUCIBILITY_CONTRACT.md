# Reproducibility Contract (Organon Biosymbolicum v1.0)

*Every empirical benchmark, spatial pipeline, and formalization package under Organon Biosymbolicum MUST satisfy all seven sections of this reproducibility contract.*

---

## 1. Deterministic Execution Environment

- **Hash & RNG Determinism:** All Python runs MUST execute with `PYTHONHASHSEED=0` and `-B -P` flags (`python3 -B -P ...`). Every stochastic routine (cross-validation splits, permutations, quantile estimators, optimal transport initializations) MUST receive an explicit, serialized integer seed.
- **Explicit Tie-Breaking (`D91`):** Never iterate over unordered Python `set`s or rely on hash ordering when computing modes, maxima, ranks, or top-`K` selections. Sort explicitly with a documented deterministic tie-breaking key (e.g., `(-score, item_id)`).
- **Predecessor Parity (`13-1`):** When extending an existing benchmark package, re-execute all shared predecessor arms under identical seeds/splits and verify `max_abs_delta == 0.000000` across every shared row.

---

## 2. Cryptographic Provenance (SHA-256)

- **Input & Artifact Hashes:** Record SHA-256 checksums for:
  1. Every local data artifact or downloaded public dataset file,
  2. Every embedded script or Lean 4 module source file (`verbatim_files_sha256`),
  3. All prior Lean 4 modules in a cumulative chain (`prior_N_merged_main_modules_byte_identical == true`, verified byte-for-byte against `origin/main`).
- **Reconstruction Disclosure (`15-5`):** Whenever a root file (such as a Lean 4 library root) imports `N` modules while only the new module is embedded in a package, state explicitly in one body sentence how a reader reconstructs the `N - 1` prior files from `origin/main` using the published SHA-256 manifest.

---

## 3. Paginated Public API Retrieval & Scope Disclosure (`13-24`, `15-3`)

Silent API truncation and omitted query scopes have historically caused multi-thousand-row discrepancies (`pageSize=50000` silently dropping `1,528` of `51,528` METABRIC rows; omitting `clinicalDataType=PATIENT` defaulting to `SAMPLE`). Every live API pull MUST:
1. **Explicitly paginate:** Loop `pageNumber = 0, 1, 2, ...` with a modest `pageSize` (e.g., `10000`) until an empty or short page is returned.
2. **Serialize pagination metadata:** Record `endpoint`, `query_params`, `pages_fetched`, `rows_fetched_total`, `truncated = False`, and retrieval UTC date in JSON.
3. **Echo scope parameters beside every row count in prose:** Always print `clinicalDataType=PATIENT` or `clinicalDataType=SAMPLE` (and `pageSize`) directly next to every clinical row count (e.g., `51,528 PATIENT rows` vs `27,868 SAMPLE rows`; `40,978 SAMPLE rows` and `5,506 PATIENT rows` on `ccle_broad_2019`).
4. **Documented Public Endpoints Only:** Use public, unauthenticated scientific APIs (e.g., cBioPortal REST API, GTEx Portal, Zenodo public records, NCBI GEO) with a descriptive `User-Agent`. Never bypass authentication, paywalls, or access controls.

---

## 4. Programmatic JSON-to-Prose Invariant (`09-12`, `13-17`)

Human-edited or hand-interpolated summaries silently drift from serialized results. Every pipeline MUST enforce:
```python
def build_facts_markdown(payload: dict) -> str:
    ...

# After writing payload to json_path and rendered prose to facts_path:
reloaded = json.loads(json_path.read_text(encoding="utf-8"))
assert build_facts_markdown(reloaded) == facts_path.read_text(encoding="utf-8")
```
- **No Unconditional Qualitative Strings:** Every verdict word or qualifier (`rejects`, `straddles zero`, `on attainable floor`, `underpowered_by_construction`, `near_marginal_uninformative`, `over-covers`, `under-covers`, `vacuous_by_construction`) MUST be computed by explicit conditional logic from numeric fields in `reloaded`.
- **Zero Unread Diagnostics (`12-9`, `13-21`):** Every diagnostic computed in JSON (`lambda_gc`, `F2_context_only`, `width_to_marginal_ratio`, `cal_floor_saturated_frac`, `kish_ess`, `excluded_items`, `exact_cohort_perm_p`, `worst_cell`) MUST be rendered into the primary `_facts.md` section, never buried silently in JSON.
- **Exact Cumulative Sums (`09-15`):** Recompute every cumulative total (modules, theorems, definitions, rows, spots) directly from the underlying verified manifest rather than copying historical table rows.

---

## 5. Artifact Hygiene & Zero Binary Policy (`16-5`)

- **Zero Binary Artifacts Under `results/`:** Never commit `.tar.gz`, `.zip`, `.pkl`, `.npy`, `.parquet`, `.png`, `.pdf`, or raw `.h5ad` binaries inside `results/`. All `results/` artifacts MUST be plain UTF-8 text (`.json`, `.psv`, `.md`). Automated checkers (`writer_selfcheck.py`, `organon_verify.py`) MUST detect binary payloads gracefully without throwing `UnicodeDecodeError`.
- **Constant-Column PSV Tables:** Every pipe-separated table (`.psv`) MUST have identical pipe counts across header and all data rows, with explicit `data_origin` and `model_identity` columns on benchmark tables (`09-3`) and explicit `SYNTHETIC / SIMULATED` tagging on every row of any synthetic benchmark (`D86`, `D90`).
- **Zero Host Paths, Secrets, or Personal Identifiers:** Committed files MUST contain zero local filesystem prefixes (user home directories, mount roots), zero personal emails, and zero API keys or tokens.

---

## 6. Retraction & Claim-Cleanup Discipline (`12-9`, `13-21`)

When a prior claim, assumption, or diagnostic is retracted or corrected:
1. Update every file where the claim appeared (`protocol/`, `results/`, docstrings, prose, and scripts).
2. Run a repository-wide **Retraction Grep Check** (`git grep -n "<retracted_token>"`) and verify that every remaining occurrence is strictly inside an explicit retraction notice or historical audit record.
3. Quote prior statements verbatim or mark elisions explicitly with `[...]`.

---

## 7. Host & Resource Evidence for Scheduled/GPU Runs (`16-3`, `17-2`)

Whenever a run uses a shared compute resource (such as a GPU host or scheduled execution window) that an independent reviewer cannot directly inspect, record the host's pre-run evidence in the run log *before* the first model call:
- `date -u` and system timezone,
- Complete `crontab -l` output (all scheduled co-tenant jobs, not only a subset),
- Shared lease import and status output (failing closed if the lease directory is unavailable or held).
