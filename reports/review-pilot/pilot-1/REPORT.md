# Community Review Pilot (pilot-1): Results

*Generated automatically when the round closed. Round open 24 November 2026 to 1 December 2026 (UTC).*

## In Plain Terms

No valid hand-ins arrived before the deadline, so there is nothing to score.

**Verdict on the stated criteria: not met; adjust the pilot before building stage 1.**

## Criteria Stated Before the Round

These were fixed in `data/reviews/pilot/round.json` before any answers came in.

| Criterion | Needed | Result | Met |
| --- | ---: | ---: | :---: |
| Valid hand-ins | ≥ 5 | 0 | no |
| Reviewers who answered every item | ≥ 80% | — | no |
| Median control accuracy | ≥ 85% | — | no |
| Agreement on real items (Gwet's AC1) | ≥ 0.60 | — | no |

## Reviewers

- Control accuracy per reviewer: —.
- "Unsure" answers: —.
- Time to hand in: not recorded.
- On the leaderboard (control accuracy ≥ 85% and at least 80% of items answered): 0 of 0.

## What the Group Found in the Data

| Outcome on real items | Count |
| --- | ---: |
| Settled by a weighted majority | 0 |
| Disputed (no clear majority) | 0 |
| Crowd correction the rules cannot derive | 0 |
| No usable votes | 48 |

Every item the group did not confirm as correct is listed in `EXPERT_QUEUE.md`. The leaderboard is in `LEADERBOARD.md`; reviewers who did not ask for credit appear anonymously.

## Caveats

- The real items come from the training split only; this round says nothing about evaluation data, which reviewers never saw.
- Votes are weighted by control accuracy on only 12 control items, so one mistake moves a reviewer's weight by about 8 points.
- The pilot sample is small and the reviewers were invited, not recruited at random.
- Fleiss' kappa was —. Kappa is not the criterion because it falls towards zero when nearly every item has the same answer, as here (most silver splits are correct), even when reviewers agree; Gwet's AC1 was chosen for this reason before the round opened.
