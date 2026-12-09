# Plan: Data-Efficiency Curves and Ablations (Dev Only)

**Status:** Pre-registered 2026-12-09, before any run of the conditions
below. Proposed as amendment 0.11 of `docs/EXPERIMENT_PROTOCOL.md` (section
11.8). It covers paper sections 10.2 and 10.3, listed as "not yet run" in
paper section 11.5. The runner is `scripts/run_data_efficiency.py`, merged
with this plan. These settings must not change after the first result has
been seen. Any change is recorded as a dated amendment below this line,
with its reason.

**Run (2026-12-09):** all 260 conditions, once, from merge commit
`f7e6d73`. Results: `reports/data-efficiency-v1/DEV_RESULTS.md`. E1 and E3
were met; E2, E4, E5 and E6 were not.

## 1. Why, and What This Can Show

The paper needs to say how many labelled examples each ranker needs, and
which parts of the input carry the signal (protocol RQ4 and H4). Paper
sections 10.2 and 10.3 were written for a Transformer ranker. Since then,
the best system has been the linear ranker using the kosha and the
pretrained word score (R-KN, amendment 0.9). That ranker and the
Transformer are the subjects here.

**Dev only.** The right-word test set has been used four times
(protocol section 11.7) and is not read. Dev (988 items) has already been
used to choose settings, so every result here is **descriptive**. The
expectations in section 5 are stated in advance so that the findings cannot
be picked after the fact, but they are not confirmatory. Any claim the paper
makes from them must be replicated on the gold set (`docs/GOLD_SET_PLAN.md`).

**Out of scope.** The "no hard candidate constraint" ablation needs an
unconstrained generator (baseline B3), which does not exist yet. The project
owner decided on 2026-12-09 to defer it to a later step of its own. It is
reported as not run.

## 2. Data

- **Split:** `strict_right_lemma` (the right-word holdout): train 9,066,
  dev 988. `mixed` and `test` are not read.
- **Linear rankers:** `data/processed/neural-pretrain-M-PA-seed{7,11,19}-nc`,
  one folder for each size M encoder. Each holds the kosha flags and the
  word scores of one encoder, with words scored alone. This is the setting
  that won H-M1 (pretraining plan, section 8.1).
- **Transformer and the random-split ablation:**
  `data/processed/dcs-silver-slp1-kosha-splits` (kosha flags only).
- Every file is checked against its manifest's SHA-256 before use. The
  runner stops on any mismatch.

## 3. Systems

| ID | System | Settings |
| --- | --- | --- |
| F | `frequency_short_vowel` | As in amendment 0.4 |
| R-K | `linear_features_short_vowel` + kosha | As in amendment 0.9 |
| R-N | `linear_features_short_vowel` + size M word score, no kosha | As in amendment 0.9, with the M encoder |
| R-KN | `linear_features_short_vowel` + kosha + size M word score | As in amendment 0.9, with the M encoder |
| T | Tiny Transformer + the same features (`tiny_full`) | As in paper section 11.2: width 64, 2 layers, 4 heads, mean pooling, maximum length 300, 3 epochs with the best epoch chosen on dev, kosha flags and the boundary-vowel feature, no pretraining, CPU |

**Seeds.**
- s ∈ {7, 11, 19, 23, 29}: each seed selects the training subset and
  sets the model's own seed.
- R-N and R-KN also run with each M encoder e ∈ {7, 11, 19}, giving
  15 runs for each size.
- F and R-K do not use an encoder: 5 runs for each size.
- T: 5 runs for each size.

## 4. Conditions

### 4.1 Data efficiency (paper section 10.2)

- **Training sizes:** 250, 1,000, 5,000 and all 9,066.
- **Sampling:** for seed s, the training rows are sorted by
  SHA-256 of `"{s}:{example_id}"`, and the first n are taken. Subsets are
  nested within a seed, and different seeds draw different subsets, as paper
  section 10.2 requires. At 9,066 every seed has the whole training split
  in file order, so only the model seed varies.
- **Reproduction check.** Before the first new run, the runner reruns two
  whole-split conditions whose dev results are already recorded, and stops
  if either differs by more than 0.0005: R-K with seed 7 (0.903,
  `reports/pretraining-v1/DEV_RESULTS.md`) and R-KN with seed 7 and M
  encoder 7 (0.9615, H-M1). Checked on 2026-12-09, before the plan was
  merged: both match exactly. These are known results, so the check reveals
  nothing new.
- Dev is the same 988 items in every condition.
- **Systems:** F, R-K, R-N, R-KN, T.

### 4.2 Ablations (paper section 10.3), on the whole training split

| ID | Ablation | Applied to | How |
| --- | --- | --- | --- |
| A-R | No rule identifiers or typed tags | R-KN, T | Linear: the rule-frequency feature is 0. T: the rule field is left out of the input (`tiny_no_rules`) and the rule-frequency feature is 0 |
| A-P | No proof features | — | In the current code, the only proof-derived inputs are the rule identifiers, so A-P is the same as A-R. Reported as such, not run twice |
| A-X | Randomised rule identifiers | R-KN, T | Each candidate's proof rule identifiers are replaced by one rule drawn uniformly from the 18, independently for each candidate. The draw is seeded by SHA-256 of `"{s}:{example_id}:{candidate index}"`. A training row's gold rule is taken from its first gold candidate. Candidate forms are unchanged |
| A-C | No sentence context | T | `tiny_no_context`. The linear rankers read no context, so they have no such ablation |
| A-L | No training-count features | R-KN | The four left/right count features are 0. Kosha, word score and rule features remain. This shows what the labelled data adds beyond the rule frequencies |
| A-S | Random-split training, scored on the strict dev set | R-K, T | Train on `source_random/train`, with every row removed whose `example_id`, `surface` or `source_sentence` is in the strict dev set. Two variants: all remaining rows, and a 9,066-row subset (sampled as in 4.1), which isolates the effect of seeing the dev items' right-hand words in training |

R-KN with no ablation, at 9,066 examples, is the reference for A-R, A-X and
A-L. T with no ablation is the reference for T's ablations. R-K and T at
9,066 on the strict split are the references for A-S.

## 5. Measures and Expectations

**Measures.**
- Dev top-1, the primary measure, as in amendment 0.9 (ties broken by
  candidate index), and tie-averaged top-1.
- Gate coverage and accuracy at τ = 0.95 for R-KN (descriptive).
- Mean and SD of each measure across runs.
- For each paired difference: the mean over runs of the item-wise
  difference, with a 95% source-group bootstrap interval (1,000 resamples,
  seed 1729), as in amendment 0.9.
- Runs are paired by s (and e where it applies).
- Fit time and training-set size for every run.

**Expectations, stated in advance (dev, not confirmatory).** An expectation
is "met" if the mean difference has the stated sign and its 95% interval
excludes 0. Otherwise it is "not met". All are reported, whatever the
outcome.

| ID | Expectation | Comparison |
| --- | --- | --- |
| E1 | Pretraining saves labels: R-KN with 1,000 examples is at least as good as R-K with all 9,066 | R-KN(1,000) − R-K(9,066); met if the interval's lower bound is above −0.010 (non-inferiority, the margin of T-P1) |
| E2 | The word score matters most when labels are few | [R-KN − R-K](250) − [R-KN − R-K](9,066) > 0 |
| E3 | The from-scratch Transformer trails R-K at every size | T(n) − R-K(n) < 0 for each n |
| E4 | Rule identifiers carry signal (protocol H4) | A-R and A-X lower dev top-1 for R-KN and for T |
| E5 | Context helps the Transformer (protocol H4) | A-C lowers dev top-1 for T |
| E6 | Seeing the right-hand word in training inflates scores, so the strict holdout matters | A-S (9,066-row variant) − strict training > 0, for R-K and for T |

E4 and E5 rest on the paper's original hypothesis H4. Earlier dev runs
(amendment 0.3) found context and rule ablations close to zero for the
Transformer. A "not met" outcome is therefore a plausible result, and the
paper would report it as such.

## 6. Outputs

- `reports/data-efficiency-v1/results.json`: every run, with its settings,
  hashes, dev measures and timing.
- `reports/data-efficiency-v1/SUMMARY.md`: generated tables and the E1 to
  E6 verdicts.
- `reports/data-efficiency-v1/learning_curves.svg`: dev top-1 against
  training size, with one line per system and the seed spread shown.
- Item-level predictions go in `runs/data-efficiency-v1/` (git-ignored).

The paper's section 11.5 entry becomes a results subsection that cites dev
only and says which expectations the gold set must replicate.

## 7. Compute

- 260 runs in all (`scripts/run_data_efficiency.py --dry-run` lists them).
- The 215 linear and frequency runs take about 5 seconds each.
- Transformer runs take at most about 150 seconds each at 9,066 examples,
  less on smaller subsets. There are 45: 20 for the curves, 15 for A-R, A-X
  and A-C, and 10 for A-S. A-S on its full training set (about 31,700 rows)
  takes about three times as long.
- Total: about two to three hours on CPU.

## Amendments After Pre-Registration

**Erratum (2026-12-09, after the run; no setting changes).** Section 5
calls the amendment 0.3 ablations "earlier dev runs". They were scored on the
right-word test set, within its disclosed second use (paper section 11.2).
Their direction is as stated: removing context or rules changed top-1 by
+0.006 and +0.008. Nothing in this plan's settings or expectations depended
on where they were scored.
