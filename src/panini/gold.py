"""Gold-set item extraction and rule-independent candidate enumeration (docs/GOLD_SET_PLAN.md, steps 3 and 4).

Nothing here consults data/rules. The extractor reads the fused junction from the attested surface and
the pre-sandhi words from DCS (`Unsandhied`), so rule coverage of the gold set stays a measurement. The
enumerator uses its own vowel-sandhi table (data/gold/vowel_sandhi_table.json).

Gold pairs are stated in surface terms, like ranker candidates: `left` is the item surface up to the
junction plus the left word's final vowel, and `right` is the right word's initial vowel plus the rest of
the item surface. Earlier and later junctions in the same token stay as written.
"""

import json
import unicodedata
from pathlib import Path

from panini.dcs_conllu import feats
from panini.translit import SLP1_VOWELS, iast_hiatus_ambiguous, iast_to_slp1

JUNCTION_LETTERS = SLP1_VOWELS | set("yvr'")
LEFT_ANCHOR, RIGHT_ANCHOR, MAX_JUNCTION = 3, 2, 3
INFLECTION = ("Case", "VerbForm", "Person")


def read_tokens(path):
    """Sentences of one .conllu chapter, keeping multiword tokens: [{sent_id, text, tokens: [token]}].

    A token is {surface (IAST), words: [{form, iast, lemma, upos, feats, reconstructed}]}. form is the
    SLP1 pre-sandhi form (`Unsandhied`), falling back to the written form.
    """
    sentences, current, mwt = [], None, None
    for line in Path(path).open(encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("# text = "):
            current, mwt = {"text": unicodedata.normalize("NFC", line[9:]), "sent_id": None, "tokens": []}, None
            sentences.append(current)
        elif line.startswith("# sent_id = ") and current is not None:
            current["sent_id"] = line[12:]
        elif line[:1].isdigit() and current is not None:
            cols = line.split("\t")
            if len(cols) < 10:
                continue
            if "-" in cols[0]:
                a, b = map(int, cols[0].split("-"))
                mwt = {"surface": unicodedata.normalize("NFC", cols[1]), "words": [], "last": b}
                current["tokens"].append(mwt)
                continue
            misc, i = feats(cols[9]), int(cols[0])
            unsandhied = unicodedata.normalize("NFC", misc.get("Unsandhied", cols[1]))
            word = {"form": iast_to_slp1(unsandhied), "iast": unsandhied, "lemma": iast_to_slp1(cols[2]), "upos": cols[3],
                    "feats": feats(cols[5]), "reconstructed": misc.get("UnsandhiedReconstructed") == "True"}
            if mwt is not None and i <= mwt["last"]:
                mwt["words"].append(word)
            else:
                mwt = None
                current["tokens"].append({"surface": unicodedata.normalize("NFC", cols[1]), "words": [word]})
    for s in sentences:
        for t in s["tokens"]:
            t.pop("last", None)
    return sentences


def inflected(word):
    f = word["feats"]
    return f.get("Case") != "Cpd" and any(k in f for k in INFLECTION)


def align(surface, left, right, lo=0, hi=None):
    """(start, end) of the fused junction of left + right in surface, or a rejection reason.

    The left word's last letters before its final vowel must end at start, the right word's letters after
    its initial vowel must begin at end, and only vowels, y, v, r or avagraha may lie between. A unique
    position in [lo, hi] is required; more than one is "alignment_ambiguous".
    """
    stem, rest = left[:-1][-LEFT_ANCHOR:], right[1:][:RIGHT_ANCHOR]
    if not stem:
        return "left_too_short"
    if not rest:
        return "right_too_short"
    hi = len(surface) if hi is None else min(hi, len(surface))
    found = []
    for start in range(max(lo, len(stem)), hi + 1):
        if surface[start - len(stem):start] != stem:
            continue
        for end in range(start + 1, min(start + MAX_JUNCTION, len(surface)) + 1):
            if all(ch in JUNCTION_LETTERS for ch in surface[start:end]) and surface[end:end + len(rest)] == rest:
                found.append((start, end))
    if not found:
        return "unaligned"
    if len(found) > 1:
        return "alignment_ambiguous"
    return found[0]


def _item(sentence, chapter, kind, surface_iast, surface, start, end, lw, rw, index, table):
    left, right = surface[:start] + lw["form"][-1], rw["form"][0] + surface[end:]
    in_table = None if table is None else any(
        (s["left"], s["right"]) == (left, right) for s in enumerate_splits(surface, table, (start, end)))
    return {
        "item_id": f"GOLD-{chapter['chapter_id']}-{sentence['sent_id']}-{index}",
        "chapter_id": chapter["chapter_id"], "text": chapter["text"], "sent_id": sentence["sent_id"],
        "sentence_iast": sentence["text"], "kind": kind, "surface_iast": surface_iast, "surface": surface,
        "junction": [start, end], "observed_junction": surface[start:end],
        "vowel_pair": lw["form"][-1] + "+" + rw["form"][0],
        "dcs_proposal": {"left": left, "right": right, "left_word": lw["form"], "right_word": rw["form"],
                         "left_lemma": lw["lemma"], "right_lemma": rw["lemma"],
                         "left_morphology": lw["feats"], "right_morphology": rw["feats"],
                         "left_upos": lw["upos"], "right_upos": rw["upos"]},
        "left_type": "inflected" if inflected(lw) else "indeclinable",
        "reconstructed": lw["reconstructed"] or rw["reconstructed"],
        "hiatus_ambiguous": iast_hiatus_ambiguous(surface_iast),
        "left_dual": lw["feats"].get("Number") == "Dual",
        # False where the DCS proposal is no vowel-sandhi analysis of the surface, as when DCS records te
        # for written tava: reviewers should reject it and type the split.
        "dcs_in_table": in_table,
    }


def extract(sentences, chapter, table=None):
    """Yield (item, None) or (None, rejection reason) for every external vowel junction of one chapter.

    chapter: {chapter_id, text}. Two kinds: inside a multiword token, between components whose left one
    is not a compound member; and across whitespace, where the left word's final or the right word's
    initial is written changed. With table, each item records whether the DCS proposal is one of the
    table's splits (dcs_in_table).
    """
    for sentence in sentences:
        tokens, index = sentence["tokens"], 0
        for t, token in enumerate(tokens):
            words, surface = token["words"], iast_to_slp1(token["surface"])
            cursor = 0
            for k in range(len(words) - 1):
                lw, rw = words[k], words[k + 1]
                if not (lw["form"] and rw["form"] and lw["form"][-1] in SLP1_VOWELS and rw["form"][0] in SLP1_VOWELS):
                    continue
                if lw["feats"].get("Case") == "Cpd":
                    yield None, "compound_internal"
                    continue
                found = align(surface, lw["form"], rw["form"], lo=cursor)
                if isinstance(found, str):
                    yield None, found
                    continue
                cursor = found[1]
                index += 1
                yield _item(sentence, chapter, "within_token", token["surface"], surface, *found, lw, rw, index, table), None
            if t + 1 == len(tokens):
                continue
            nxt = tokens[t + 1]
            lw, rw = words[-1], nxt["words"][0]
            if not (lw["form"] and rw["form"] and lw["form"][-1] in SLP1_VOWELS and rw["form"][0] in SLP1_VOWELS):
                continue
            a, b = surface, iast_to_slp1(nxt["surface"])
            if a.endswith(lw["form"][-1]) and b.startswith(rw["form"][0]):
                continue  # nothing written changed: hiatus or pragṛhya, not a fused junction
            if lw["feats"].get("Case") == "Cpd":
                yield None, "compound_internal"
                continue
            joined = a + b
            found = align(joined, lw["form"], rw["form"], lo=max(0, len(a) - MAX_JUNCTION), hi=len(a) + 1)
            if isinstance(found, str):
                yield None, found
                continue
            index += 1
            yield _item(sentence, chapter, "across_whitespace", token["surface"] + " " + nxt["surface"], joined, *found,
                        lw, rw, index, table), None


def load_table(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))["entries"]


def enumerate_splits(surface, table, junction=None):
    """Every (left, right) whose final and initial vowel could give the letters at a position, per the table.

    junction: (start, end) limits the search to positions overlapping the observed junction. Each split
    records the table entries that support it, under "source": "table".
    """
    out = {}
    for n, entry in enumerate(table):
        keep_left = entry.get("left_kept", False)
        for lv in entry["left"]:
            for rv in entry["right"]:
                middle = (lv if keep_left else "") + entry["output"] + (rv if entry["right_kept"] else "")
                for pos in range(len(surface) - len(middle) + 1):
                    if surface[pos:pos + len(middle)] != middle:
                        continue
                    if junction and not (pos <= junction[1] and pos + len(middle) >= junction[0]):
                        continue
                    left, right = surface[:pos] + lv, rv + surface[pos + len(middle):]
                    if len(left) < 2 or len(right) < 2:
                        continue
                    out.setdefault((left, right), set()).add(n)
    return [{"left": left, "right": right, "source": "table", "table_entries": sorted(entries)}
            for (left, right), entries in sorted(out.items())]
