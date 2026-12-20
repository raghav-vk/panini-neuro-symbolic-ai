# Data-Efficiency Curves and Ablations: What the Dev Results Show

**One run of every condition** of `docs/DATA_EFFICIENCY_ABLATION_PLAN.md`
(amendment 0.11), made 2026-12-09 from merge commit `f7e6d73` with
`scripts/run_data_efficiency.py`. Before the first new run, the script
reproduced two recorded dev results exactly: R-K 0.9028 and R-KN
(M encoder 7) 0.9615. All 260 runs finished; none was repeated or dropped.

- **Generated tables and verdicts:** [SUMMARY.md](SUMMARY.md)
- **Every run, with settings, hashes and timing:** [results.json](results.json)
- **Curves:** [learning_curves.svg](learning_curves.svg)

**Dev only, descriptive.** 988 items of the right-word holdout. Dev was used
to choose earlier settings, and no test file was read. The gold set must
replicate any claim the paper takes from here.

## Expectations Stated in Advance

| ID | Expectation | Result | Verdict |
| --- | --- | --- | --- |
| E1 | R-KN with 1,000 labels is at least as good as R-K with all 9,066 | +0.046 [+0.026, +0.068] | **Met** |
| E2 | The word score matters most when labels are few | −0.003 [−0.009, +0.005] | Not met |
| E3 | The from-scratch Transformer trails R-K at every size | −0.423 at 250 to −0.015 at 9,066, every interval below 0 | **Met** |
| E4 | Rule identifiers carry signal (H4) | All four parts −0.001 to +0.002, every interval contains 0 | Not met |
| E5 | Context helps the Transformer (H4) | Removing context *raises* top-1: +0.006 [+0.002, +0.011] | Not met |
| E6 | Seeing the right-hand word in training raises scores | R-K +0.016 [+0.009, +0.024]; T −0.013 [−0.022, −0.004] | Not met (R-K part met) |

## What This Shows

**1. Pretraining stands in for labels.** With only 250 labelled examples,
R-KN reaches 0.942. That is above R-K with all 9,066 (0.903), and above the
neural-score-only R-N at any size. The linear rankers flatten out by about
1,000 examples, and gain little from 5,000 or 9,066. Almost all of their
accuracy comes from the kosha and the pretrained word score, neither of
which uses the labels.

**2. The word score's gain does not depend on the number of labels.** R-KN
is ahead of R-K by about 0.05 at every size (E2 not met). The score fills the
kosha's gaps, and labels do not close those gaps.

**3. The from-scratch Transformer needs the data.** It scores 0.466 at 250
examples (with a wide seed spread, SD 0.110), 0.678 at 1,000 and 0.868 at
5,000. At 9,066 it is still 0.015 below R-K, and 0.071 below R-KN.

**4. Rule identifiers do not help the rankers choose.** Removing them, or
replacing them at random, changes top-1 by at most 0.002 for either ranker
(E4 not met). The rules do their work earlier, by building a candidate list
that contains the right answer 99.9% of the time, with a proof for each
candidate. Once that list exists, which rule produced a candidate tells the
ranker nothing more. The paper's H4 is not supported on dev, and the paper
should say so.

**5. The labels matter through word counts.** Removing the four
training-count features from R-KN costs 0.042 [−0.056, −0.030], the largest
ablation effect. The right-hand words are unseen by construction, so this
signal comes from the left-hand words: how often each indeclinable occurs in
training.

**6. Sentence context does not help the Transformer.** Without it, the
Transformer is slightly better (+0.006, E5 not met). The amendment 0.3 run
found the same direction: without context +0.006, and without rules +0.008.
That run was scored on the test set, within its disclosed second use
(paper section 11.2).

**7. Random-split training: mixed.** Training on the random split exposes
the ranker to dev items' right-hand words. That raises R-K by 0.016 at
matched size, so the strict holdout does remove a real advantage. For the
Transformer, the matched 9,066-row random-split sample scores lower (−0.013).
Only the full 31,670 rows help it (+0.030). A likely cause is the mix of
examples: the silver data is dominated by a few frequent pairs (*ca + eva*
alone has 4,743 of 39,838 examples), and the strict split holds many of them
out with their right-hand words. This has not been tested.

**8. The gate.** At τ = 0.95, R-KN with all labels keeps 81.8% of dev items
at 0.996 accuracy, and with 1,000 labels 64.9% at 0.998. Fewer labels make
the ranker less confident, so it abstains more, but it stays accurate on what
it accepts.

## For the Paper

These dev results support, for the gold set to replicate:
- the pretrained word score plus the kosha needs about 250 to 1,000 labelled
  examples to beat the dictionary ranker trained on all 9,066;
- the rules' contribution is the candidate set and its proofs, not the
  ranking features.

They do not support H4 (rule and context ablations hurt).

Not run: the "no hard candidate constraint" ablation (baseline B3, deferred).
"No proof features" is identical to "no rule identifiers" in the current
code.
