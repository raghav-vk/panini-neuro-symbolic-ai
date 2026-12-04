#!/usr/bin/env python3
"""H-M1 and H-M2 on dev: size M against size S, P-A (docs/PRETRAINING_PLAN.md section 8.1).

Each M seed is compared with the S encoder of the same seed, on the same dev items, with the linear
ranker linear_features_short_vowel and words scored alone. The interval is the source-group bootstrap
of amendment 0.9 (1,000 resamples, seed 1729) over the mean of the three per-seed differences.
A hypothesis holds if every per-seed difference is above 0 and the 95% interval excludes 0.
Words scored in their sentence, the label-free dev checks and training time are descriptive only.

Reads the saved predictions under runs/ (from runs/queue-size-M.sh and the 2026-11-02 S queue); the
test file is not read.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from compare_paired import exact_mcnemar
from panini.calibration import bootstrap

SEEDS = (7, 11, 19)
RANKER = "strict_right_lemma-linear_features_short_vowel-None-predictions.jsonl"
DEV = ROOT / "data/processed/dcs-silver-slp1-kosha-splits/strict_right_lemma/dev.jsonl"
ROWS = [  # name, run suffix, words scored alone, label, confirmatory
    ("H-M1", "nc-hp2", True, "kosha + neural, words scored alone (primary)", True),
    ("H-M2", "nc-hp1", True, "neural alone, words scored alone (secondary)", True),
    ("kosha + neural, in sentence", "ctx-hp2", False, "descriptive", False),
    ("neural alone, in sentence", "ctx-hp1", False, "descriptive", False),
]


def run_dir(runs, size, seed, suffix):
    # The S seed 7 dev runs predate the per-seed names (docs/RLCD_TRANSITION_PLAN.md).
    if size == "S" and seed == 7:
        return runs / f"final-{suffix}"
    return runs / f"eval-pretrain-{size}-PA-seed{seed}-{suffix}"


def encoder_of(d):
    data = json.loads((d / "results.json").read_text())["configuration"]["data"]
    return json.loads((ROOT / data / "manifest.json").read_text())["neural_lexicon"]


def correct(d, ids):
    rows = {r["example_id"]: r for r in map(json.loads, (d / RANKER).read_text().splitlines())}
    if set(rows) != set(ids):
        raise SystemExit(f"{d}: predictions do not cover exactly the dev items")
    return np.array([1.0 if rows[i]["correct"] else 0.0 for i in ids])


def compare(runs, suffix, alone, ids, clusters, resamples):
    per_seed, diffs = [], []
    for seed in SEEDS:
        m_dir, s_dir = run_dir(runs, "M", seed, suffix), run_dir(runs, "S", seed, suffix)
        m_enc, s_enc = encoder_of(m_dir), encoder_of(s_dir)
        for enc, size in ((m_enc, "M"), (s_enc, "S")):
            if f"pretrain-{size}-PA-seed{seed}/" not in enc["encoder"] or enc.get("context") is alone:
                raise SystemExit(f"unexpected encoder or context for {size} seed {seed} {suffix}: {enc}")
        m, s = correct(m_dir, ids), correct(s_dir, ids)
        wins, losses = int(((m == 1) & (s == 0)).sum()), int(((m == 0) & (s == 1)).sum())
        diffs.append(m - s)
        per_seed.append({"seed": seed, "M": float(m.mean()), "S": float(s.mean()), "diff": float((m - s).mean()),
                         "M_only_correct": wins, "S_only_correct": losses, "mcnemar_p": exact_mcnemar(wins, losses),
                         "M_encoder_sha256": m_enc["encoder_sha256"], "S_encoder_sha256": s_enc["encoder_sha256"]})
    seed_mean = np.stack(diffs).mean(0)
    ci = bootstrap(clusters, lambda idx: float(seed_mean[idx].mean()), resamples=resamples, seed=1729)
    return per_seed, float(np.mean([r["diff"] for r in per_seed])), ci


def pretrain_record(runs, size, seed):
    r = json.loads((runs / f"pretrain-{size}-PA-seed{seed}" / "pretrain.json").read_text())
    last = r["history"][-1]
    return {"seed": seed, "step": last["step"], "masked_byte_accuracy": last["dev"]["masked_byte_accuracy"],
            "disc_balanced_accuracy": last["dev"]["disc_balanced_accuracy"],
            "seconds": r["timing"]["seconds"], "seconds_per_step": r["timing"]["seconds_per_step_including_eval"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=Path, default=ROOT / "runs")
    p.add_argument("--resamples", type=int, default=1000)
    p.add_argument("--output", type=Path, default=ROOT / "reports/pretraining-v1/size_m_dev_decision.json")
    args = p.parse_args()
    dev = [json.loads(line) for line in DEV.read_text().splitlines()]
    ids, clusters = [r["example_id"] for r in dev], [r["source_group"] for r in dev]
    out = {"plan": "docs/PRETRAINING_PLAN.md section 8.1", "data": "dev (strict_right_lemma)", "items": len(ids),
           "source_groups": len(set(clusters)), "seeds": list(SEEDS), "ranker": "linear_features_short_vowel",
           "resamples": args.resamples, "bootstrap_seed": 1729, "rows": {}}
    for name, suffix, alone, label, confirmatory in ROWS:
        per_seed, mean, ci = compare(args.runs, suffix, alone, ids, clusters, args.resamples)
        row = {"label": label, "per_seed": per_seed, "mean_diff": mean, "ci95": ci}
        if confirmatory:
            row["all_per_seed_above_0"] = all(r["diff"] > 0 for r in per_seed)
            row["ci_excludes_0"] = ci[0] > 0 or ci[1] < 0
            row["holds"] = row["all_per_seed_above_0"] and ci[0] > 0
        out["rows"][name] = row
    out["label_free_and_timing"] = {size: [pretrain_record(args.runs, size, s) for s in SEEDS] for size in ("M", "S")}
    args.output.write_text(json.dumps(out, indent=2) + "\n")
    for name, row in out["rows"].items():
        print(f"{name}: mean {row['mean_diff']:+.4f}, 95% CI [{row['ci95'][0]:+.4f}, {row['ci95'][1]:+.4f}]"
              + (f", holds: {row['holds']}" if "holds" in row else ""))


if __name__ == "__main__":
    main()
