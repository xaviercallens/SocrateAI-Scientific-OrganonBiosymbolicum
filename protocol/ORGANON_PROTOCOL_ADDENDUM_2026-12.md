# Organon Biosymbolicum — Protocol Addendum, December 2026: frozen benches, three comparisons, and data capture for foundation-model experiments

*Status: proposed addendum to `ORGANON_PROTOCOL_v1.md` (2026-12-12). Written by a language model at the owner's request; not reviewed by a human. Strictly non-clinical research methodology. It adds rules; it removes none and changes no gate code.*

*Résumé en français : cet additif tire dix règles (neuf de trois semaines de tests enregistrés, une sur la simulation dynamique) d'un modèle de fondation en biologie (prédiction de l'effet d'une perturbation génétique), sur une carte graphique modeste. Les gains mesurés sont petits ou nuls; les règles, elles, se transposent à tout domaine où l'on évalue un modèle génératif contre des mesures. Idée centrale : un test enregistré, même perdu, devient une case d'un banc d'essai figé que l'on rejoue sur chaque nouveau modèle.*

---

## 1. Why an addendum

Protocol v1.0 was forged on tabular and spatial packages evaluated by independent recomputation. Since then the same loop was run on a different object: **a generative foundation model queried on a single small GPU, one row at a time, for hours**, then scored against measured perturbation effects. That setting exposed failure modes v1.0 does not name. Each rule below is tied to a defect that actually occurred; none is a matter of taste.

Evidence base (aggregated, from the oncology programme that hosts these runs; values are that programme's registered outputs, not re-audited here, tier `[E1]`): five registered or pre-specified evaluations of one blend rule across four cell contexts, with gains between −0.009 and +0.009 in mean per-item Pearson correlation; two contexts failed, one of them indistinguishable from chance. **Method first, modesty on results: nothing in this addendum depends on those gains being positive.**

## 2. The rules

### A1. A registered test is a frozen bench slot
A registration fixes, by SHA-256: the data files, the split, the scoring script, the decision rule and the run command. Once run, the slot is **replayable unchanged on any later model**. Keep a registry with one line per slot and one column per model version. A lost test is then not a dead end but the first point of a progress curve, and "the next model is better" becomes a measurement rather than a belief.
*Defect that motivated it:* results obtained with model-specific scripts could not be compared across runs without rewriting the analysis.

### A2. Three comparisons, always the same three
Every model-versus-measurement result is reported against:
1. **matched chance** — the same statistic after shuffling the assignment between predictions and items (report the share of the gain the null reproduces; flag at 50 %);
2. **the wrong object** — the model's prediction for *another* item, to separate item-specific knowledge from a generic effect;
3. **a no-model baseline built from the same inputs** — for a text-conditioned model, a bag-of-n-grams of the same text.
A result missing any of the three is not interpretable. `scripts/similarity_probe.py` implements the three for representation-level questions and ships a self-test (planted structure passes, noise fails).
*Defect avoided:* a dry run of a representation probe (random stand-in representations, real measurements) showed that a text-only baseline already reached a correlation of 0.09. A pass rule written against chance alone would have credited a model with knowledge that sits in the words of its prompt.

### A3. "Unseen by us" is not "unseen by the model"
For each evaluation set record: public deposit date, the model's release date, and whether the set is named among the model's declared training or fine-tuning data. Report results in two groups (probably seen / not named) and never pool them silently.
*Defect:* the positive results all came from cell lines the model had probably seen; the two contexts not named in its training data failed.

### A4. Power before the GPU hours
State, before the run, the smallest gain the design can detect (from the per-item standard deviation of an earlier slot or a simulation). A test that cannot detect the gain it hopes for is not launched.
*Defect:* one 16-hour run was sized by habit (150 items) rather than by a stated detectable effect.

### A5. One run, one analysis, and a launcher that enforces it
The run script refuses to start unless the pinned hashes match; rows are checkpointed with a fingerprint of code, data, prompt and seed; a resume after a machine restart replays nothing and changes nothing; the output folder is not opened before the single analysis; a memory-floor breach stops the run **without** resume. If the analysis code needs a fix after launch, the fix is an amendment with a new hash, and the earlier output stays unread.
*Defects:* two spot-instance restarts mid-run; one non-terminating loop caused by a constant column (diagnosed without reading any outcome, fixed by amendment, re-run once).

### A6. Validation-gated use of a weak prior
When a model is used as a prior blended with an observed reference, its weight is chosen on a validation half and **may be zero**. Report the held-out gain. This is the honest form of "weak knowledge is better than none": the rule cannot do harm where the model does not help.
*Evidence (exploratory, not registered):* on two contexts the gated weight differed (about 0.1 versus 0.3 to 0.5); a weight tuned on one context was slightly harmful on the other.

### A7. The null of the tested statistic, by default
For any result on a selected panel (genes, features, regions), draw matched random panels and compute **the very statistic under test** on them. A null on a neighbouring quantity does not substitute.
*Defect:* a replicated graph statistic was first read without noticing that, in one cohort, the selected panel was not distinguishable from frequency-matched random panels on a related quantity (p = 0.18).

### A8. Search the result file before writing "not computed"
Before stating that a quantity was not run, search the serialized result for it. (Extends v1.0's rule that prose is derived from JSON.)
*Defect:* a facts file said a random-panel null "was not run"; it was in the same result file. Corrected in writing the same day.

### A9. Capture more than the verdict
Per run, keep: prompts and seeds, raw generations, per-item scores, the control inputs, and — at negligible extra cost — the model's **internal representations** for the evaluated items. Record one schema line per run: test id, code hash, data hashes, model id and version, numeric precision, date, result, the three comparisons of A2. Publish derived files, scripts, protocols and results; never third-party raw matrices or personal data.
*Reason:* the cost of a run is paid once; what is kept decides what later methods (latent-space search, embedding retrieval, re-scoring) can do without paying it again.

### A10. A dynamic simulation carries run-time checks backed by proved statements (added 2026-12-12)
Before a numerical solver is trusted on a model, prove in Lean the statements that any correct trajectory must satisfy — sign conditions on the boundary of the state domain, bounds on the velocity, exact steady states, parameter ranges where the steady state is unique — and make the simulation program test them at every output time. A failed check names a solver or transcription error; it is never reported as a property of the model. State what the proofs do not cover (for instance that boundary sign conditions imply invariance of the domain under the flow, which is a theorem taken from the literature unless proved).
*First use:* a two-variable epigenetic switch integrated with a Rust port of CVODE; four checks backed by Lean statements passed, and the number of end states across a parameter sweep agreed with an exact-arithmetic record.
*Defect:* the same program stopped on a solver error-test failure at relative tolerances of 1e-8 and tighter; only 1e-6 completed among the settings tried. A simulation layer therefore reports the tolerances that failed as well as the one that ran.
*Diagnosis, same day:* the failure came from the output mode, which in that solver version shortens the step to land on every output time instead of stepping past it and interpolating; with 200 output times the step size collapsed. With interpolated output the same problem completes at 1e-10 in about ten times fewer steps and ends within 1e-13 of the two proved steady states. The solver itself was not changed.

## 3. What this addendum does not claim
- No rule here was itself tested by a registered experiment; they are lessons from defects, tier `[E0]` as methodology.
- The evidence base is one model family on one modest GPU, in one programme. Transfer to other domains is the hypothesis this addendum invites others to test.
- Adoption as protocol v1.1 is an owner decision (governance §2).

## 4. Proposed next steps (none done)
1. A machine-readable bench registry (`orgabench/` track) with the slot schema of A1 and A9.
2. An `organon_verify.py` check that a result file carries the three comparisons of A2 (gate code: owner-gated).
3. A domain-neutral launcher template implementing A5.
