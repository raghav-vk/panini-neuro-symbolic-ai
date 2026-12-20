# Sandhi Review Packet: v2 Additions

These 13 records extend the 18 of REVIEW_PACKET.md to 31 (data/rules/development_sandhi_v2.jsonl). All are drafts; passing tests are not expert approval.
They were written from the rule sources and textbook phonology for docs/GOLD_SET_PLAN.md section 4, without reading any gold-reserve item. The v1 rules and their IDs are unchanged.

Record decisions in a copy of rule_queue_v2_additions.template.jsonl, not the generated template.
Sanskrit here is IAST. The rule files themselves store SLP1.
Review scope, prerequisites, exceptions, variants, derivation order, and positive/negative cases.

## SDH-019: e-a-purvarupa

Sutra 6.1.109: एङः पदान्तादति

Draft single-step subset: e + a -> e'. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. Word-final e before short a: the a merges into the e (pūrvarūpa), written with avagraha. Obligatory; before any other vowel, ayādi applies instead (SDH-021, SDH-022).

Encoded: left word ending in e, right word beginning with a, rewritten as e'.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-020: o-a-purvarupa

Sutra 6.1.109: एङः पदान्तादति

Draft single-step subset: o + a -> o'. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. Word-final o before short a, as SDH-019. Covers only an underlying final o; o from visarga (aḥ before a) is visarga sandhi and out of scope.

Encoded: left word ending in o, right word beginning with a, rewritten as o'.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-021: e-ayadi

Sutra 6.1.78: एचोऽयवायावः

Draft single-step subset: e + ā -> ayā. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. Word-final e before a vowel other than short a becomes ay. 8.3.19 optionally drops the y (SDH-022), which is the usual classical form.

Encoded: left word ending in e, right word beginning with ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as ay followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-022: e-ayadi-y-lopa

Sutra 6.1.78, 8.3.19: एचोऽयवायावः । लोपः शाकल्यस्य

Draft single-step subset: e + ā -> aā. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. SDH-021 with the word-final y dropped (8.3.19, optional), leaving hiatus: e + ā gives a ā. The hiatus is not resolved further (8.2.1). Optional, so SDH-021's ay form is kept as an alternative.

Encoded: left word ending in e, right word beginning with ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as a followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.
Optional: yes (precedence 110); the lower-precedence outcome for the same words is kept.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-023: ai-ayadi

Sutra 6.1.78: एचोऽयवायावः

Draft single-step subset: ai + u -> āyu. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. Word-final ai before any vowel becomes āy. 8.3.19 optionally drops the y (SDH-024), which is the usual classical form.

Encoded: left word ending in ai, right word beginning with a or ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as āy followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-024: ai-ayadi-y-lopa

Sutra 6.1.78, 8.3.19: एचोऽयवायावः । लोपः शाकल्यस्य

Draft single-step subset: ai + u -> āu. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. SDH-023 with the y dropped (8.3.19, optional): ai + u gives ā u, as in tasmā uktam. Optional, so SDH-023's āy form is kept.

Encoded: left word ending in ai, right word beginning with a or ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as ā followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.
Optional: yes (precedence 110); the lower-precedence outcome for the same words is kept.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-025: o-ayadi

Sutra 6.1.78: एचोऽयवायावः

Draft single-step subset: o + ā -> avā. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. Word-final o before a vowel other than short a becomes av; 8.3.19 optionally drops the v (SDH-026). Underlying final o is rare.

Encoded: left word ending in o, right word beginning with ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as av followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-026: o-ayadi-v-lopa

Sutra 6.1.78, 8.3.19: एचोऽयवायावः । लोपः शाकल्यस्य

Draft single-step subset: o + ā -> aā. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. SDH-025 with the v dropped (8.3.19, optional), leaving hiatus. Optional, so SDH-025's av form is kept.

Encoded: left word ending in o, right word beginning with ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as a followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.
Optional: yes (precedence 110); the lower-precedence outcome for the same words is kept.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-027: au-ayadi

Sutra 6.1.78: एचोऽयवायावः

Draft single-step subset: au + i -> āvi. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. Word-final au before any vowel becomes āv, as in tāv ubhau. This is the usual classical form; 8.3.19 optionally drops the v (SDH-028).

Encoded: left word ending in au, right word beginning with a or ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as āv followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-028: au-ayadi-v-lopa

Sutra 6.1.78, 8.3.19: एचोऽयवायावः । लोपः शाकल्यस्य

Draft single-step subset: au + i -> āi. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. SDH-027 with the v dropped (8.3.19, optional), leaving hiatus. Optional, so SDH-027's āv form is kept.

Encoded: left word ending in au, right word beginning with a or ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as ā followed by the right word's vowel.

Required tags: pada_boundary.
Blocked tags: left_pragrhya.
Optional: yes (precedence 110); the lower-precedence outcome for the same words is kept.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-029: pragrhya-e

Sutra 1.1.11, 6.1.125: ईदूदेद्द्विवचनं प्रगृह्यम् । प्लुतप्रगृह्या अचि नित्यम्

Draft single-step subset: e + ā -> eā. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. A pragṛhya word ending in e (dual -e, 1.1.11) stays unchanged before any vowel (6.1.125). Pragṛhya status is a supplied tag, never inferred.

Encoded: left word ending in e, right word beginning with a or ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as e followed by the right word's vowel.

Required tags: pada_boundary, left_pragrhya.
Blocked tags: none encoded.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-030: pragrhya-u

Sutra 1.1.11, 6.1.125: ईदूदेद्द्विवचनं प्रगृह्यम् । प्लुतप्रगृह्या अचि नित्यम्

Draft single-step subset: ū + a -> ūa. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. A pragṛhya word ending in ū (dual -ū, 1.1.11) stays unchanged before any vowel (6.1.125).

Encoded: left word ending in ū, right word beginning with a or ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as ū followed by the right word's vowel.

Required tags: pada_boundary, left_pragrhya.
Blocked tags: none encoded.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________

## SDH-031: pragrhya-i-other

Sutra 1.1.11, 6.1.125: ईदूदेद्द्विवचनं प्रगृह्यम् । प्लुतप्रगृह्या अचि नित्यम्

Draft single-step subset: ī + ā -> īā. Only enumerated boundary strings and supplied tags are covered; exceptions and interactions require review. A pragṛhya word ending in ī before a vowel other than short a stays unchanged (6.1.125). SDH-012 already covers ī + a; v1 is frozen, so this is a separate record.

Encoded: left word ending in ī, right word beginning with ā or i or ī or u or ū or e or ai or o or au or ṛ, rewritten as ī followed by the right word's vowel.

Required tags: pada_boundary, left_pragrhya.
Blocked tags: none encoded.

Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________
