"""The data-efficiency and ablation runner (docs/DATA_EFFICIENCY_ABLATION_PLAN.md), on synthetic data."""

import hashlib
import json
import random
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_data_efficiency as de  # noqa: E402

RULES = ["SDH-001", "SDH-002", "SDH-003"]


def row(i, part):
    rng = random.Random(f"{part}{i}")
    gold = rng.randrange(3)
    candidates = []
    for k in range(3):
        rule = RULES[(i + k) % 3]
        candidates.append({"left": f"l{i}{k}", "right": f"r{i % 7}{k}", "kosha_left": k == gold, "kosha_right": rng.random() < 0.5,
                           "neural_left": -0.1 if k == gold else -3.0, "neural_right": -rng.random(),
                           "proofs": [{"rule_id": rule, "output": f"s{part}{i}"}]})
    return {"example_id": f"{part}-{i}", "surface": f"s{part}{i}", "source_sentence": f"{part}-sent-{i // 2}",
            "source_group": f"{part}-g{i // 2}", "gold_indices": [gold], "rule_id": candidates[gold]["proofs"][0]["rule_id"],
            "left": candidates[gold]["left"], "right": candidates[gold]["right"], "context": "ctx", "family": "f",
            "candidates": candidates}


def write_folder(root, folder, splits):
    base = root / folder
    manifest = {"rules": RULES, "splits": {}, "neural_lexicon": {"encoder_sha256": "x"}}
    for split, parts in splits.items():
        (base / split).mkdir(parents=True)
        manifest["splits"][split] = {"file_sha256": {}}
        for part, rows in parts.items():
            text = "".join(json.dumps(r) + "\n" for r in rows)
            (base / split / f"{part}.jsonl").write_text(text)
            manifest["splits"][split]["file_sha256"][part] = hashlib.sha256(text.encode()).hexdigest()
    (base / "manifest.json").write_text(json.dumps(manifest))


def synthetic_root(root):
    train, dev = [row(i, "train") for i in range(40)], [row(i, "dev") for i in range(12)]
    random_train = [row(i, "rand") for i in range(30)] + dev[:3]  # three dev items leak into the random split
    write_folder(root, de.KOSHA_DATA, {de.SPLIT: {"train": train, "dev": dev}, "source_random": {"train": random_train}})
    for e in de.ENCODERS:
        write_folder(root, de.NEURAL_DATA.format(e), {de.SPLIT: {"train": train, "dev": dev}})


class Sampling(unittest.TestCase):
    def test_subsets_are_nested_deterministic_and_seeded(self):
        rows = [{"example_id": str(i)} for i in range(100)]
        a10, a30 = de.subset(rows, 10, 7), de.subset(rows, 30, 7)
        self.assertEqual(a10, a30[:10])
        self.assertEqual(a10, de.subset(list(reversed(rows)), 10, 7))
        self.assertNotEqual({r["example_id"] for r in a10}, {r["example_id"] for r in de.subset(rows, 10, 11)})
        self.assertEqual(len(de.subset(rows, None, 7)), 100)

    def test_randomised_rules_keep_forms_and_are_reproducible(self):
        rows = [row(i, "train") for i in range(20)]
        out = de.randomise_rules(rows, 7, RULES, train=True)
        self.assertEqual(out, de.randomise_rules(rows, 7, RULES, train=True))
        changed = 0
        for before, after in zip(rows, out):
            for c0, c1 in zip(before["candidates"], after["candidates"]):
                self.assertEqual((c0["left"], c0["right"], c0["proofs"][0]["output"]),
                                 (c1["left"], c1["right"], c1["proofs"][0]["output"]))
                self.assertIn(c1["proofs"][0]["rule_id"], RULES)
                changed += c0["proofs"][0]["rule_id"] != c1["proofs"][0]["rule_id"]
            self.assertEqual(after["rule_id"], after["candidates"][after["gold_indices"][0]]["proofs"][0]["rule_id"])
        self.assertGreater(changed, 0)
        self.assertEqual(rows[0]["candidates"][0]["proofs"][0]["rule_id"], row(0, "train")["candidates"][0]["proofs"][0]["rule_id"])
        dev = de.randomise_rules(rows, 7, RULES, train=False)
        self.assertEqual([r["rule_id"] for r in dev], [r["rule_id"] for r in rows])  # dev gold rule is not model input

    def test_leakage_filter_drops_shared_examples_surfaces_and_sentences(self):
        dev = [row(i, "dev") for i in range(4)]
        same_sentence = {**row(99, "x"), "source_sentence": dev[0]["source_sentence"]}
        same_surface = {**row(98, "x"), "surface": dev[1]["surface"]}
        kept = de.leakage_filter([dev[2], same_sentence, same_surface, row(97, "x")], dev)
        self.assertEqual([r["example_id"] for r in kept], ["x-97"])


class Plan(unittest.TestCase):
    def test_plan_matches_the_pre_registration(self):
        jobs = de.plan()
        self.assertEqual(len(jobs), 260)
        self.assertEqual(len({j["id"] for j in jobs}), 260)
        transformer = [j for j in jobs if j["system"] == "T"]
        self.assertEqual(len(transformer), 45)
        self.assertTrue(all(j["size"] is None for j in jobs if j["group"] == "ablation"))

    def test_test_and_mixed_files_are_refused(self):
        with TemporaryDirectory() as tmp:
            for part in ("test", "mixed"):
                with self.assertRaises(ValueError):
                    de.load(Path(tmp), de.SPLIT, part)

    def test_hash_mismatch_stops(self):
        with TemporaryDirectory() as tmp:
            synthetic_root(Path(tmp))
            path = Path(tmp) / de.KOSHA_DATA / de.SPLIT / "dev.jsonl"
            path.write_text(path.read_text() + "\n")
            with self.assertRaises(SystemExit):
                de.load(Path(tmp) / de.KOSHA_DATA, de.SPLIT, "dev")


class EndToEnd(unittest.TestCase):
    def test_every_condition_runs_and_reports(self):
        try:
            import torch  # noqa: F401
        except ImportError:  # the CPU training job runs this test; the plain test job has no torch
            self.skipTest("needs torch")
        tiny = {"epochs": 1, "width": 8, "layers": 1, "heads": 2, "max_length": 64, "pooling": "mean",
                "external_lexicon": True, "boundary_vowel_feature": True, "device": "cpu"}
        with TemporaryDirectory() as tmp, mock.patch.object(de, "SIZES", (10, None)), \
                mock.patch.object(de, "SEEDS", (7, 11)), mock.patch.object(de, "MATCHED", 20), \
                mock.patch.object(de, "E1_SIZE", 10), mock.patch.object(de, "E2_SIZE", 10), \
                mock.patch.object(de, "RESAMPLES", 50):
            root = Path(tmp)
            synthetic_root(root)
            data = de.Data(root)
            runs = [de.execute(j, data, tiny) for j in de.plan()]
            by_id = {r["id"]: r for r in runs}
            self.assertEqual(by_id["curve-R-K-none-n10-s7-e-"]["train_examples"], 10)
            self.assertEqual(by_id["ablation-R-K-A-S-all-nall-s7-e-"]["train_examples"], 30)  # 3 leaked rows dropped
            self.assertEqual(by_id["ablation-T-A-S-matched-nall-s7-e-"]["train_examples"], 20)
            result = de.report(runs, data, root / "out", {"plan": "test"})
            self.assertEqual(set(result["expectations"]), {"E1", "E2", "E3", "E4", "E5", "E6"})
            for e in result["expectations"].values():
                self.assertIsInstance(e["met"], bool)
            self.assertIn("Expectations Stated in Advance", (root / "out" / "SUMMARY.md").read_text())
            self.assertTrue((root / "out" / "learning_curves.svg").read_text().startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
