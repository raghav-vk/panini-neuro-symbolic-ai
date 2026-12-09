#!/usr/bin/env python3
"""Data-efficiency curves and ablations on dev (docs/DATA_EFFICIENCY_ABLATION_PLAN.md, amendment 0.11).

Runs every condition of plan section 4, then writes the tables and the E1 to E6 verdicts of section 5.
Never reads a test or mixed file. Each run is saved as it finishes under --runs, so an interrupted
run resumes where it stopped; --analyse-only rebuilds the report from the saved runs.

  .venv/bin/python scripts/run_data_efficiency.py --dry-run     # list the runs, read no data
  .venv/bin/python scripts/run_data_efficiency.py               # run everything, then report
"""

import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SPLIT = "strict_right_lemma"
SIZES = (250, 1000, 5000, None)  # None: the whole training split
SEEDS = (7, 11, 19, 23, 29)
ENCODERS = (7, 11, 19)
NEURAL_DATA = "data/processed/neural-pretrain-M-PA-seed{}-nc"
KOSHA_DATA = "data/processed/dcs-silver-slp1-kosha-splits"
TRANSFORMER = {"epochs": 3, "width": 64, "layers": 2, "heads": 4, "max_length": 300, "pooling": "mean",
               "external_lexicon": True, "boundary_vowel_feature": True, "device": "cpu"}
GATE = 0.95
RESAMPLES, BOOTSTRAP_SEED = 1000, 1729
MARGIN = 0.010  # E1 non-inferiority margin, that of T-P1
MATCHED = 9066  # A-S size-matched variant: the size of the strict training split
E1_SIZE, E2_SIZE = 1000, 250  # the small training sizes named by E1 and E2


# --- data -----------------------------------------------------------------------------------------

def load(data, split, part):
    """Rows of one split file, after checking its SHA-256 against the folder's manifest."""
    if part not in ("train", "dev"):
        raise ValueError(f"{part}: this study reads train and dev only")
    path = data / split / f"{part}.jsonl"
    expected = json.loads((data / "manifest.json").read_text())["splits"][split]["file_sha256"][part]
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"{path}: SHA-256 {actual} does not match the manifest ({expected})")
    return [json.loads(line) for line in path.read_text().splitlines()], actual


def subset(rows, n, seed):
    """The first n rows by SHA-256 of "{seed}:{example_id}": nested within a seed, different across seeds.

    n None keeps every row in file order, so the whole-split runs reproduce the recorded dev results.
    """
    if n is None:
        return list(rows)
    return sorted(rows, key=lambda r: hashlib.sha256(f"{seed}:{r['example_id']}".encode()).hexdigest())[:n]


def randomise_rules(rows, seed, rules, train):
    """A-X: each candidate's proof rule identifiers become one rule drawn uniformly, per candidate.

    Candidate forms are unchanged. A training row's gold rule is taken from its first gold candidate.
    """
    rules = sorted(rules)
    out = []
    for r in rows:
        candidates = []
        for i, c in enumerate(r["candidates"]):
            h = int(hashlib.sha256(f"{seed}:{r['example_id']}:{i}".encode()).hexdigest(), 16)
            rule = rules[h % len(rules)]
            candidates.append({**c, "proofs": [{**p, "rule_id": rule} for p in c["proofs"]]})
        row = {**r, "candidates": candidates}
        if train and r["gold_indices"]:
            row["rule_id"] = candidates[r["gold_indices"][0]]["proofs"][0]["rule_id"]
        out.append(row)
    return out


def leakage_filter(train, dev):
    """A-S: drop random-split training rows that share an example, surface or source sentence with dev."""
    ids, surfaces = {r["example_id"] for r in dev}, {r["surface"] for r in dev}
    sentences = {r["source_sentence"] for r in dev}
    return [r for r in train if r["example_id"] not in ids and r["surface"] not in surfaces
            and r["source_sentence"] not in sentences]


# --- the run list (plan section 4) ----------------------------------------------------------------

def job(group, system, seed, size=None, encoder=None, ablation=None):
    name = "-".join(str(x) for x in (group, system, ablation or "none", f"n{size or 'all'}", f"s{seed}",
                                     f"e{encoder}" if encoder else "e-"))
    return {"id": name, "group": group, "system": system, "seed": seed, "size": size, "encoder": encoder,
            "ablation": ablation}


def plan():
    jobs = []
    for size in SIZES:
        for s in SEEDS:
            jobs += [job("curve", "F", s, size), job("curve", "R-K", s, size), job("curve", "T", s, size)]
            jobs += [job("curve", sys_, s, size, e) for sys_ in ("R-N", "R-KN") for e in ENCODERS]
    for s in SEEDS:
        jobs += [job("ablation", "R-KN", s, None, e, a) for a in ("A-R", "A-X", "A-L") for e in ENCODERS]
        jobs += [job("ablation", "T", s, None, None, a) for a in ("A-R", "A-X", "A-C")]
        jobs += [job("ablation", sys_, s, None, None, a) for sys_ in ("R-K", "T") for a in ("A-S-all", "A-S-matched")]
    return jobs


# --- running --------------------------------------------------------------------------------------

class Data:
    """Loads each file once, checking hashes; never touches test or mixed."""

    def __init__(self, root=ROOT):
        self.root, self.cache, self.hashes = root, {}, {}

    def get(self, folder, split, part):
        key = (folder, split, part)
        if key not in self.cache:
            rows, sha = load(self.root / folder, split, part)
            self.cache[key], self.hashes["/".join(key)] = rows, sha
        return self.cache[key]

    def rules(self):
        return json.loads((self.root / KOSHA_DATA / "manifest.json").read_text())["rules"]


def inputs(j, data):
    """(train, dev) rows for one job, after sampling and the ablation's data change."""
    folder = NEURAL_DATA.format(j["encoder"]) if j["encoder"] else KOSHA_DATA
    dev = data.get(folder, SPLIT, "dev")
    if j["ablation"] in ("A-S-all", "A-S-matched"):
        train = leakage_filter(data.get(KOSHA_DATA, "source_random", "train"), data.get(KOSHA_DATA, SPLIT, "dev"))
        train = subset(train, MATCHED if j["ablation"] == "A-S-matched" else None, j["seed"])
    else:
        train = subset(data.get(folder, SPLIT, "train"), j["size"], j["seed"])
    if j["ablation"] == "A-X":
        rules = data.rules()
        train, dev = randomise_rules(train, j["seed"], rules, True), randomise_rules(dev, j["seed"], rules, False)
    return train, dev


def execute(j, data, transformer=TRANSFORMER):
    from panini.ranking import Baseline, LinearBaseline, metrics, predict_neural, train_neural
    train, dev = inputs(j, data)
    start, info = time.perf_counter(), {}
    use_rules = j["ablation"] != "A-R"
    if j["system"] == "F":
        model = Baseline("frequency_short_vowel", train)
        scores = [model.score(r) for r in dev]
    elif j["system"] in ("R-K", "R-N", "R-KN"):
        model = LinearBaseline(train, external=j["system"] != "R-N", seed=j["seed"], neural=j["system"] != "R-K",
                               use_rules=use_rules, use_counts=j["ablation"] != "A-L")
        scores = [model.score(r) for r in dev]
    else:
        context = j["ablation"] != "A-C"
        model, info = train_neural(train, dev, seed=j["seed"], use_rules=use_rules, use_context=context, **transformer)
        scores = predict_neural(model, dev, use_rules, context)
        info = {k: v for k, v in info.items() if k in ("history", "best_dev_top1", "parameters")}
    seconds = time.perf_counter() - start
    report, predictions = metrics(dev, scores)
    gate, _ = metrics(dev, scores, GATE)
    return {**j, "train_examples": len(train), "dev_examples": len(dev), "seconds": seconds,
            "top1": report["top1"], "top1_tie_averaged": report["top1_tie_averaged"],
            "gate_coverage": 1 - gate["abstention_rate"], "gate_accuracy": gate["accepted_accuracy"], **info,
            "correct": {p["example_id"]: bool(p["correct"]) for p in predictions}}


# --- analysis (plan section 5) --------------------------------------------------------------------

def select(runs, group, system, size=None, ablation=None):
    return [r for r in runs if r["group"] == group and r["system"] == system and r["size"] == size
            and r["ablation"] == ablation]


def pair_key(r, by_encoder):
    return (r["seed"], r["encoder"]) if by_encoder else r["seed"]


def item_diff(a_runs, b_runs, ids):
    """Mean over runs of a − b per item. Runs pair by seed, and by encoder when both sides have one."""
    import numpy as np
    by_encoder = all(r["encoder"] for r in a_runs + b_runs)
    b_index = {pair_key(r, by_encoder): r for r in b_runs}
    rows = []
    for a in a_runs:
        b = b_index[pair_key(a, by_encoder)]
        rows.append([float(a["correct"][i]) - float(b["correct"][i]) for i in ids])
    if len(rows) != len(a_runs) or not rows:
        raise ValueError("unpaired runs")
    return np.array(rows).mean(0)


def interval(values, clusters):
    from panini.calibration import bootstrap
    return bootstrap(clusters, lambda idx: float(values[idx].mean()), resamples=RESAMPLES, seed=BOOTSTRAP_SEED)


def difference(a_runs, b_runs, ids, clusters):
    d = item_diff(a_runs, b_runs, ids)
    return {"mean": float(d.mean()), "ci95": interval(d, clusters), "runs": [len(a_runs), len(b_runs)]}


def contrast(a1, b1, a2, b2, ids, clusters):
    d = item_diff(a1, b1, ids) - item_diff(a2, b2, ids)
    return {"mean": float(d.mean()), "ci95": interval(d, clusters)}


def verdict(stat, sign, lower=None):
    lo, hi = stat["ci95"]
    met = lo > lower if lower is not None else (lo > 0 if sign > 0 else hi < 0)
    return {**stat, "met": bool(met)}


def expectations(runs, ids, clusters):
    c = lambda system, size=None: select(runs, "curve", system, size)
    a = lambda system, ablation: select(runs, "ablation", system, None, ablation)
    out = {"E1": {"comparison": f"R-KN({E1_SIZE:,}) − R-K(all), non-inferiority margin {MARGIN}",
                  **verdict(difference(c("R-KN", E1_SIZE), _broadcast(c("R-K"), c("R-KN", E1_SIZE)), ids, clusters), +1, -MARGIN)}}
    out["E2"] = {"comparison": f"[R-KN − R-K]({E2_SIZE}) − [R-KN − R-K](all)",
                 **verdict(contrast(c("R-KN", E2_SIZE), _broadcast(c("R-K", E2_SIZE), c("R-KN", E2_SIZE)),
                                    c("R-KN"), _broadcast(c("R-K"), c("R-KN")), ids, clusters), +1)}
    out["E3"] = {"comparison": "T(n) − R-K(n), every n", "per_size": {}}
    for size in SIZES:
        out["E3"]["per_size"][str(size or "all")] = verdict(difference(c("T", size), c("R-K", size), ids, clusters), -1)
    out["E3"]["met"] = all(v["met"] for v in out["E3"]["per_size"].values())
    out["E4"] = {"comparison": "ablation − none, for A-R and A-X, R-KN and T", "parts": {}}
    for system in ("R-KN", "T"):
        for ab in ("A-R", "A-X"):
            out["E4"]["parts"][f"{system} {ab}"] = verdict(difference(a(system, ab), c(system), ids, clusters), -1)
    out["E4"]["met"] = all(v["met"] for v in out["E4"]["parts"].values())
    out["E5"] = {"comparison": "T A-C − T", **verdict(difference(a("T", "A-C"), c("T"), ids, clusters), -1)}
    out["E6"] = {"comparison": "A-S (9,066 rows) − strict training, R-K and T", "parts": {}}
    for system in ("R-K", "T"):
        out["E6"]["parts"][system] = verdict(difference(a(system, "A-S-matched"), c(system), ids, clusters), +1)
    out["E6"]["met"] = all(v["met"] for v in out["E6"]["parts"].values())
    return out


def _broadcast(reference, like):
    """R-K has no encoder; give each paired R-N/R-KN run its R-K run of the same seed."""
    by_seed = {r["seed"]: r for r in reference}
    return [{**by_seed[r["seed"]], "encoder": r["encoder"]} for r in like]


def ablation_rows(runs, ids, clusters):
    rows = []
    for system, ablations in (("R-KN", ("A-R", "A-X", "A-L")), ("T", ("A-R", "A-X", "A-C")),
                              ("R-K", ("A-S-all", "A-S-matched")), ("T", ("A-S-all", "A-S-matched"))):
        ref = select(runs, "curve", system)
        for ab in ablations:
            group = select(runs, "ablation", system, None, ab)
            if group:
                rows.append({"system": system, "ablation": ab, **summary(group),
                             "vs_none": difference(group, ref, ids, clusters)})
    return rows


def summary(group):
    top = [r["top1"] for r in group]
    return {"runs": len(group), "top1_mean": statistics.mean(top), "top1_sd": statistics.stdev(top) if len(top) > 1 else 0.0,
            "tie_averaged_mean": statistics.mean(r["top1_tie_averaged"] for r in group),
            "gate_coverage_mean": statistics.mean(r["gate_coverage"] for r in group),
            "gate_accuracy_mean": statistics.mean(r["gate_accuracy"] for r in group if r["gate_accuracy"] is not None)
            if any(r["gate_accuracy"] is not None for r in group) else None,
            "train_examples": sorted({r["train_examples"] for r in group}),
            "seconds_mean": statistics.mean(r["seconds"] for r in group)}


def svg(curves):
    """Dev top-1 against training size (log scale): one line per system, min-max seed band."""
    w, h, left, right, top, bottom = 640, 400, 60, 120, 20, 50
    xs = {size: i for i, size in enumerate(SIZES)}
    values = [v for c in curves.values() for p in c.values() for v in (p["min"], p["max"])]
    lo, hi = math.floor(min(values) * 20) / 20, math.ceil(max(values) * 20) / 20
    X = lambda size: left + xs[size] * (w - left - right) / (len(SIZES) - 1)
    Y = lambda v: top + (hi - v) * (h - top - bottom) / (hi - lo or 1)
    colors = {"F": "#8c8c8c", "R-K": "#1f77b4", "R-N": "#2ca02c", "R-KN": "#d62728", "T": "#9467bd"}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="12">',
           f'<rect width="{w}" height="{h}" fill="white"/>']
    for k in range(int(round((hi - lo) / 0.05)) + 1):
        v = lo + k * 0.05
        out.append(f'<line x1="{left}" x2="{w - right}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e5e5e5"/>')
        out.append(f'<text x="{left - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{v:.2f}</text>')
    for size in SIZES:
        out.append(f'<text x="{X(size):.1f}" y="{h - bottom + 18}" text-anchor="middle">{size or "all (9,066)"}</text>')
    out.append(f'<text x="{(w - right + left) / 2}" y="{h - 10}" text-anchor="middle">Labelled training examples</text>')
    out.append(f'<text x="14" y="{(h - bottom + top) / 2}" text-anchor="middle" transform="rotate(-90 14 {(h - bottom + top) / 2})">Dev top-1</text>')
    for i, (system, points) in enumerate(curves.items()):
        col = colors.get(system, "#000")
        band = [(X(s), Y(points[s]["max"])) for s in SIZES] + [(X(s), Y(points[s]["min"])) for s in reversed(SIZES)]
        out.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in band)}" fill="{col}" fill-opacity="0.12"/>')
        line = " ".join(f"{X(s):.1f},{Y(points[s]['mean']):.1f}" for s in SIZES)
        out.append(f'<polyline points="{line}" fill="none" stroke="{col}" stroke-width="2"/>')
        out += [f'<circle cx="{X(s):.1f}" cy="{Y(points[s]["mean"]):.1f}" r="3" fill="{col}"/>' for s in SIZES]
        out.append(f'<text x="{w - right + 10}" y="{top + 16 + i * 18}" fill="{col}">{system}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def report(runs, data, out_dir, meta):
    dev = data.get(KOSHA_DATA, SPLIT, "dev")
    ids, clusters = [r["example_id"] for r in dev], [r["source_group"] for r in dev]
    for r in runs:
        if set(r["correct"]) != set(ids):
            raise SystemExit(f"{r['id']}: predictions do not cover exactly the dev items")
    curves, table = {}, []
    for system in ("F", "R-K", "R-N", "R-KN", "T"):
        curves[system] = {}
        for size in SIZES:
            group = select(runs, "curve", system, size)
            s = summary(group)
            tops = [r["top1"] for r in group]
            curves[system][size] = {"mean": s["top1_mean"], "min": min(tops), "max": max(tops)}
            table.append({"system": system, "size": size or "all", **s})
    result = {**meta, "items": len(ids), "source_groups": len(set(clusters)), "curves": table,
              "ablations": ablation_rows(runs, ids, clusters), "expectations": expectations(runs, ids, clusters),
              "not_run": {"no hard candidate constraint": "needs baseline B3; deferred (plan section 1)",
                          "A-P no proof features": "identical to A-R in the current code (plan section 4.2)"},
              "runs": [{k: v for k, v in r.items() if k != "correct"} for r in runs]}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    (out_dir / "learning_curves.svg").write_text(svg(curves))
    (out_dir / "SUMMARY.md").write_text(markdown(result))
    return result


def fmt_ci(stat):
    return f"{stat['mean']:+.3f} [{stat['ci95'][0]:+.3f}, {stat['ci95'][1]:+.3f}]"


def markdown(result):
    L = ["# Data-Efficiency Curves and Ablations: Dev Results", "",
         "Generated by `scripts/run_data_efficiency.py` under `docs/DATA_EFFICIENCY_ABLATION_PLAN.md` "
         "(amendment 0.11). **Dev only, descriptive:** dev was used to choose earlier settings, and the "
         "gold set must replicate any claim. No test file was read.", "",
         f"Dev: {result['items']} items in {result['source_groups']} source groups. Intervals: 95% source-group "
         f"bootstrap of the mean paired difference ({RESAMPLES} resamples, seed {BOOTSTRAP_SEED}).", "",
         "## Learning Curves (Dev Top-1)", "", "![Learning curves](learning_curves.svg)", "",
         "| System | Training examples | Runs | Top-1 mean | SD | Tie-averaged | Gate coverage at 0.95 | Gate accuracy |",
         "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in result["curves"]:
        acc = f"{r['gate_accuracy_mean']:.3f}" if r["gate_accuracy_mean"] is not None else "—"
        L.append(f"| {r['system']} | {r['size']} | {r['runs']} | {r['top1_mean']:.3f} | {r['top1_sd']:.3f} | "
                 f"{r['tie_averaged_mean']:.3f} | {r['gate_coverage_mean']:.3f} | {acc} |")
    L += ["", "## Ablations (Whole Training Split)", "",
          "| System | Ablation | Training examples | Runs | Top-1 mean | SD | Against no ablation |",
          "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in result["ablations"]:
        L.append(f"| {r['system']} | {r['ablation']} | {', '.join(map(str, r['train_examples']))} | {r['runs']} | "
                 f"{r['top1_mean']:.3f} | {r['top1_sd']:.3f} | {fmt_ci(r['vs_none'])} |")
    L += ["", "Not run: " + "; ".join(f"{k} ({v})" for k, v in result["not_run"].items()) + ".", "",
          "## Expectations Stated in Advance (Plan Section 5)", "", "| ID | Comparison | Mean [95% CI] | Verdict |",
          "| --- | --- | --- | --- |"]
    for key, e in result["expectations"].items():
        parts = e.get("per_size") or e.get("parts")
        if parts:
            for name, p in parts.items():
                L.append(f"| {key} | {e['comparison']}: {name} | {fmt_ci(p)} | {'met' if p['met'] else 'not met'} |")
            L.append(f"| **{key}** | all parts | | **{'met' if e['met'] else 'not met'}** |")
        else:
            L.append(f"| **{key}** | {e['comparison']} | {fmt_ci(e)} | **{'met' if e['met'] else 'not met'}** |")
    return "\n".join(L) + "\n"


REPRODUCE = [  # (job, recorded dev top-1, source): known results, so checking them reveals nothing new
    (job("curve", "R-K", 7), 0.9028, "reports/pretraining-v1/DEV_RESULTS.md (R-K, 0.903)"),
    (job("curve", "R-KN", 7, None, 7), 0.9615, "runs/eval-pretrain-M-PA-seed7-nc-hp2 (H-M1, M seed 7)"),
]


def reproduce(data):
    """Plan section 4.1: before any new run, the whole-split runs must match recorded dev results."""
    for j, expected, source in REPRODUCE:
        got = execute(j, data)["top1"]
        if abs(got - expected) > 5e-4:
            raise SystemExit(f"{j['id']}: dev top-1 {got:.4f}, recorded {expected:.4f} in {source}; stopping")
        print(f"reproduced {j['id']}: {got:.4f} ({source})", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", type=Path, default=ROOT / "runs/data-efficiency-v1")
    p.add_argument("--output", type=Path, default=ROOT / "reports/data-efficiency-v1")
    p.add_argument("--dry-run", action="store_true", help="list the runs and read no data")
    p.add_argument("--analyse-only", action="store_true", help="report from the saved runs; train nothing")
    args = p.parse_args()
    jobs = plan()
    if args.dry_run:
        counts = {}
        for j in jobs:
            counts[(j["group"], j["system"], j["ablation"])] = counts.get((j["group"], j["system"], j["ablation"]), 0) + 1
        for k, v in sorted(counts.items(), key=str):
            print(*k, v)
        print("total", len(jobs))
        return
    data = Data()
    if not args.analyse_only and not any(args.runs.glob("*.json")):
        reproduce(data)
    args.runs.mkdir(parents=True, exist_ok=True)
    runs = []
    for k, j in enumerate(jobs, 1):
        path = args.runs / f"{j['id']}.json"
        if path.exists():
            runs.append(json.loads(path.read_text()))
            continue
        if args.analyse_only:
            raise SystemExit(f"{j['id']}: not run yet")
        r = execute(j, data)
        path.write_text(json.dumps(r) + "\n")
        runs.append(r)
        print(f"[{k}/{len(jobs)}] {j['id']}: top-1 {r['top1']:.3f} ({r['train_examples']} train, {r['seconds']:.0f}s)", flush=True)
    import torch
    meta = {"plan": "docs/DATA_EFFICIENCY_ABLATION_PLAN.md", "split": SPLIT, "scored": "dev", "seeds": list(SEEDS),
            "encoders": [NEURAL_DATA.format(e) for e in ENCODERS], "transformer": TRANSFORMER, "gate": GATE,
            "file_sha256": data.hashes, "python": sys.version, "torch": torch.__version__, "platform": platform.platform()}
    for folder in [NEURAL_DATA.format(e) for e in ENCODERS]:
        meta.setdefault("encoder_sha256", {})[folder] = json.loads((ROOT / folder / "manifest.json").read_text())["neural_lexicon"]["encoder_sha256"]
    result = report(runs, data, args.output, meta)
    for key, e in result["expectations"].items():
        print(key, "met" if e["met"] else "not met")


if __name__ == "__main__":
    main()
