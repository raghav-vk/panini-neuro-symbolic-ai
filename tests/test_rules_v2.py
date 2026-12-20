"""The v2 rule inventory (docs/GOLD_SET_PLAN.md section 4): pūrvarūpa, ayādi with 8.3.19, pragṛhya duals.

Words are SLP1. The lexical cases are textbook illustrations, not gold-reserve items.
"""

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from panini.candidates import enumerate_candidates, forward  # noqa: E402
from panini.rules import apply_rule, load_rules  # noqa: E402

V1 = ROOT / "data/rules/development_sandhi.jsonl"
V2 = ROOT / "data/rules/development_sandhi_v2.jsonl"
RULES = load_rules(V2)
CHECKS = [json.loads(line) for line in (ROOT / "data/rules/development_checks_v2.jsonl").read_text().splitlines()]
B = ("pada_boundary",)
P = ("pada_boundary", "left_pragrhya")


def outputs(left, right, tags=B):
    return {t.output: t.rule_id for t in forward(RULES, left, right, tags)}


def test_v1_is_frozen_and_is_the_v2_prefix():
    # Pinned by the silver data, the amendment 0.9 settings and the pilot scorer.
    assert hashlib.sha256(V1.read_bytes()).hexdigest() == "af71fad4d4d1c1b099589b7546e71944e5a328834d7ac6e0e678d1f55b470536"
    v1, v2 = V1.read_text().splitlines(), V2.read_text().splitlines()
    assert v2[:len(v1)] == v1 and len(v1) == 18 and len(v2) == 31
    assert [r.rule_id for r in RULES] == [f"SDH-{i:03}" for i in range(1, 32)]


def test_purvarupa():
    assert outputs("te", "api") == {"te'pi": "SDH-019"}
    assert outputs("vane", "asti") == {"vane'sti": "SDH-019"}
    assert outputs("te", "Agacchan") == {"tayAgacchan": "SDH-021", "taAgacchan": "SDH-022"}  # long ā: ayādi, not pūrvarūpa


def test_ayadi_keeps_both_8_3_19_outcomes():
    assert outputs("vane", "iha") == {"vanayiha": "SDH-021", "vanaiha": "SDH-022"}
    assert outputs("tasmE", "uktam") == {"tasmAyuktam": "SDH-023", "tasmAuktam": "SDH-024"}
    assert outputs("tasmE", "adya") == {"tasmAyadya": "SDH-023", "tasmAadya": "SDH-024"}
    assert outputs("tO", "uBO") == {"tAvuBO": "SDH-027", "tAuBO": "SDH-028"}
    assert outputs("viBo", "iha") == {"viBaviha": "SDH-025", "viBaiha": "SDH-026"}


def test_pragrhya_duals_block_sandhi():
    assert outputs("Pale", "ime", P) == {"Paleime": "SDH-029"}
    assert outputs("Pale", "atra", P) == {"Paleatra": "SDH-029"}  # no pūrvarūpa for a pragṛhya
    assert outputs("sADU", "imO", P) == {"sADUimO": "SDH-030"}
    assert outputs("munI", "imO", P) == {"munIimO": "SDH-031"}
    assert outputs("munI", "atra", P) == {"munIatra": "SDH-012"}  # v1 record, unchanged
    assert "SDH-029" not in outputs("Pale", "ime").values()  # untagged: ayādi applies


def test_inversion_proposes_the_underlying_words():
    pairs = lambda surface, tags=B: {(c["left"], c["right"]) for c in enumerate_candidates(surface, RULES, tags)}
    assert ("te", "api") in pairs("te'pi")
    assert ("vane", "iha") in pairs("vanaiha")
    assert ("tasmE", "uktam") in pairs("tasmAuktam")
    assert ("tO", "uBO") in pairs("tAvuBO")
    assert ("Pale", "ime") in pairs("Paleime", P)
    assert ("Pale", "ime") not in pairs("Paleime")  # pragṛhya status is supplied, never inferred


def test_v1_outcomes_are_unchanged_by_v2():
    v1 = load_rules(V1)
    for left, right in [("ca", "eva"), ("iti", "api"), ("tu", "apaRqitEH"), ("na", "iti"), ("tasya", "Atma")]:
        assert {t.output for t in forward(v1, left, right, B)} == {t.output for t in forward(RULES, left, right, B)}


@pytest.mark.parametrize("rule", RULES[18:], ids=lambda r: r.rule_id)
def test_examples_roundtrip(rule):
    for example in rule.examples:
        candidates = enumerate_candidates(example.surface, RULES, example.tags)
        assert any(c["left"] == example.left and c["right"] == example.right for c in candidates)


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c["rule_id"] + "-" + c["reason"])
def test_negative_checks(check):
    rule = next(r for r in RULES if r.rule_id == check["rule_id"])
    assert apply_rule(rule, check["left"], check["right"], check["tags"]) is None
