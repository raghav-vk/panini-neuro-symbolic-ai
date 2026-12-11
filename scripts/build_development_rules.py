#!/usr/bin/env python3
"""Build original, narrow draft encodings and review packets.

v1 (SPECS, 18 rules) is frozen: the silver data, the amendment 0.9 test settings and the pilot scorer
pin its hash, so its files must rebuild byte-identically. v2 adds the families of docs/GOLD_SET_PLAN.md
section 4 (pūrvarūpa, ayādi with 8.3.19, pragṛhya duals) as new IDs after SDH-018, in separate files.
They were drafted from the rule sources and textbook phonology only; no gold-reserve item was read.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from panini.rules import SandhiRule
from panini.translit import iast_to_slp1, slp1_to_iast

# Written in IAST for readability; rule files store SLP1 (protocol amendment 0.6).
SPECS = [
    ("a-dirgha", "vowel", "6.1.101", "akaḥ savarṇe dīrghaḥ", ["a", "ā"], ["a", "ā"], "ā", "drop_match", [], ["left_pragrhya"], "a", "a", "ā"),
    ("i-dirgha", "vowel", "6.1.101", "akaḥ savarṇe dīrghaḥ", ["i", "ī"], ["i", "ī"], "ī", "drop_match", [], ["left_pragrhya"], "i", "i", "ī"),
    ("a-i-guna", "vowel", "6.1.87", "ādguṇaḥ", ["a", "ā"], ["i", "ī"], "e", "drop_match", [], ["left_pragrhya"], "a", "i", "e"),
    ("a-u-guna", "vowel", "6.1.87", "ādguṇaḥ", ["a", "ā"], ["u", "ū"], "o", "drop_match", [], ["left_pragrhya"], "a", "u", "o"),
    ("i-a-yan", "vowel", "6.1.77", "iko yaṇaci", ["i", "ī"], ["a"], "y", "keep_match", [], ["left_pragrhya"], "i", "a", "ya"),
    ("u-a-yan", "vowel", "6.1.77", "iko yaṇaci", ["u", "ū"], ["a"], "v", "keep_match", [], ["left_pragrhya"], "u", "a", "va"),
    ("t-c-palatal", "consonant", "8.4.40", "stoḥ ścunā ścuḥ", ["t"], ["c"], "c", "keep_match", [], [], "t", "c", "cc"),
    ("t-l-assimilation", "consonant", "8.4.60", "tor li", ["t"], ["l"], "l", "keep_match", [], [], "t", "l", "ll"),
    ("m-k-anusvara", "nasal", "8.3.23", "mo 'nusvāraḥ", ["m"], ["k"], "ṃ", "keep_match", [], [], "m", "k", "ṃk"),
    ("m-t-anusvara", "nasal", "8.3.23", "mo 'nusvāraḥ", ["m"], ["t"], "ṃ", "keep_match", [], [], "m", "t", "ṃt"),
    ("visarga-t", "visarga", "8.3.34", "visarjanīyasya saḥ", ["ḥ"], ["t"], "s", "keep_match", ["right_second_not_sibilant"], [], "ḥ", "ta", "sta"),
    ("pragrhya-i-a", "non_application", "6.1.125", "plutapragṛhyā aci nityam", ["ī"], ["a"], "ī", "keep_match", ["left_pragrhya"], [], "ī", "a", "īa"),
    # Added after the DCS silver coverage audit; appended so earlier rule IDs stay stable.
    ("a-e-vrddhi", "vowel", "6.1.88", "vṛddhir eci", ["a", "ā"], ["e", "ai"], "ai", "drop_match", [], ["left_pragrhya"], "a", "e", "ai"),
    ("a-o-vrddhi", "vowel", "6.1.88", "vṛddhir eci", ["a", "ā"], ["o", "au"], "au", "drop_match", [], ["left_pragrhya"], "a", "o", "au"),
    ("u-dirgha", "vowel", "6.1.101", "akaḥ savarṇe dīrghaḥ", ["u", "ū"], ["u", "ū"], "ū", "drop_match", [], ["left_pragrhya"], "u", "u", "ū"),
    ("a-r-guna", "vowel", "6.1.87", "ādguṇaḥ", ["a", "ā"], ["ṛ"], "ar", "drop_match", [], ["left_pragrhya"], "a", "ṛ", "ar"),
    ("i-yan-other", "vowel", "6.1.77", "iko yaṇaci", ["i", "ī"], ["ā", "u", "ū", "e", "ai", "o", "au", "ṛ"], "y", "keep_match", [], ["left_pragrhya"], "i", "e", "ye"),
    ("u-yan-other", "vowel", "6.1.77", "iko yaṇaci", ["u", "ū"], ["ā", "i", "ī", "e", "ai", "o", "au", "ṛ"], "v", "keep_match", [], ["left_pragrhya"], "u", "e", "ve"),
]


# v2 additions (docs/GOLD_SET_PLAN.md section 4). Each entry: name, family, sutras, text_iast, left
# suffixes, right prefixes, emit, right action, required tags, forbidden tags, example left, right and
# surface (IAST; examples avoid a+i / a+u, which IAST cannot tell from ai / au), precedence, optional,
# reading. Precedence: retention 100; the optional 8.3.19 elisions 110, which keep the 100 outcome too;
# pragṛhya non-application 200, as SDH-012.
NON_A = ["ā", "i", "ī", "u", "ū", "e", "ai", "o", "au", "ṛ"]
ALL_VOWELS = ["a", *NON_A]
LOPA = ("6.1.78", "8.3.19")
LOPA_IAST = "eco 'yavāyāvaḥ; lopaḥ śākalyasya"
PRAGRHYA = ("1.1.11", "6.1.125")
PRAGRHYA_IAST = "īdūded dvivacanaṃ pragṛhyam; plutapragṛhyā aci nityam"
SPECS_V2 = [
    ("e-a-purvarupa", "vowel", ("6.1.109",), "eṅaḥ padāntād ati", ["e"], ["a"], "e'", "drop_match", [], ["left_pragrhya"], "e", "a", "e'", 100, False,
     "Word-final e before short a: the a merges into the e (pūrvarūpa), written with avagraha. Obligatory; before any other vowel, ayādi applies instead (SDH-021, SDH-022)."),
    ("o-a-purvarupa", "vowel", ("6.1.109",), "eṅaḥ padāntād ati", ["o"], ["a"], "o'", "drop_match", [], ["left_pragrhya"], "o", "a", "o'", 100, False,
     "Word-final o before short a, as SDH-019. Covers only an underlying final o; o from visarga (aḥ before a) is visarga sandhi and out of scope."),
    ("e-ayadi", "vowel", ("6.1.78",), "eco 'yavāyāvaḥ", ["e"], NON_A, "ay", "keep_match", [], ["left_pragrhya"], "e", "ā", "ayā", 100, False,
     "Word-final e before a vowel other than short a becomes ay. 8.3.19 optionally drops the y (SDH-022), which is the usual classical form."),
    ("e-ayadi-y-lopa", "vowel", LOPA, LOPA_IAST, ["e"], NON_A, "a", "keep_match", [], ["left_pragrhya"], "e", "ā", "aā", 110, True,
     "SDH-021 with the word-final y dropped (8.3.19, optional), leaving hiatus: e + ā gives a ā. The hiatus is not resolved further (8.2.1). Optional, so SDH-021's ay form is kept as an alternative."),
    ("ai-ayadi", "vowel", ("6.1.78",), "eco 'yavāyāvaḥ", ["ai"], ALL_VOWELS, "āy", "keep_match", [], ["left_pragrhya"], "ai", "u", "āyu", 100, False,
     "Word-final ai before any vowel becomes āy. 8.3.19 optionally drops the y (SDH-024), which is the usual classical form."),
    ("ai-ayadi-y-lopa", "vowel", LOPA, LOPA_IAST, ["ai"], ALL_VOWELS, "ā", "keep_match", [], ["left_pragrhya"], "ai", "u", "āu", 110, True,
     "SDH-023 with the y dropped (8.3.19, optional): ai + u gives ā u, as in tasmā uktam. Optional, so SDH-023's āy form is kept."),
    ("o-ayadi", "vowel", ("6.1.78",), "eco 'yavāyāvaḥ", ["o"], NON_A, "av", "keep_match", [], ["left_pragrhya"], "o", "ā", "avā", 100, False,
     "Word-final o before a vowel other than short a becomes av; 8.3.19 optionally drops the v (SDH-026). Underlying final o is rare."),
    ("o-ayadi-v-lopa", "vowel", LOPA, LOPA_IAST, ["o"], NON_A, "a", "keep_match", [], ["left_pragrhya"], "o", "ā", "aā", 110, True,
     "SDH-025 with the v dropped (8.3.19, optional), leaving hiatus. Optional, so SDH-025's av form is kept."),
    ("au-ayadi", "vowel", ("6.1.78",), "eco 'yavāyāvaḥ", ["au"], ALL_VOWELS, "āv", "keep_match", [], ["left_pragrhya"], "au", "i", "āvi", 100, False,
     "Word-final au before any vowel becomes āv, as in tāv ubhau. This is the usual classical form; 8.3.19 optionally drops the v (SDH-028)."),
    ("au-ayadi-v-lopa", "vowel", LOPA, LOPA_IAST, ["au"], ALL_VOWELS, "ā", "keep_match", [], ["left_pragrhya"], "au", "i", "āi", 110, True,
     "SDH-027 with the v dropped (8.3.19, optional), leaving hiatus. Optional, so SDH-027's āv form is kept."),
    ("pragrhya-e", "non_application", PRAGRHYA, PRAGRHYA_IAST, ["e"], ALL_VOWELS, "e", "keep_match", ["left_pragrhya"], [], "e", "ā", "eā", 200, False,
     "A pragṛhya word ending in e (dual -e, 1.1.11) stays unchanged before any vowel (6.1.125). Pragṛhya status is a supplied tag, never inferred."),
    ("pragrhya-u", "non_application", PRAGRHYA, PRAGRHYA_IAST, ["ū"], ALL_VOWELS, "ū", "keep_match", ["left_pragrhya"], [], "ū", "a", "ūa", 200, False,
     "A pragṛhya word ending in ū (dual -ū, 1.1.11) stays unchanged before any vowel (6.1.125)."),
    ("pragrhya-i-other", "non_application", PRAGRHYA, PRAGRHYA_IAST, ["ī"], NON_A, "ī", "keep_match", ["left_pragrhya"], [], "ī", "ā", "īā", 200, False,
     "A pragṛhya word ending in ī before a vowel other than short a stays unchanged (6.1.125). SDH-012 already covers ī + a; v1 is frozen, so this is a separate record."),
]


def _shown(values):
    return " or ".join(slp1_to_iast(v) for v in values)


V1_NOTES = ("Not a full sutra implementation. Nasal alternatives/derivation chains and lexical/morphological exceptions "
            "are not covered. Tags are supplied, not inferred. No expert approval.")
V2_NOTES = ("Draft v2 addition (docs/GOLD_SET_PLAN.md section 4), written from the rule sources and textbook phonology, "
            "not from any gold-reserve item. Single-step subset; derivation order, lexical exceptions and Vedic usage are "
            "not covered. Tags are supplied, not inferred. No expert approval.")


def make_rule(i, spec, sources):
    """One rule record and its negative checks. v1 specs (13 fields) must rebuild byte-identically."""
    if len(spec) == 13:
        name, family, sutra, iast, lefts, rights, emit, right_action, required, forbidden, left, right, surface = spec
        sutras, precedence, optional, reading, notes = (sutra,), None, False, None, V1_NOTES
    else:
        (name, family, sutras, iast, lefts, rights, emit, right_action, required, forbidden, left, right, surface,
         precedence, optional, reading) = spec
        notes = V2_NOTES
    source = sources[sutras[0]]
    shown = f"{left} + {right} -> {surface}"
    lefts, rights = [iast_to_slp1(x) for x in lefts], [iast_to_slp1(x) for x in rights]
    emit, left, right, surface = (iast_to_slp1(x) for x in (emit, left, right, surface))
    rid = f"SDH-{i:03}"
    tags = ["pada_boundary", *required]
    interpretation = (f"Draft single-step subset: {shown}. Only enumerated boundary strings and supplied tags are covered; "
                      "exceptions and interactions require review.")
    if reading:
        interpretation += " " + reading
    rule = {
        "schema_version": 1, "rule_id": rid, "name": name,
        "scope": "non_application" if family == "non_application" else f"external_{family}_sandhi",
        "status": "draft",
        "source": {"sutra_ids": list(sutras), "text_iast": iast,
                   "text_devanagari": " । ".join(sources[s]["text_devanagari"] for s in sutras),
                   "interpretation": interpretation,
                   "url": source["source"]["url"], "commit": source["source"]["commit"], "license": "TO_VERIFY"},
        "match": {"left_suffixes": lefts, "right_prefixes": rights, "required_tags": tags, "forbidden_tags": forbidden},
        "operation": {"kind": "rewrite", "left": "drop_match", "emit": emit, "right": right_action},
        "precedence": precedence if precedence is not None else (200 if family == "non_application" else 100),
        "optional": optional,
        "examples": [{"left": p + left, "right": right + q, "surface": p + surface + q, "tags": tags,
                      "source": "constructed_phonological_probe", "notes": "Mechanical string probe, not an attested lexical or grammatical judgement."}
                     for p, q in [("", ""), ("ka", "na")]],
        "counterexamples": [{"left": left, "right": right, "reason": "Do not apply when pada_boundary is absent; see executable checks."}],
        "review": {"author": "Project Panini development workflow", "reviewer": "", "reviewed_at": ""},
        "notes": notes}
    SandhiRule.from_mapping(rule)
    checks = [{"rule_id": rid, "left": left, "right": right, "tags": required, "expected": None, "reason": "missing pada boundary"}]
    if forbidden:
        checks.append({"rule_id": rid, "left": left, "right": right, "tags": tags + forbidden, "expected": None, "reason": "blocked prerequisite"})
    if required:
        checks.append({"rule_id": rid, "left": left, "right": right, "tags": ["pada_boundary"], "expected": None, "reason": "unknown prerequisite"})
    checks.append({"rule_id": rid, "left": "x", "right": right, "tags": tags, "expected": None, "reason": "nonmatching boundary"})
    queue = {"rule_id": rid, "sutra_ids": list(sutras), "family": family, "status": "pending", "reviewer": "", "reviewed_at": "",
             "scope_correct": None, "examples_correct": None, "exceptions_complete": None, "precedence_correct": None, "decision": "pending", "notes": ""}
    return rule, checks, queue


def packet(rules, title, intro, queue_name):
    lines = [title, "", *intro, "",
             f"Record decisions in a copy of {queue_name}, not the generated template.",
             "Sanskrit here is IAST. The rule files themselves store SLP1.", "Review scope, prerequisites, exceptions, variants, derivation order, and positive/negative cases.", ""]
    for rule in rules:
        sutras = rule["source"]["sutra_ids"]
        lines += [f"## {rule['rule_id']}: {rule['name']}", "",
                  f"Sutra {', '.join(sutras)}: {rule['source']['text_devanagari']}", "",
                  rule["source"]["interpretation"], "",
                  "Encoded: left word ending in " + _shown(rule["match"]["left_suffixes"]) + ", right word beginning with "
                  + _shown(rule["match"]["right_prefixes"]) + ", rewritten as " + _shown([rule["operation"]["emit"]])
                  + (" followed by the right word's vowel" if rule["operation"]["right"] == "keep_match" else "") + ".", "",
                  f"Required tags: {', '.join(rule['match']['required_tags'])}.",
                  f"Blocked tags: {', '.join(rule['match']['forbidden_tags']) or 'none encoded'}.", *(
                  [f"Optional: yes (precedence {rule['precedence']}); the lower-precedence outcome for the same words is kept."]
                  if rule["optional"] else []), "",
                  "Decision: pending. Reviewer/date: pending. Corrections and missing exceptions: __________", ""]
    return "\n".join(lines)


def write(rows_by_path):
    for name, rows in rows_by_path.items():
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def build():
    sources = {r["sutra_id"]: r for r in map(json.loads, (ROOT / "data/sources/ashtadhyayi_sandhi_sutras.jsonl").read_text().splitlines())}
    built = [make_rule(i, spec, sources) for i, spec in enumerate([*SPECS, *SPECS_V2], 1)]
    rules = [r for r, _, _ in built]
    checks = [c for _, cs, _ in built for c in cs]
    queue = [q for _, _, q in built]
    n1, n1_checks = len(SPECS), sum(len(cs) for _, cs, _ in built[:len(SPECS)])
    write({"data/rules/development_sandhi.jsonl": rules[:n1], "data/rules/development_checks.jsonl": checks[:n1_checks],
           "data/reviews/rule_queue.template.jsonl": queue[:n1],
           "data/rules/development_sandhi_v2.jsonl": rules, "data/rules/development_checks_v2.jsonl": checks,
           "data/reviews/rule_queue_v2_additions.template.jsonl": queue[n1:]})
    (ROOT / "data/reviews/REVIEW_PACKET.md").write_text(packet(rules[:n1], "# First Sandhi Review Packet",
        [f"All {n1} records are drafts. Passing tests are not expert approval."], "rule_queue.template.jsonl"), encoding="utf-8")
    (ROOT / "data/reviews/REVIEW_PACKET_V2_ADDITIONS.md").write_text(packet(rules[n1:], "# Sandhi Review Packet: v2 Additions", [
        f"These {len(rules) - n1} records extend the {n1} of REVIEW_PACKET.md to {len(rules)} "
        "(data/rules/development_sandhi_v2.jsonl). All are drafts; passing tests are not expert approval.",
        "They were written from the rule sources and textbook phonology for docs/GOLD_SET_PLAN.md section 4, "
        "without reading any gold-reserve item. The v1 rules and their IDs are unchanged."], "rule_queue_v2_additions.template.jsonl"), encoding="utf-8")
    print(f"Built {n1} v1 and {len(rules)} v2 draft rules; {n1_checks} and {len(checks)} executable negative checks.")


if __name__ == "__main__":
    build()
