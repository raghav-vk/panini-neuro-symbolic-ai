# Plan: Verified Gold Test Set

**Status:** Draft v2, 2026-12-11. It replaces the October draft, which had
no decisions behind it. Nothing has been extracted or shown to anyone yet.
Tracks GitHub issue #63. Once approved, it becomes a protocol amendment,
before any item is shown to a reviewer.

**Decisions by the project owner (2026-12-11):**
- **Size:** about 600 items.
- **Reviewers:** the main pass is an open call through the review app, in a
  sealed gold track (section 7). The grammarian adjudicates.
- **Rules:** the missing vowel-sandhi families are added and frozen before
  any item is extracted (section 4).

## 1. Purpose

The right-word holdout test set has now been used four times (protocol
section 11.7) and is spent. The paper needs one untouched, independently
verified test set. That set must also:
- replicate the dev findings the paper relies on: the pretrained word score
  adding to the kosha (amendment 0.9, T-P2), and the label-efficiency results
  of amendment 0.11 (E1 and E3);
- cover what the silver data cannot: external vowel sandhi with **inflected
  left words** (for example *tvayoditam* = *tvayā* + *uditam*), not only
  indeclinables. This is Phase 2 of protocol section 9.5 (issue #64).

Reviewers **verify proposals** rather than annotate from scratch. Two risks
come with that:
- **Anchoring.** Reviewers tend to accept a single proposed answer.
- **Circularity.** If the proposals came from our own system, the gold set
  would agree with it.

Section 6 limits both.

## 2. Source

The full Digital Corpus of Sanskrit in CoNLL-U, pinned at commit `8aeed5a`
(`scripts/fetch_dcs_conllu.py`).
- **Licence:** CC BY 4.0.
- **Citation:** Hellwig, *The Digital Corpus of Sanskrit (DCS)*, 2010–2024.

DCS records the components of each fused string, and their pre-sandhi forms
in `Unsandhied=`. Most of those forms are reconstructed
(`UnsandhiedReconstructed=True`), and each analysis was checked by one
annotator. DCS therefore supplies **proposals** that are independent of our
system. It is not gold by itself. The gold label is the reviewers' decision.

## 3. The Reserved Texts

**Fixed on 2026-11-14** (`reports/dcs-conllu/split_manifest.json`). Eight
classical kāvya texts have no exact or near overlap with DCS_pick in any
chapter:
- Saundarānanda
- Āryāsaptaśatī
- Narmamālā
- Kokilasaṃdeśa
- Bhallaṭaśataka
- Haṃsasaṃdeśa
- Caurapañcaśikā
- Mukundamālā

Together they have 29 chapters and 5,226 sentences.

**What is available (counted on 2026-12-11).** These figures cover vowel
junctions *inside* DCS multiword tokens, where the left component is not a
compound member. Only counts were taken: no rule, model or candidate output
was computed on the reserve, and no item was read.
- **2,669 junctions:** 1,318 with an inflected left word, 1,351 with an
  indeclinable or other left word. In 1,272 of them, at least one side's
  pre-sandhi form is reconstructed.
- **49 vowel pairs.** The most common are a+a (607), ā+a (338), i+a (201),
  a+e (177) and a+ā (175). Rarer pairs that our 18 draft rules do not cover
  include e+a (59), au+a (13) and au+i (11).
- **By text:** Saundarānanda 1,367, Āryāsaptaśatī 593, Narmamālā 231,
  Kokilasaṃdeśa 196, Bhallaṭaśataka 149, Caurapañcaśikā 76, Haṃsasaṃdeśa
  29, Mukundamālā 28.
- **By chapter:** from 28 to 557 junctions.

Junctions across whitespace are not counted yet. They add to these figures.

**Rules for the reserve.**
- It stays out of every pretraining corpus, every training split, every
  rule-authoring session and the app's ordinary tasks.
- Any new corpus (GRETIL or other) is checked against it.

**Disclosure.** The decision to add the pūrvarūpa and ayādi rule families
(section 4) was informed by the vowel-pair counts above. Those were
aggregate counts, and no item text was inspected.

## 4. Rules Before Items

The 18 draft rules cover the a-, i- and u-vowel families. Junctions they do
not cover would all be answered "none of these", and release gate B needs 25
reviewed rules. So the missing external vowel-sandhi families are drafted
first:
- **pūrvarūpa:** e/o + a → e'/o' (6.1.109);
- **ayādi:** e/ai/o/au + vowel → ay/āy/av/āv + vowel (6.1.78);
- **optional loss of y/v:** after ayādi, at a word boundary (8.3.19), which
  gives the hiatus forms;
- their **pragṛhya** exceptions, where they apply.

That brings the inventory to about 25 rules.

**Constraints:**
- Rules are written and tested against the silver data and DCS chapters
  outside the reserve. **Nobody looks at reserve items while drafting
  them.**
- The rule set is frozen by hash **before** items are extracted. Candidates
  are generated once, from that frozen set.
- The grammarian reviews the new rules with the 18 drafts (#65). The gold
  set is scored with whatever was frozen. A rule changed later needs a new
  amendment and does not touch the gold labels.

## 5. Items and Sampling

**An item** is one external vowel-sandhi junction:
- **inside a multiword token**, between consecutive components where the
  left one is not a compound member (`Case` is not `Cpd`); or
- **across whitespace**, where the left word's final vowel changed (yaṇ, as
  in *namāmy*) or the right word's initial vowel is fused.

The left pre-sandhi form ends in a vowel and the right one begins with a
vowel. Both come from `Unsandhied`. Items are stored in SLP1. Reviewers see
and type IAST or Devanagari, and their answers are converted on ingest.
Words with IAST *ai* or *au* that could be hiatus are flagged.

Each item records:
- the sentence, and the fused span with its offsets;
- the DCS proposal: left, right, lemmas, morphology;
- the reconstruction flag;
- the chapter and text IDs;
- whether the left word is inflected or indeclinable.

**Sampling.** One seeded run, with a sampling report.
- **630 items:** 600 for the set, plus 30 for the pilot. The pilot items are
  excluded from the final set.
- **Strata:**
  - junction type (vowel pair → result);
  - left-word type, at least 40% inflected (about 49% is available);
  - text.

  The reserve is all kāvya, so genre is not a stratum. The paper says so.
- **Rare pairs:** pairs with fewer than 20 occurrences are taken in full,
  up to the item budget.
- **At most 30 items per chapter.** That allows up to 865. The October
  draft's cap of 10 would have allowed only 290.
- **Expected precision.** At about 95% accuracy, 600 items give a 95%
  interval of about ±0.017. That is enough to detect the roughly 0.05 gap
  between R-KN and R-K, but not reliably a 0.018 gain.

## 6. What Reviewers See

For each item:
- the sentence, with the fused span highlighted;
- the candidate splits, shuffled.

The candidates are the union of three sources:
1. our frozen rules' candidates;
2. the DCS proposal, so it is always among them;
3. a **rule-independent enumerator**. It lists every split whose
   final-vowel and initial-vowel pair could produce the fused letters,
   according to a vowel-sandhi table taken from a standard grammar. The
   table is coded separately from the rules and checked by the grammarian.
   With it, every item has real alternatives even where our rules produce
   no candidate.

The candidate list is capped at 8, and the DCS proposal always stays in it.
Nothing is pre-selected, and the source of each option is hidden.

The reviewer chooses one of:
- **one of the candidates;**
- **none of these, with the correct split typed in.** This keeps rule
  coverage measurable;
- **not an external sandhi boundary**, for example compound-internal, or a
  misalignment;
- **unsure**, with a comment. This never costs points.

## 7. Reviewers: the Sealed Gold Track

The main pass runs in the review app (`docs/REVIEW_APP_DESIGN.md`) as a
**sealed track**, separate from ordinary tasks. Design section 7 is amended
to allow it, under these conditions.

**Access.** Only contributors who have answered at least 40 ordinary control
items, at 90% accuracy or better, can join the gold track. Controls never
come from the gold set.

**Redundancy and aggregation.**
- Each item gets **three independent answers**. No reviewer sees another's
  answer, or any aggregate, before the set is frozen.
- Answers are combined with control-weighted aggregation (Dawid–Skene, as in
  design section 5).
- An item is resolved when at least two of the three agree and the weighted
  posterior is 0.9 or higher.

**Expert roles.**
- **Overlap.** The grammarian answers a random 25% of items (150), blind.
  This gives crowd–expert agreement (Cohen's kappa).
- **Adjudication.** The grammarian rules on:
  - every unresolved item;
  - every "none" and every "unsure";
  - every item where the crowd rejects the DCS proposal;
  - every overlap disagreement.
- The text reader, if available, does a second blind overlap.

**Pilot.** The 30 pilot items go to the first qualified contributors and to
the grammarian. The guidelines are revised from the results before the main
pass, and the pilot items are dropped.

**Sealing.**
- Gold answers are stored apart from the public exports
  (`data/reviews/crowd/`). They are released only with the frozen set.
- Which items are gold is not shown anywhere. The sentences themselves are
  public DCS text, so what stays sealed is the answers and the selection.
- Gold items are never used as controls, never used for retraining or stage
  2 routing, and never shown on item-level leaderboards.
- Points for gold items are awarded at the freeze.
- Contributors agree not to share gold items or answers until the release.

**Effort.**
- Crowd: 630 × 3 answers at about 30 seconds each, about 16 hours in total.
- Grammarian: about 1.5 hours for the overlap, plus 2 to 3 hours of
  adjudication (estimated, unverified).

**Dependencies.**
- This track needs the stage 1 hosted app.
- Stage 1 waits on the pilot-1 result (the round closes on 8 January 2027)
  and on the design section 10 decisions: audience, contribution licence,
  hosting and name.
- If pilot-1 fails its criteria, the fallback is decided then. Options are
  an invited offline gold worksheet, or the two experts.

## 8. Freezing and Use

1. The adjudicated set is frozen with a SHA-256 hash and committed with
   attribution, by handle or by name as each contributor chooses.
2. **Before** the gold set is scored, a scoring amendment freezes:
   - the systems: R-K, R-N, R-KN with the size M encoders, and the
     Transformer, trained on the silver training split;
   - the hypotheses, which replicate T-P2 and 0.11's E1 and E3;
   - the gate threshold.
3. The set is scored once. It is never used for tuning or for choosing
   models.

**A known shift.** The silver training data has only indeclinable left words
(195 lemmas). On inflected left words, the rankers' training-count features
carry almost nothing, and the kosha and the word score do the work. Results
are reported separately for the two left-word types, so this shows.

## 9. What the Paper Reports

- **Agreement:** crowd–expert kappa on the overlap, and crowd agreement
  (Fleiss' kappa).
- **The DCS proposal:** how often it was accepted. This estimates DCS
  reconstruction error, which bears on the silver data.
- **The "none" rate:** rule coverage of the gold set, per rule family.
- **Method:** how candidates were generated and blinded, the qualification
  rule, and control accuracy.
- **Results by left-word type:** indeclinable and inflected, separately.
- **Scope:** all items come from kāvya texts.

## 10. Order of Work

| Step | What | Waits on |
| --- | --- | --- |
| 1 | Draft the missing rule families (section 4) from non-reserve data; extend the rule packet for the grammarian | — |
| 2 | Freeze the rule set by hash | Step 1 |
| 3 | Item extractor (multiword-token and whitespace junctions), unit-tested on CoNLL-U fixtures | — (code only, tested on fixtures) |
| 4 | Rule-independent enumerator and its vowel-sandhi table | — |
| 5 | Extract, enumerate and sample 630 items; sampling report; items stored sealed | Steps 2 to 4 |
| 6 | Stage 1 app with the sealed gold track | Pilot-1 result (8 Jan); design section 10 decisions |
| 7 | Pilot (30 items), then revise the guidelines | Step 6; the grammarian |
| 8 | Main pass, aggregation, adjudication | Step 7 |
| 9 | Freeze, then the scoring amendment, then one scoring run | Step 8 |

Steps 1 to 5 can start now.

## 11. Open Questions

- Should Vedic texts come later, as a separate set?
- Should the whitespace junctions get a quota of their own? This can be
  decided once step 3 counts them.
