# Experimental Protocol: Proof-Carrying External Vowel-Sandhi Splitting

**Protocol version:** 0.9 (amendments of 2026-10-23/24: right-word holdout, section 9.5; silver-data rules and ranker settings, sections 11.1 and 11.2; pretraining plan, section 11.3. Amendment of 2026-10-30: SLP1 as the internal transliteration, section 11.4. Amendments of 2026-11-14: RLCD transition plan, section 11.5; frozen stage 3 test settings, section 11.6; frozen sandhi pretraining test settings, section 11.7. Amendment 0.11 of 2026-12-09: data-efficiency curves and ablations on dev, section 11.8)
**Status:** Planned independent-corpus study; development smoke run separately frozen
**Primary task:** Rank rule-licensed analyses of one external vowel-sandhi boundary
**Compute target:** CPU or one modest consumer GPU

### Development Implementation, September 2026

The six-step engineering pipeline is runnable. It includes a 12-rule draft
review packet, non-executing DCS conversion and 200 proposed boundaries,
single-step inverse candidates, three grouped holdouts, CPU baselines and
a 128,769-parameter development ranker (exact count is recorded in the run
artifact; use that value if architecture settings change). The default smoke
architecture is two layers of width 64, not the larger proposed research model.

See [the measured report](../reports/development-v1/SUMMARY.md) and
[Quick Start](../QUICKSTART.md). These runs use generated nonce strings and
no informative context. They do not instantiate this document's planned
independent-corpus study, prove linguistic coverage, or establish improvement
over an unconstrained generator. Publication gates and the planned study
minimums below remain in force. Freeze reviewed data and rule revisions
separately before the actual study; do not reinterpret smoke results as gold data.
**Submission status:** Not ready for archival submission until every release gate passes

## 1. Objective

The first paper will test one narrow claim:

> A small contextual Transformer can rank candidate external vowel-sandhi
> splits while a typed symbolic layer enforces the encoded rule subset and
> emits an auditable proof trace.

This is not a Sanskrit language model, a translator, or a complete
implementation of the Aṣṭādhyāyī. The symbolic guarantee is also narrow:
every accepted output must be licensed by the encoded and tested rule
inventory. It does not guarantee complete Pāṇinian correctness, semantic
correctness, or agreement with every grammatical tradition.

## 2. Research Questions

**RQ1: Candidate coverage.** How often does the typed rule engine place the
gold split in its candidate set?

**RQ2: Ranking.** Does a tiny contextual Transformer rank the gold candidate
more accurately than symbolic-only and frequency-based baselines?

**RQ3: Lexical generalization.** Does the improvement remain when neither
lemma in a test pair appears in training? Phase 1 tests unseen right-hand
words only; see amendment 0.2 in section 9.5.

**RQ4: Data efficiency.** How does performance change with 250, 1,000, 5,000,
and all available training examples?

**RQ5: Auditability.** Are the emitted rule identifiers and traces accepted
by qualified reviewers for a stratified sample?

## 3. Pre-Registered Hypotheses

H1. Gold candidate recall must reach at least 95 percent before candidate
ranking results are interpreted. If it does not, the primary bottleneck is
the symbolic inventory or data alignment rather than the neural ranker.

H2. The constrained ranker will improve exact split accuracy over a
symbolic-only frequency ranker on both random and strict lexical holdouts.

H3. Every non-abstained constrained prediction will pass the executable
validity check for the encoded subset. Report this as subset compliance, not
as general grammatical correctness.

H4. Rule and context ablations will reduce strict-holdout performance,
showing whether gains come from the proposed interface rather than only from
surface memorization.

Hypotheses may be revised while the protocol is version 0.x. Freeze the
protocol, commit hash, and split seed before the first reported training run.

## 4. Formal Task

Each example contains a fused surface span x, optional left and right sentence
context c, and a gold analysis y consisting of two lexical items plus a rule
identifier.

The symbolic compiler produces:

    C_R(x, t) = {candidate analyses licensed by rules R and tags t}

The neural component assigns a score:

    s_theta(c, x, candidate, rule_features)

Inference returns the highest-scoring valid candidate when confidence exceeds
a threshold selected on development data. Otherwise it abstains. The output
includes the left form, right form, rule identifier, source sūtra identifiers,
matched boundary, and resulting surface form.

The experiment must report candidate recall separately from ranking accuracy.
A ranker cannot recover a gold analysis that the symbolic layer never
generated.

## 5. Rule Inventory

The target inventory is 25 operational external vowel-sandhi rules. An
operational rule is a tested boundary rewrite used by this system; it need not
map one-to-one to a single sūtra. One sūtra may support multiple operational
cases, and one operational case may depend on inherited context or more than
one sūtra.

Rules live in:

    data/rules/external_vowel_sandhi.jsonl

The machine-readable schema lives in:

    data/schemas/sandhi-rule.schema.json

The release gate requires all of the following:

- Exactly 25 unique EVS-NNN identifiers.
- Status expert_reviewed for every rule.
- A pinned source commit and resolved source license.
- Named author, named independent reviewer, and review date.
- At least two positive examples per rule.
- At least one counterexample or documented non-application per rule.
- Executable agreement between every positive example and its rewrite.
- Explicit precedence and optionality.
- No unknown fields accepted by the loader.

Structural validation during drafting:

    python3 scripts/validate_rules.py

Publication gate:

    python3 scripts/validate_rules.py --expected-count 25 --publication-ready

### 5.1 Broader All-Sandhi Source Inventory

The operational 25-rule pilot is grounded in a broader generated source
inventory at `data/sources/ashtadhyayi_sandhi_sutras.jsonl`. It selects the
union of source records assigned to Siddhānta Kaumudī chapters 3-7 or Laghu
Siddhānta Kaumudī chapters 2-3 at pinned commit
`51bff9fb38c6f571b4a2bc8499d97576f00ffcce`.

The result contains 148 source candidates: 108 source-labeled operative
candidates and 40 definitions, governing scopes, and interpretive support
records. Every record remains `source_candidate` with no computational rule
mapping. The source inventory therefore broadens coverage to all sandhi
families without weakening the publication gate: chapter membership is not
expert review, and sūtras do not map one-to-one to executable rules.

Reproduction, record schema, licensing status, and the expert screening
workflow are specified in `docs/ALL_SANDHI_DATASET.md`. A future all-sandhi
benchmark must version a reviewed mapping from these sources to operational
rules and report coverage separately for vowel, consonant, visarga,
nasal/anusvāra, non-application, and general-support families.

## 6. Example Data Contract

Each derived boundary example must be one JSON object with these fields:

| Field | Meaning |
| --- | --- |
| example_id | Stable identifier independent of split |
| source_record_id | Identifier in the source corpus |
| source_work_id | Work or document identifier when available |
| context_left | Text before the target surface span |
| surface | Observed fused boundary span |
| context_right | Text after the target surface span |
| left_form | Gold left member before external sandhi |
| right_form | Gold right member before external sandhi |
| left_lemma | Canonical lemma used for leakage control |
| right_lemma | Canonical lemma used for leakage control |
| rule_id | Operational EVS rule identifier |
| tags | Typed contextual conditions used by the rule |
| proof | Gold or reviewed symbolic trace |
| provenance | Source URL, version, extraction method, and annotator |
| annotation_status | automatic, self_checked, or expert_reviewed |

Example identifiers must be assigned before splitting. A source sentence must
not be split into multiple partitions.

## 7. Raw DCS Archive

The local archive audit currently observes:

- 441,735 unique pickle data records.
- Two ancillary Python files in the ZIP.
- 441,735 extracted pickle data records.
- No missing or duplicate record basenames.
- The sampled records use legacy protocol-0 pickles with a DCS object and
  fields such as sentence, lemmas, dcs_chunks, cng, and sent_id.

These counts establish local file integrity. The exact ZIP is additionally
matched to Zenodo record 803508 by filename, byte size, and MD5, with a local
SHA-256 in `datasets/dcs_source_manifest.json`. Zenodo identifies the record as
CC BY 4.0 and the manifest records the creators, DOI, citation, and attribution
conditions. These provenance facts do not establish annotation quality or
suitability for automatic boundary conversion.

Never directly call pickle.load on these records. The audit script inspects
pickle opcodes without constructing serialized Python objects:

    python3 scripts/audit_dcs_archive.py --sample 100

The archive contains sentence analyses, not a ready-made set of 441,735
external vowel-sandhi labels. A conversion stage must identify candidate
two-word boundaries, normalize the script, align forms and lemmas, attach an
EVS rule, preserve the source identifier, and reject ambiguous automatic
alignments for review.

## 8. Dataset Construction

### 8.1 Source Strata

Build two clearly labeled strata:

- **Attested:** boundaries extracted from a licensed corpus with stable source
  identifiers.
- **Controlled:** examples generated from lexemes partitioned before
  generation, then reviewed for rule application.

Never describe automatically generated material as attested. Never use
controlled test lexemes to generate training pairs.

### 8.2 Normalization

Choose one internal transliteration before annotation and freeze it. NFC
Unicode normalization and surrounding-whitespace removal are mandatory.
Case folding is forbidden unless the selected transliteration formally makes
it safe. Store original source text alongside normalized text.

The normalization version belongs in every dataset manifest. Changing
normalization invalidates all existing splits.

### 8.3 Deduplication

Deduplicate before splitting using all of these keys:

- Source record and target span.
- Normalized surface plus normalized left and right forms.
- Ordered normalized lemma pair plus rule identifier.
- Exact context hash.

Near-duplicate verses or repeated editions require a work-level or source-level
group identifier so variants cannot cross partitions.

### 8.4 Annotation

Automatic alignment may create draft labels. A publication test set must be
expert-reviewed or adjudicated. Reviewers must see the original context,
proposed split, rule trace, and source reference. Record disagreements rather
than silently overwriting them.

## 9. Evaluation Splits

Use all three primary splits. They answer different questions and must not be
collapsed into one number.

### 9.1 Random Source-Grouped Split

Assign source sentences or source groups, not individual boundaries, to
80/10/10 train/dev/test. This provides continuity with conventional
evaluation but can reward lexical memorization.

### 9.2 Exact Pair Holdout

Hash the ordered normalized pair:

    left_lemma || separator || right_lemma

All occurrences of a pair must remain in one partition. Individual lemmas may
still occur with other partners. This tests unseen combinations but not unseen
vocabulary.

### 9.3 Strict Lexical Holdout

This is the main answer to memorized word-pair inflation:

1. Normalize all left and right lemmas.
2. Hash each distinct lemma with a fixed seed.
3. Assign each lemma to exactly one of train, dev, or test.
4. Keep an example only when both lemmas have the same assignment.
5. Put cross-assignment examples in a mixed file; never silently discard them.
6. Assert that train, dev, and test lemma intersections are empty.
7. Report retained, mixed, and per-rule counts in a manifest.

Because an example has two endpoints, the implementation derives lemma bucket
proportions from the square roots of the requested example proportions. This
improves the expected 80/10/10 example balance under independent endpoints.
Real lexical graphs are not independent, so actual counts must be reported and
must never be hand-adjusted after seeing test outcomes.

`scripts/prepare_experiment.py` builds the split as `strict_lemma`. The
generated manifest includes the input SHA-256 digest, split seed, requested
ratios, lemma bucket ratios, record counts, rule counts, and lexical-overlap
assertions.

### 9.4 Source Holdout

When work identifiers are available, reserve entire works or editions as a
secondary robustness test. This detects leakage from repeated passages and
source-specific orthography. Do not substitute this for strict lexical
holdout; it tests a different failure mode.

### 9.5 Right-Word Holdout (Amendment 0.2)

Decided on 2026-10-23 after the split counts were inspected and before any
model was run on corpus data. One correction followed, also before any model
run: the right-word split uses plain example ratios rather than the two-endpoint
square-root ratios of section 9.3. A single-seed timing run of the baselines and
neural ranker was then made before this text was written. Its scores did not
change the split design.

The first corpus-derived dataset is silver data extracted from DCS by
`scripts/extract_dcs_boundaries.py`. Its left words are chunk-initial
indeclinables, the only left words whose inflected form equals the lemma.
They form a closed class: 211 lemmas cover 39,838 examples, and *ca* alone
opens about 17,000. Under section 9.3, 96 percent of examples became mixed and
the test set kept 36 examples, far below the 500-example minimum.

The amendment is staged:

1. **Phase 1.** RQ3 is tested on unseen right-hand words. Each lemma of the
   right-hand word, including compound members fused into its surface, is
   assigned to one partition with the plain 80/10/10 example ratios. Left
   indeclinables may occur in every partition. Examples are deduplicated to
   distinct analysis types (surface, left, right, tags), ignoring context, so
   frequent forms such as *caiva* are counted once. Source and identical-surface
   grouping are unchanged. Train, dev and test right-word lemma intersections
   must be empty.
2. **Phase 2.** Before the paper is final, extend the data to inflected left
   words using a morphological generator, so the section 9.3 both-lemma
   holdout becomes feasible. Phase 1 results must be reported as right-word
   holdout results, never as section 9.3 results.

The split is built by `prepare_experiment.py` as `strict_right_lemma`, next to
the unchanged section 9.3 split `strict_lemma`.

## 10. Candidate Generator

For each surface boundary, apply all type-compatible operational rules and
return all legal analyses. Resolve conflicts using explicit precedence, not
file order. Optional rules may create multiple candidates.

Each candidate carries a proof object:

- Operational rule identifier.
- Source sūtra identifiers.
- Input left and right forms.
- Matched suffix and prefix.
- Required and observed tags.
- Boundary rewrite.
- Reconstructed surface.

The candidate generator must reject any candidate whose forward application
does not reconstruct the observed surface. Candidate recall and candidate-set
size are reported before neural training.

## 11. Neural Ranker

Initial target configuration:

| Component | Value |
| --- | --- |
| Architecture | Encoder-only candidate scorer |
| Layers | 4 |
| Hidden width | 128 |
| Attention heads | 4 |
| Feed-forward width | 512 |
| Input unit | Character or byte, fixed before training |
| Context | Left and right sentence context |
| Candidate features | Forms, rule ID, tags, and trace features |
| Parameter target | Approximately one million; report exact count |

Serialize one candidate with explicit segment markers for context, observed
surface, proposed left and right forms, rule identifier, and tags. Score each
candidate independently, then normalize scores within that example's
candidate set.

Select architecture and optimization settings on development data only.
Record optimizer, learning rate, batch size, maximum length, early-stopping
rule, seed, epochs, parameter count, wall time, peak RAM, and peak VRAM.

### 11.1 Silver DCS Settings (Amendment 0.3)

Decided on 2026-10-23, on development data only, before the five-seed test run.

**Rules.** Six draft vowel rules were added (SDH-013 to SDH-018: vṛddhi
6.1.88, u + u 6.1.101, a + ṛ 6.1.87, and yaṇ 6.1.77 before vowels other than
a). They were chosen from the junction counts of all 39,838 silver examples,
including the test partition. This used observed surfaces only, never ranker
scores. Coverage rose from 68.1 to 99.97 percent of tokens, and dev candidate
recall from 0.847 to 0.999. Before this, a single-seed timing run with the
original 12 rules had reported test scores (section 9.5). Those scores are
superseded and are not results.

**Ranker.** The silver-data ranker adds a lexical feature head (`--lexical`).
It is a linear score added to the Transformer score. Its inputs are
training-split counts of the candidate's left word, right word and best
licensing rule, plus seen-in-training flags. On training rows, the row's own
occurrence is left out of the counts. Three-seed dev top-1 (best epoch):

| Ranker | Dev top-1 |
| --- | --- |
| Transformer alone | 0.766 |
| Feature head alone | 0.592 |
| Frequency with short-vowel tie-break | 0.800 |
| Transformer + feature head | 0.824 |

Dev accuracy peaks at epochs 2 to 4 and then declines. The test run fixes 3
epochs, width 64, 2 layers, mean pooling and maximum length 300.

**Outcome (2026-10-24).** On the right-word holdout test set the full model
scored 0.822 against 0.831 for the baseline, a paired difference of −0.002
(95% CI −0.013 to +0.009). See `reports/dcs-silver-v2/SUMMARY.md`. Any further
ranker change must be decided on dev and recorded here before the next test run.

### 11.2 External Lexicon and Final Silver Comparison (Amendment 0.4)

Decided on 2026-10-24 on development data only, after the section 11.1 test
run and before any test run with these settings.

**Lexicon.** Candidates are flagged as found or not found in the Vidyut 0.4.0
kosha after word-final sandhi is undone (`scripts/annotate_lexicon.py`). The
kosha is not derived from DCS. It contains CC BY-NC-SA 3.0 Monier-Williams
data and is used only as a local research dependency (`THIRD_PARTY_NOTICES.md`).

**Dev results** (right-word holdout, 988 examples; neural rows are three-seed means):

| Ranker | Dev top-1 |
| --- | --- |
| Frequency, short-vowel tie-break | 0.800 |
| Transformer + lexical head (section 11.1) | 0.817 (epoch 3) |
| Linear head features + kosha + short-vowel tie-break (`linear_features_short_vowel`) | 0.909 |
| Transformer + head with kosha and boundary-vowel features | 0.876 (epoch 3), 0.892 (best) |
| Residual: Transformer correction on the frozen linear model (`--residual`) | 0.906 (epoch 3), 0.910 (best) |

The residual model starts exactly at the linear model. Its dev accuracy falls
as training continues. The stopping rule, fixed before that run, was to stop
tuning unless it beat 0.909 by more than the seed spread (0.006). It did not.

**Test runs.** Fixed: 3 epochs with best epoch chosen on dev, width 64, 2
layers, mean pooling, maximum length 300, seeds 7, 11, 19, 23, 29.

1. All four splits, `--external-lexicon --boundary-vowel-feature`.
2. Right-word holdout, the same flags plus `--residual`.

The primary comparison is `linear_features_short_vowel` against both neural
variants on the right-word holdout, with paired bootstrap intervals
(`scripts/compare_paired.py`). All results are reported, including negative
ones. Further neural architectures are new hypotheses and need a new
amendment and a fresh evaluation set or an explicitly disclosed reuse of this
test set.

**Outcome (2026-10-24).** On the right-word holdout test set
`linear_features_short_vowel` scored 0.943 (0.946 tie-averaged). The
Transformer with the same features scored 0.897, a paired difference of
−0.046 (95% CI −0.059 to −0.034). The residual Transformer scored 0.943, a
paired difference of 0.000 (−0.005 to +0.005). See
`reports/dcs-silver-v3/SUMMARY.md`.

### 11.3 Self-Supervised Pretraining (Amendment 0.5)

Adopted on 2026-10-24, before any pretraining run. The plan is
`docs/PRETRAINING_PLAN.md`: its hypotheses H-P1 to H-P3, decontaminated
corpora P-A (main) and P-B (strict), objectives, comparisons, order of work
and stopping rules. All decisions are made on dev. Before the final test run,
the settings are frozen in a further amendment, and the fourth use of the
right-word holdout test set is disclosed.

### 11.4 SLP1 as the Internal Transliteration (Amendment 0.6)

Adopted on 2026-10-30, before any pretraining run. No test set was used.

**Decision.** Every internal representation is SLP1: rules, extracted
examples, splits, candidates, lexicon lookups, pretraining corpora and model
input. This includes the review data files, such as
`data/reviews/silver_sample.jsonl`. IAST is used only where people read or
type Sanskrit: the browser worksheets (converted when built), reviewer guides
and checklists, the rule review packet, reports and the paper. Answers that
reviewers export from a worksheet are IAST and are converted when checked and
merged. The one conversion pair is `src/panini/translit.py`.

- DCS_pick sentences are already SLP1 and the Vidyut kosha is keyed in SLP1;
  DCS_pick lemmas are IAST and are converted on extraction.
- Reviewed records typed in IAST are converted on ingest
  (`reviewed_from_iast`). The gold set is stored in SLP1. Because IAST *ai*
  and *au* can be a diphthong or two vowels, converted words containing them
  are flagged for a second look.
- The rule loader rejects rule strings that are not SLP1.

**Why.** SLP1 has one ASCII character per sound. Vowel length, the
distinction the hard cases turn on, becomes a one-byte difference (*a*/*A*)
for the byte-level model instead of one byte against two, and the text is
1.27 times shorter in bytes. IAST also hid a rule-matching error: a right word
beginning with the diphthong *ai* or *au* "starts with" *a*, so the i + a and
u + a yaṇ rules (SDH-005, SDH-006) matched 26 junctions such as
*hi + auṣadhī* → *hyauṣadhī*.

**Rule change.** 6.1.77 applies before any vowel, so *ai* and *au* were added
to the right-word vowels of SDH-017 and SDH-018. The 26 junctions now carry
those rules. The 12 uncovered junctions are unchanged.

**Split membership is unchanged.** Lemmas are hashed in their IAST spelling
(`split_key`), so every partition of all four holdouts keeps exactly the same
example IDs. The 200-item review sample, the overlap and the worksheets
rebuild byte for byte. About 0.04 percent of candidates disappear; they were
splits that existed only because of the IAST ambiguity. Candidate coverage is
unchanged.

**Dev reference** (right-word holdout, 988 examples; old code on IAST data
against new code on SLP1 data):

| Ranker | IAST top-1 / tie-averaged | SLP1 top-1 / tie-averaged |
| --- | --- | --- |
| Frequency, short-vowel tie-break | 0.773 / 0.800 | 0.773 / 0.800 |
| `linear_features_short_vowel` with the kosha | 0.903 / 0.909 | 0.903 / 0.909 |

The 0.909 reference of section 11.2 and `docs/PRETRAINING_PLAN.md` is the
tie-averaged figure, and it stands.

The Transformer with the kosha and boundary-vowel features (width 64, 2
layers, maximum length 300, 3 epochs, seeds 7, 11 and 19) scores a dev top-1
of 0.882 at epoch 3 under SLP1 (per seed 0.858, 0.902, 0.886), against 0.876
recorded under IAST in section 11.2. The difference is within the seed spread,
so the switch neither helps nor hurts the existing neural ranker measurably.
It still trails the linear model. Checkpoints trained before this amendment
read IAST bytes and are not comparable with later ones.

### 11.5 RLCD Transition Plan (Amendment 0.7)

Adopted on 2026-11-14. No test set was used. The plan is
`docs/RLCD_TRANSITION_PLAN.md`: its review findings (sections 1 to 3), staged
transition (section 4), decisions (section 5), English encoder choices
(section 6) and implementation languages (section 7).

**Term.** RLCD is reinforcement learning for calibrated decisions, after Jev
(Guo et al., arXiv:2609.29429, 2026), whose Choice, Score and Noul primitives
the schema follows. Jev's training is not published. This project's RLCD
training is its own design and is described in full wherever it is reported.
The paper claims only the RLCD parts that were actually run.

**Scope.** Sandhi splitting remains the paper's evidence. The project goal is
high accuracy with fewer parameters and less compute. Stages 2 to 4 (Vidyut
constraint layer and schema, Sanskrit-side analysis heads with RL fine-tuning,
an English or Indic interface) work towards it. They are not claims of this
study until each is pre-registered and run.

**Simulated material.** Files named `*_simulated.*` and
`scripts/simulate_calibration.py` are simulations, not results. They must
never be presented as observed.

**Stage 1, disclosure.** The stage 1 settings (plan section 4, "Stage 1
Pre-Registered Settings") were committed in 7d82b6b and run in adcdbda, the
same day and before this amendment formally adopted the plan. The settings
were not changed after the run. One summary, the mean raw confidence per
seed, was seen before the settings were written; the plan records this.

**Stage 1 result (dev).** `reports/rlcd-stage1/DEV_RESULTS.md`; figure
`reports/rlcd-stage1/calibration_figure.pdf`.
- The H-P2 ranker and the discriminator are calibrated without fitting
  (equal-mass ECE 0.013 to 0.029 and 0.001 to 0.003), and cross-fitted
  temperature scaling changes nothing.
- At τ = 0.95 on dev, 77 to 81 percent of items are accepted, with 0.991 to
  0.996 accuracy. These are the coverage and risk–coverage metrics of
  section 14.2.
- Routing to a three-seed ensemble gains at most 0.007, inside the intervals.
  It is reported as a negative finding.

**Test use.** τ and the routing cost are not frozen. Reporting either on the
right-word holdout test set needs a further amendment that freezes them and
discloses that use, as section 11.3 requires for the pretraining settings.

### 11.6 Frozen Settings for the RLCD Stage 3 Test Run (Amendment 0.8)

Adopted on 2026-11-14, before the stage 3 test part was read. The full text
is `docs/STAGE3_TEST_AMENDMENT.md`; the frozen values are in
`reports/rlcd-stage3/frozen_test_settings.json`.

**Scope.** The DCS stage 3 test part (192 chapters, 16,271 sentences, 25
texts), used for the first time. The right-word holdout sandhi test set is
not touched.

**What is frozen.**
- Checkpoints, by SHA-256: N1 and N2, seeds 7, 11, 19; N3, descriptive
  only.
- B2, by its code and data hashes.
- J4, fitted once on all dev words per N1 seed.
- The gate threshold τ, giving 90% coverage on dev.

**Confirmatory hypotheses.** Each holds only if every seed agrees and the
95% chapter-bootstrap interval of the mean paired difference excludes 0:
- **T-1.** N1 beats N2.
- **T-2.** N1 beats B2, pooled.
- **T-2b.** B2 beats N1 outside Kathāsaritsāgara; a negative dev finding
  tested for replication.
- **T-3.** The frozen J4 has lower NLL than the raw product.
- **T-4.** Test coverage at the frozen τ lies within [0.85, 0.95] for every
  seed.

All five are reported whatever the outcome.

**Procedure.** The test part is read exactly once, by a `--frozen` mode
that refuses to run on any hash mismatch and fits nothing on test. Nothing
is retrained or reselected afterwards.

**Result (2026-11-14, one run, commit 6367e00).**
`reports/rlcd-stage3/test/TEST_RESULTS.md`.
- **T-1 supported.** +0.061 [+0.058, +0.064].
- **T-2 not supported.** +0.018 [−0.005, +0.040].
- **T-2b not supported.** B2 is ahead by +0.037 [−0.018, +0.081]; the
  direction holds for every seed, but the test was underpowered.
- **T-3 supported.** −0.0038 [−0.0058, −0.0020].
- **T-4 supported.** Coverage 0.884 to 0.886.

The stage 3 test part is now used; any further use must be disclosed.

### 11.7 Frozen Settings for the Sandhi Pretraining Test Run (Amendment 0.9)

Adopted on 2026-11-14. This is the further amendment that section 11.3
requires, made before any pretraining condition was scored on the test set.
The full text is `docs/SANDHI_PRETRAINING_TEST_AMENDMENT.md`; the frozen
values are in `reports/pretraining-v1/frozen_test_settings.json`.

**Test set.** The right-word holdout test set, 821 examples. **This is its
fourth use**, disclosed as reuse. The reference arm's score (linear + kosha,
0.943) is already known; only the pretraining arms are new on test.

**What is frozen.**
- The P-A encoders, seeds 7, 11 and 19, and P-B seed 7 (descriptive), by
  SHA-256.
- The neural word score, with words scored alone.
- `linear_features_short_vowel`, seed 7, trained on the training split, in
  three arms: kosha (R-K), neural (R-N), and kosha + neural (R-KN).
- A raw-confidence gate at τ = 0.95.

**Not tested.** H-P3, which failed its dev stopping rule.

**Confirmatory hypotheses.** Intervals are 95%, from a source-group
bootstrap.
- **T-P1.** R-N is non-inferior to R-K: margin 0.010, for every seed and for
  the interval's lower bound.
- **T-P1s.** R-N beats R-K.
- **T-P2.** R-KN beats R-K.
- **T-P3.** R-KN coverage at τ lies within [0.71, 0.86] for every seed.

All four are reported whatever the outcome.

**Procedure.** One run, by a hash-checked frozen script merged first.
Nothing is retrained or retuned afterwards.

**Erratum (2026-11-23).** The split hashes as adopted were those of the
pre-SLP1 IAST files; the dev runs used the SLP1 files. The settings file now
records the SLP1 hashes, and no result on the SLP1 test file existed when
this was corrected. The 0.943 reference score was measured on the IAST file,
so the R-K score on the SLP1 file may differ slightly. Full text: section 7
of the amendment.

### 11.8 Data-Efficiency Curves and Ablations, Dev Only (Amendment 0.11)

Pre-registered on 2026-12-09, before any of its conditions was run. The full
text is `docs/DATA_EFFICIENCY_ABLATION_PLAN.md`, and the runner is
`scripts/run_data_efficiency.py`. Together they implement sections 13 and
15 for the current systems.

- **Scope.** Dev only (988 items), in the right-word holdout. The test set
  is spent (section 11.7) and is not read. Every result is descriptive. The
  gold set must replicate any claim.
- **Systems.** Frequency, R-K, R-N and R-KN with the size M encoders, and
  the tiny Transformer with the kosha features.
- **Data efficiency.** Training sizes 250, 1,000, 5,000 and all 9,066, five
  seeds. Each seed draws its own nested subsets.
- **Ablations.** No rule identifiers; randomised rule identifiers; no
  context (Transformer only); no training-count features (R-KN); and
  random-split training scored on the strict dev set. "No proof features" is
  the same as "no rule identifiers" in the current code. "No hard candidate
  constraint" needs baseline B3 and is deferred.
- **Expectations E1 to E6.** Stated in advance, with sign and interval rules.
  All are reported, whatever the outcome.

**Result (2026-12-09, one run of all 260 conditions, merge commit f7e6d73).**
`reports/data-efficiency-v1/DEV_RESULTS.md`. Dev only.
- **E1 met.** R-KN with 1,000 labels against R-K with all 9,066: +0.046
  [+0.026, +0.068]. With 250 labels, R-KN already reaches 0.942.
- **E2 not met.** The word score's gain is about 0.05 at every size.
- **E3 met.** The Transformer trails R-K at every size, from −0.423 (250)
  to −0.015 (9,066).
- **E4 not met.** Removing or randomising rule identifiers changes top-1
  by at most 0.002 for either ranker. H4 is not supported on dev.
- **E5 not met.** Without context, the Transformer gains +0.006.
- **E6 not met.** Random-split training raises R-K (+0.016), but lowers the
  Transformer at matched size (−0.013).
- **Largest ablation.** Removing the training-count features from R-KN costs
  0.042.

## 12. Baselines

Run at least these baselines under identical splits:

- **B0 majority rule:** most frequent training rule, with deterministic
  candidate tie-breaking.
- **B1 symbolic only:** candidate generator ranked by precedence and training
  frequency, without a neural model.
- **B2 n-gram ranker:** character and lemma-frequency features.
- **B3 tiny unconstrained Transformer:** matched parameter budget, directly
  predicts the split.
- **B4 constrained ranker without rule features:** candidate forms and context
  only.
- **P proposed:** constrained ranker with typed rule and trace features.

External systems such as Vidyut or TransLIST may be added only when inputs,
training data, and metrics can be aligned. Do not compare published scores
from different datasets as if they were head-to-head results.

## 13. Training Matrix

For each learned model run:

- Data sizes: 250, 1,000, 5,000, and all training examples.
- Splits: random source-grouped, pair holdout, and strict lexical holdout.
- Seeds: five fixed seeds.
- Hyperparameters: selected once on the corresponding development split.
- Test sets: untouched until configuration is frozen.

If compute is constrained, run all baselines and ablations on three seeds
first, then repeat the frozen final configuration on five seeds.

## 14. Metrics

### 14.1 Symbolic Layer

- Gold candidate recall.
- Mean and percentile candidate-set size.
- Forward reconstruction pass rate.
- Rule coverage and examples per rule.
- Failure reasons for missing gold candidates.

### 14.2 End-to-End

- Exact pair match.
- Exact rule-and-pair match.
- Top-3 candidate recall.
- Macro exact match across rules.
- Micro exact match across examples.
- Subset-compliance rate.
- Coverage at the selected abstention threshold.
- Risk-coverage curve.

### 14.3 Efficiency

- Exact trainable and total parameter counts.
- CPU and GPU training wall time.
- Peak RAM and VRAM.
- Median and p95 inference latency.
- Serialized checkpoint size.

Never report only accuracy. A system that omits difficult cases can appear
accurate; coverage and abstention must accompany it.

## 15. Ablations

Run these ablations on the frozen configuration:

- Remove sentence context.
- Remove rule identifiers and typed tags.
- Remove trace features.
- Replace hard candidate restriction with unconstrained output.
- Randomize rule identifiers while preserving candidate forms.
- Train on random split and evaluate on strict lexical test.

The last two checks help identify label leakage and lexical memorization.

## 16. Statistical Analysis

Report mean and standard deviation across seeds. Use paired bootstrap
confidence intervals over test examples for differences in exact match.
Because rules vary in frequency, report both macro and micro scores.

Do not tune thresholds on test data. Freeze the development-selected
abstention threshold and include it in the run manifest.

## 17. Expert Evaluation

Target a blinded, stratified sample of at least 200 system outputs:

- At least eight examples from each of the 25 rules when available.
- A mix of correct, incorrect, and abstained cases.
- Both random and strict lexical holdouts.
- Two qualified reviewers when feasible.

Ask reviewers separately whether the split is acceptable, the cited rule is
applicable, and the trace is sufficient. Report raw agreement and Cohen's
kappa when two reviewers are available. Preserve reviewer comments as an
error-analysis artifact.

## 18. Test Ladder

### Gate A: Code

    python3 -m pytest tests -q

All tests must pass from a clean checkout.

### Gate B: Rules

    python3 scripts/validate_rules.py --expected-count 25 --publication-ready

No draft rule can enter a reported experiment.

### Gate C: Corpus

    python3 scripts/audit_dcs_archive.py --sample 1000
    python3 scripts/build_sandhi_sutra_corpus.py \
      --source-dir vendor/ashtadhyayi-data

The DCS source manifest must contain no placeholders and the audit must report
zero identity problems. The rebuilt all-sandhi artifact must match its
committed SHA-256, preserve 148/108/40 counts, and keep every generated record
at `source_candidate`. No modern grammar annotation may enter a released
artifact until its rights are authoritatively confirmed.

### Gate D: Splits

- Zero exact duplicates across train/dev/test.
- Zero source-group overlap for the random split.
- Zero exact pair overlap for the pair holdout.
- Zero normalized lemma overlap for the strict holdout.
- Per-rule test coverage reported.

### Gate E: Symbolic Coverage

Gold candidate recall at least 95 percent overall. Any rule below 90 percent
must be repaired or excluded with a predeclared rationale.

### Gate F: Experiment

- All baselines complete.
- All five final seeds complete.
- Results regenerated from saved predictions.
- Run manifests include code, data, rules, and split hashes.

### Gate G: Scholarship

- Expert review complete.
- Limitations and disagreements reported.
- Related work and dataset licenses verified.
- No result placeholder remains in the manuscript.

## 19. Minimum Publishable Result

The paper becomes a candidate for archival submission only when it contains:

- A frozen, expert-reviewed 25-rule inventory.
- A licensed and fully documented dataset.
- A strict lexical holdout with zero leakage.
- At least 500 strict-holdout test examples and at least 20 examples for every
  rule included in macro evaluation.
- Reproducible baselines and ablations.
- Measured accuracy, coverage, efficiency, and uncertainty.
- Expert analysis of at least 200 outputs.
- Released code, configuration, manifests, and non-restricted derived data.

If per-rule support is insufficient, report only supported rules and describe
the smaller scope in the title and abstract.

## 20. Immediate Work Queue

*Kept as the August 2026 record. Current planning is in
[ROADMAP.md](ROADMAP.md).*

| Order | Deliverable | Owner needed | Completion test |
| --- | --- | --- | --- |
| 1 | Screen 148 all-sandhi source candidates | Pāṇinian scholars | Every record has an adjudicated scope decision |
| 2 | Confirm upstream rights for modern grammar annotations | Data owner plus upstream | Authoritative license evidence archived |
| 3 | Author 25 typed pilot rule drafts | Grammar collaborator | Structural validator passes |
| 4 | Review rule interpretation and examples | Pāṇinian scholar | Publication rule gate passes |
| 5 | Convert DCS analyses to candidate boundaries | Engineer plus reviewer | Audited JSONL and rejection log |
| 6 | Freeze normalization and deduplication | Project team | Data tests pass |
| 7 | Build three split families | Engineer | Leakage assertions are zero |
| 8 | Implement candidate lattice and precedence | Engineer | Candidate recall gate passes |
| 9 | Train baselines and tiny ranker | ML collaborator | Run matrix complete |
| 10 | Conduct blinded expert audit | Sanskrit reviewers | Agreement and comments recorded |
| 11 | Replace manuscript placeholders | Authors | Reproducible paper build |
