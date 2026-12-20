#!/usr/bin/env python3
"""Rule coverage of attested vowel junctions in DCS CoNLL-U, on the stage 3 TRAIN chapters only.

For every two-component multiword token whose left component is not a compound member and whose
pre-sandhi forms (Unsandhied) meet vowel to vowel, checks whether a rule inventory derives the attested
junction: the left word plus the right word's first two letters must be a prefix of the attested
surface. The right word's own end is left out because it can change before the next word.

Never reads the gold-reserve chapters or the stage 3 dev and test chapters
(reports/dcs-conllu/split_manifest.json). Dual left words ending in e, ī or ū get the left_pragrhya tag
from DCS morphology (1.1.11).

  .venv/bin/python scripts/audit_rule_coverage.py --output reports/rules-v2/coverage.json
"""

import argparse
import glob
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from panini.candidates import forward  # noqa: E402
from panini.dcs_conllu import chapter_id, feats  # noqa: E402
from panini.rules import load_rules  # noqa: E402
from panini.translit import iast_to_slp1  # noqa: E402

VOWELS = set("aAiIuUfFxXeEoO")
FAMILY = {"e": "e", "o": "o", "E": "ai", "O": "au"}


def banned_chapters(manifest):
    m = json.loads(Path(manifest).read_text())
    return set(m["gold_reserve"]["chapters"]) | {c for part in m["evaluation"].values() for c in part["chapters"]}


def junctions(path):
    """(left, right, surface, left_feats) for each eligible two-component multiword token."""
    mwt = None
    for line in Path(path).open(encoding="utf-8"):
        cols = line.rstrip("\n").split("\t")
        if len(cols) < 10 or not cols[0][:1].isdigit():
            continue
        if "-" in cols[0]:
            a, b = map(int, cols[0].split("-"))
            mwt = [b - a + 1, iast_to_slp1(cols[1]), []]
            continue
        if mwt is None:
            continue
        mwt[2].append((iast_to_slp1(feats(cols[9]).get("Unsandhied", cols[1])), feats(cols[5])))
        if len(mwt[2]) == mwt[0]:
            if mwt[0] == 2:
                (left, lf), (right, _) = mwt[2]
                if left and right and left[-1] in VOWELS and right[0] in VOWELS and lf.get("Case") != "Cpd":
                    yield left, right, mwt[1], lf
            mwt = None


def covered(rules, left, right, surface, tags):
    return any(surface.startswith(t.output) for t in forward(rules, left, right[:2], tags))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--conllu", type=Path, default=ROOT / "data/external/dcs-conllu/dcs/data/conllu/files")
    p.add_argument("--manifest", type=Path, default=ROOT / "reports/dcs-conllu/split_manifest.json")
    p.add_argument("--rules", nargs="+", type=Path,
                   default=[ROOT / "data/rules/development_sandhi.jsonl", ROOT / "data/rules/development_sandhi_v2.jsonl"])
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    inventories = {path.name: load_rules(path) for path in args.rules}
    banned = banned_chapters(args.manifest)
    stats, misses, chapters = defaultdict(Counter), defaultdict(Counter), 0
    for f in sorted(glob.glob(str(args.conllu / "**/*.conllu"), recursive=True)):
        if chapter_id(f) in banned:
            continue
        chapters += 1
        for left, right, surface, lf in junctions(f):
            dual = lf.get("Number") == "Dual" and left[-1] in "eIU"
            tags = ("pada_boundary", "left_pragrhya") if dual else ("pada_boundary",)
            family = FAMILY.get(left[-1], "a/i/u/ṛ") + (" (dual)" if dual else "")
            stats[family]["junctions"] += 1
            for name, rules in inventories.items():
                ok = covered(rules, left, right, surface, tags)
                stats[family][name] += ok
                if not ok and name == args.rules[-1].name:
                    misses[family][f"{left} + {right} = {surface}"] += 1
    out = {"chapters_read": chapters, "excluded": "gold reserve and stage 3 dev/test chapters",
           "families": {k: {"junctions": c["junctions"], **{n: c[n] / c["junctions"] for n in inventories}}
                        for k, c in sorted(stats.items(), key=lambda x: -x[1]["junctions"])},
           "uncovered_examples": {k: c.most_common(25) for k, c in misses.items()}}
    text = json.dumps(out, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    for k, v in out["families"].items():
        print(f"{k:16} {v['junctions']:7} " + "  ".join(f"{n} {v[n]:.3f}" for n in inventories))


if __name__ == "__main__":
    main()
