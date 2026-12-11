# Rule Inventory v2: Coverage Check

**What changed.** v2 (`data/rules/development_sandhi_v2.jsonl`, 31 rules)
keeps the 18 v1 rules unchanged and adds 13 drafts, SDH-019 to SDH-031:

| Family | Rules | Sūtras |
| --- | --- | --- |
| pūrvarūpa: e/o + a → e'/o' | SDH-019, SDH-020 | 6.1.109 |
| ayādi: e/ai/o/au + vowel → ay/āy/av/āv + vowel | SDH-021, 023, 025, 027 | 6.1.78 |
| The same with y/v dropped (optional, hiatus) | SDH-022, 024, 026, 028 | 6.1.78, 8.3.19 |
| pragṛhya duals in -e, -ū and -ī (before vowels other than a) stay unchanged | SDH-029, 030, 031 | 1.1.11, 6.1.125 |

All 13 are drafts. They were written from the rule sources and textbook
phonology for the gold set (`docs/GOLD_SET_PLAN.md` section 4), without
reading any gold-reserve item. The v1 file is byte-identical. The silver
data, the amendment 0.9 settings and the pilot scorer pin its hash, and a
test checks it. Review packet:
[REVIEW_PACKET_V2_ADDITIONS.md](../../data/reviews/REVIEW_PACKET_V2_ADDITIONS.md).

## Coverage of Attested Junctions

`scripts/audit_rule_coverage.py` reads the 15,633 DCS chapters of the stage
3 training part. It never reads the gold reserve or the stage 3 dev and test
chapters. For each two-part fused word whose underlying forms meet vowel to
vowel, it asks whether the rules derive the attested junction. Full output:
[coverage.json](coverage.json).

| Left word ends in | Junctions | v1 | v2 |
| --- | ---: | ---: | ---: |
| a, i, u or ṛ | 193,866 | 0.979 | 0.979 |
| au | 1,741 | 0 | 0.938 |
| e | 1,603 | 0 | 0.502 |
| o | 28 | 0 | 0.929 |
| a dual in ī or ū (tagged pragṛhya) | 32 | 0 | 0 |
| a dual in e (tagged pragṛhya) | 6 | 0 | 0 |
| ai | 3 | 0 | 0 |

**The e row is low because of how DCS records some forms, not because of
rule gaps.**
- In 738 of the 799 uncovered e-final junctions, DCS gives *te* where the
  text has *tava*. For example, *tavaiva* is recorded as *te* + *eva*.
- Most of the rest have a different form in the text: *mahyam* recorded as
  *me*, *svasmin* as *sve*, *bhūmyām* as *bhūmau*.
- In the au row, 72 of the 108 misses begin with an avagraha left by the
  preceding word.

Excluding these, v2 derives about 99% of the e-, o- and au-final junctions.
v1 derived none.

**This matters for the gold set.** Where DCS records a different form,
its proposal is not a sandhi analysis of the text. Reviewers should reject
such proposals. The extractor will flag any item whose DCS proposal does
not reproduce the surface.

**Silver data.** The silver left words are indeclinables, so v2 changes
little there:
- the 12 previously unsupported examples go down to 7;
- strict-split dev candidates go from 8.59 to 8.73 per item;
- split membership is unchanged.

## Questions for the Grammarian (#65)

1. **Duals before *iva*.** Attested text fuses a dual in ī before *iva*:
   *maṇīva*, *dampatīva*, *rodasīva*, *patnīva*, *akṣiṇīva*. The draft treats
   every dual in -ī, -ū or -e as pragṛhya, so it never proposes these. Is an
   exception for *iva* needed, and with which source?
2. **Dual -e with avagraha.** Six places write a dual in -e before *a* with
   avagraha: *dve 'thavā*, *dve 'ṅgulī*, *nayane 'bhipūjye*, *jaṅghe
   'bhipūjye*, *kurvāte 'to*, *te 'nyonyam*. That contradicts pragṛhya status
   (1.1.11, 6.1.125). Are these edition practice, or DCS errors?
3. **Which form of 8.3.19 to prefer.** Both outcomes are encoded: retained
   *ay/āy/av/āv*, and the hiatus form with y/v dropped. In classical usage,
   e and ai usually drop the y, while au usually keeps v (*tāv ubhau*). Should
   the ranker get a prior, or should the gold set alone decide?
4. ***go*.** Its special treatment (6.1.122 and 6.1.123: *go 'śva*, *go
   aśva*, *gavāśva*) is not encoded. DCS has *go aśvānām* in hiatus.
5. **Rule count.** Release gate B asks for 25 reviewed rules. v2 has 31.
   Of these, 26 are vowel rules or vowel non-applications; the other 5 are
   v1's consonant, nasal and visarga probes. Should gate B's count be
   revised, or should it count only the vowel inventory?
6. **a + ṛ in hiatus.** The extractor trial (#116), on training chapters,
   found *rathaṃtarasyā ṛcam*: a + ṛ left unfused, with the a lengthened.
   This may be 6.1.128 (*ṛty akaḥ*) or a Vedic usage. Neither the rules nor
   the enumerator's table encode it. Should one of them?
