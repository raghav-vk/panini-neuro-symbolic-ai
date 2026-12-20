"""Gold-set extractor and enumerator (docs/GOLD_SET_PLAN.md steps 3 and 4), on a constructed CoNLL-U fixture.

The fixture sentences are textbook constructions, not gold-reserve text.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from panini.gold import align, enumerate_splits, extract, load_table, read_tokens  # noqa: E402

TABLE = load_table(ROOT / "data/gold/vowel_sandhi_table.json")
CHAPTER = {"chapter_id": 1, "text": "Fixture"}


def word(i, form, lemma, upos, feats="_", unsandhied=None):
    misc = f"Unsandhied={unsandhied or form}|UnsandhiedReconstructed=True"
    return f"{i}\t{form}\t{lemma}\t{upos}\t_\t{feats}\t_\t_\t_\t{misc}"


FIXTURE = "\n".join([
    "# text = namāmyasamam",
    "# sent_id = 1",
    "1-2\tnamāmyasamam\t_\t_\t_\t_\t_\t_\t_\t_",
    word(1, "namāmi", "nam", "VERB", "Mood=Ind|Number=Sing|Person=1|Tense=Pres", "namāmi"),
    word(2, "asamam", "asama", "ADJ", "Case=Acc|Gender=Masc|Number=Sing", "asamam"),
    "",
    "# text = te 'pi vana iha",
    "# sent_id = 2",
    word(1, "te", "tad", "PRON", "Case=Nom|Gender=Masc|Number=Plur", "te"),
    word(2, "'pi", "api", "PART", "_", "api"),
    word(3, "vana", "vana", "NOUN", "Case=Loc|Gender=Neut|Number=Sing", "vane"),
    word(4, "iha", "iha", "ADV", "_", "iha"),
    "",
    "# text = tasmā uktam",
    "# sent_id = 3",
    word(1, "tasmā", "tad", "PRON", "Case=Dat|Gender=Masc|Number=Sing", "tasmai"),
    word(2, "uktam", "vac", "VERB", "Case=Nom|Gender=Neut|Number=Sing|VerbForm=Part", "uktam"),
    "",
    "# text = devendraḥ phale ime",
    "# sent_id = 4",
    "1-2\tdevendraḥ\t_\t_\t_\t_\t_\t_\t_\t_",
    word(1, "deva", "deva", "NOUN", "Case=Cpd", "deva"),
    word(2, "indraḥ", "indra", "NOUN", "Case=Nom|Gender=Masc|Number=Sing", "indraḥ"),
    word(3, "phale", "phala", "NOUN", "Case=Nom|Gender=Neut|Number=Dual", "phale"),
    word(4, "ime", "idam", "PRON", "Case=Nom|Gender=Neut|Number=Dual", "ime"),
    "",
])


def items(tmp_path):
    path = tmp_path / "Fixture-0000-Fix, 1-1.conllu"
    path.write_text(FIXTURE, encoding="utf-8")
    out = list(extract(read_tokens(path), CHAPTER, TABLE))
    return [i for i, _ in out if i], [r for _, r in out if r]


def test_extracts_each_junction_kind(tmp_path):
    found, rejected = items(tmp_path)
    by_pair = {(i["dcs_proposal"]["left"], i["dcs_proposal"]["right"]): i for i in found}
    assert set(by_pair) == {("namAmi", "asamam"), ("te", "api"), ("vane", "iha"), ("tasmE", "uktam")}
    yan = by_pair[("namAmi", "asamam")]
    assert (yan["kind"], yan["observed_junction"], yan["left_type"]) == ("within_token", "ya", "inflected")
    assert by_pair[("te", "api")]["kind"] == "across_whitespace" and by_pair[("te", "api")]["observed_junction"] == "e'"
    assert by_pair[("te", "api")]["dcs_proposal"]["right_upos"] == "PART"
    assert by_pair[("vane", "iha")]["surface"] == "vanaiha" and by_pair[("vane", "iha")]["vowel_pair"] == "e+i"
    assert by_pair[("tasmE", "uktam")]["observed_junction"] == "Au"
    assert all(i["reconstructed"] and i["dcs_in_table"] for i in found)
    assert "compound_internal" in rejected  # deva + indra
    # phale ime: nothing written changed, so it is not a fused junction
    assert not any(i["dcs_proposal"]["left_word"] == "Pale" for i in found)


def test_alignment_rejects_and_reports_ambiguity():
    assert align("cAtra", "ca", "atra") == (1, 2)
    assert align("tatatata", "ta", "ata") == "alignment_ambiguous"
    assert align("xyz", "ca", "atra") == "unaligned"
    assert align("Atra", "a", "atra") == "left_too_short"


def test_enumerator_always_offers_alternatives():
    splits = {(s["left"], s["right"]) for s in enumerate_splits("cAtra", TABLE, (1, 2))}
    assert {("ca", "atra"), ("ca", "Atra"), ("cA", "atra"), ("cA", "Atra")} <= splits
    hiatus = {(s["left"], s["right"]) for s in enumerate_splits("vanaiha", TABLE, (3, 5))}
    assert {("vane", "iha"), ("vano", "iha")} <= hiatus  # e or o before i: both give a + i
    assert ("te", "api") in {(s["left"], s["right"]) for s in enumerate_splits("te'pi", TABLE, (1, 3))}
    assert ("Pale", "ime") in {(s["left"], s["right"]) for s in enumerate_splits("Paleime", TABLE, (3, 5))}  # pragṛhya


def test_enumerator_does_not_read_the_rules():
    imports = [line for line in (ROOT / "src/panini/gold.py").read_text().splitlines() if line.startswith(("import", "from"))]
    assert not any("rules" in line or "candidates" in line for line in imports)


def test_dcs_normalisation_is_flagged(tmp_path):
    # DCS records te where the text has tava: the proposal is no sandhi analysis of tavaiva.
    path = tmp_path / "Fixture-0000-Fix, 1-2.conllu"
    path.write_text("\n".join(["# text = tavaiva", "# sent_id = 9", "1-2\ttavaiva\t_\t_\t_\t_\t_\t_\t_\t_",
                               word(1, "tava", "tvad", "PRON", "Case=Gen|Number=Sing", "te"),
                               word(2, "eva", "eva", "PART", "_", "eva"), ""]), encoding="utf-8")
    found = [i for i, _ in extract(read_tokens(path), CHAPTER, TABLE) if i]
    assert len(found) == 1 and found[0]["dcs_in_table"] is False


def test_extraction_needs_a_matching_rule_freeze(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import extract_gold_items as eg
    fixture = tmp_path / "Fixture-0000-Fix, 1-1.conllu"
    fixture.write_text(FIXTURE, encoding="utf-8")
    freeze = tmp_path / "rules_freeze.json"
    try:
        eg.run_extract(tmp_path / "out0", freeze, [str(fixture)])
        raise AssertionError("extracted without a freeze record")
    except SystemExit as e:
        assert "freeze the rules first" in str(e)
    rules = tmp_path / "rules.jsonl"
    rules.write_text((ROOT / "data/rules/development_sandhi.jsonl").read_text())
    record = {"rules": str(rules), "rules_sha256": eg.sha256(rules), "table": str(eg.TABLE), "table_sha256": eg.sha256(eg.TABLE)}
    freeze.write_text(json.dumps(record))
    report = eg.run_extract(tmp_path / "out1", freeze, [str(fixture)])
    assert report["items"] == 4 and report["by_kind"] == {"across_whitespace": 3, "within_token": 1}
    assert all(i["table_splits"] for i in map(json.loads, (tmp_path / "out1/items.jsonl").read_text().splitlines()))
    rules.write_text(rules.read_text() + "\n")
    try:
        eg.run_extract(tmp_path / "out2", freeze, [str(fixture)])
        raise AssertionError("extracted after the rules changed")
    except SystemExit as e:
        assert "changed since the freeze" in str(e)
