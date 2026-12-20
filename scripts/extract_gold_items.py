#!/usr/bin/env python3
"""Gold-set steps 2 and 5a (docs/GOLD_SET_PLAN.md section 10): freeze the rules, then extract reserve items.

  freeze   Record the rule inventory's SHA-256 and the git commit in data/gold/rules_freeze.json.
           Run once, after the rules PR is merged and before any reserve item is read. Refuses to overwrite.
  extract  Read ONLY the gold-reserve chapters and write every external vowel junction, with the
           rule-independent table splits, to a git-ignored folder. Refuses to run without a freeze record
           whose hash matches the rule file, so no rule can be drafted after reserve items were seen.

The items are sealed: they go to data/processed/gold-v1/ (git-ignored) and are never committed while
the set is open. Only aggregate counts (report.json) may be committed. Sampling is a separate step.

  .venv/bin/python scripts/extract_gold_items.py freeze --rules data/rules/development_sandhi_v2.jsonl
  .venv/bin/python scripts/extract_gold_items.py extract
"""

import argparse
import glob
import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from panini.dcs_conllu import chapter_id  # noqa: E402
from panini.gold import enumerate_splits, extract, load_table, read_tokens  # noqa: E402

FREEZE = ROOT / "data/gold/rules_freeze.json"
TABLE = ROOT / "data/gold/vowel_sandhi_table.json"
MANIFEST = ROOT / "reports/dcs-conllu/split_manifest.json"
CONLLU = ROOT / "data/external/dcs-conllu/dcs/data/conllu/files"
OUTPUT = ROOT / "data/processed/gold-v1"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze(rules, path=FREEZE):
    if path.exists():
        raise SystemExit(f"{path} exists; the rules are already frozen. A change needs a new amendment.")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", str(rules)], cwd=ROOT, capture_output=True, text=True).stdout
    if dirty:
        raise SystemExit(f"{rules} has uncommitted changes; commit and merge the rules first")
    record = {"rules": str(Path(rules).resolve().relative_to(ROOT)), "rules_sha256": sha256(rules),
              "table": str(TABLE.relative_to(ROOT)), "table_sha256": sha256(TABLE), "commit": commit,
              "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "plan": "docs/GOLD_SET_PLAN.md section 4: frozen before any reserve item is read"}
    path.write_text(json.dumps(record, indent=2) + "\n")
    print(f"froze {record['rules']} ({record['rules_sha256'][:12]}) at {commit[:7]}")


def check_freeze(path=FREEZE):
    if not path.exists():
        raise SystemExit(f"no {path.name}: freeze the rules first (docs/GOLD_SET_PLAN.md section 4)")
    record = json.loads(path.read_text())
    for key in ("rules", "table"):
        if sha256(ROOT / record[key]) != record[f"{key}_sha256"]:
            raise SystemExit(f"{record[key]} changed since the freeze; a change needs a new amendment")
    return record


def reserve_files(manifest=MANIFEST, conllu=CONLLU):
    chapters = set(json.loads(Path(manifest).read_text())["gold_reserve"]["chapters"])
    files = [f for f in sorted(glob.glob(str(conllu / "**/*.conllu"), recursive=True)) if chapter_id(f) in chapters]
    if {chapter_id(f) for f in files} != chapters:
        raise SystemExit("not every reserve chapter was found; check the pinned DCS checkout")
    return files


def run_extract(output=OUTPUT, freeze_path=FREEZE, files=None):
    record = check_freeze(freeze_path)
    output.mkdir(parents=True, exist_ok=False)
    table = load_table(TABLE)
    items, rejected, files = [], Counter(), files if files is not None else reserve_files()
    for f in files:
        chapter = {"chapter_id": chapter_id(f), "text": Path(f).parent.name}
        for item, reason in extract(read_tokens(f), chapter, table):
            if reason:
                rejected[reason] += 1
                continue
            item["table_splits"] = enumerate_splits(item["surface"], table, item["junction"])
            items.append(item)
    text = "".join(json.dumps(i, ensure_ascii=False, sort_keys=True) + "\n" for i in items)
    (output / "items.jsonl").write_text(text, encoding="utf-8")
    count = lambda key: dict(Counter(key(i) for i in items).most_common())
    report = {"freeze": record, "chapters": len(files), "items": len(items), "items_sha256": hashlib.sha256(text.encode()).hexdigest(),
              "rejected": dict(rejected), "by_kind": count(lambda i: i["kind"]), "by_left_type": count(lambda i: i["left_type"]),
              "by_text": count(lambda i: i["text"]), "by_vowel_pair": count(lambda i: i["vowel_pair"]),
              "dcs_in_table": count(lambda i: i["dcs_in_table"]), "reconstructed": count(lambda i: i["reconstructed"])}
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(items)} items from {len(files)} reserve chapters -> {output}")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--rules", type=Path, required=True)
    e = sub.add_parser("extract")
    e.add_argument("--output", type=Path, default=OUTPUT)
    args = p.parse_args()
    if args.command == "freeze":
        freeze(args.rules)
    else:
        run_extract(args.output)


if __name__ == "__main__":
    main()
