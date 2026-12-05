"""Fit a normal-data anomaly baseline and evaluate a separate labeled session."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics

FEATURES = {"temperature": 0.5, "humidity": 1.0, "lightRaw": 12.0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--node", default="room")
    parser.add_argument("--output", type=Path, default=Path("ai/model.json"))
    args = parser.parse_args()
    groups = {"train": [], "validation": [], "test": []}
    seen = set()
    with args.csv.open(encoding="utf-8-sig", newline="") as file:
        for line, row in enumerate(csv.DictReader(file), 2):
            if row.get("node") != args.node or not row.get("split"):
                continue
            split = row["split"].strip().lower()
            label = row["label"].strip().lower()
            if split not in groups or label not in ("normal", "anomaly"):
                parser.error(f"line {line}: invalid split or label")
            if split != "test" and label != "normal":
                parser.error(f"line {line}: use normal observations for training and validation")
            key = (row["boot"], row["seq"])
            if key in seen:
                parser.error(f"line {line}: duplicate observation")
            seen.add(key)
            values = {name: float(row[name]) for name in FEATURES}
            if not all(map(math.isfinite, values.values())):
                parser.error(f"line {line}: nonfinite value")
            groups[split].append((label, values))
    if len(groups["train"]) < 30 or len(groups["validation"]) < 20:
        parser.error("provide at least 30 normal train rows and 20 normal validation rows")
    if {label for label, _ in groups["test"]} != {"normal", "anomaly"}:
        parser.error("collect both normal and anomalous observations in the test session")
    train = groups["train"]
    means = {name: statistics.mean(x[name] for _, x in train) for name in FEATURES}
    scales = {name: max(floor, statistics.stdev(x[name] for _, x in train)) for name, floor in FEATURES.items()}

    def score(values):
        return max(abs((values[name] - means[name]) / scales[name]) for name in FEATURES)

    validation = sorted(score(row) for _, row in groups["validation"])
    threshold = validation[math.ceil(0.95 * len(validation)) - 1]
    counts = {"TP": 0, "TN": 0, "FP": 0, "FN": 0}
    for label, row in groups["test"]:
        positive = score(row) > threshold
        counts[("TP" if positive else "FN") if label == "anomaly" else ("FP" if positive else "TN")] += 1
    tp, tn, fp, fn = (counts[name] for name in ("TP", "TN", "FP", "FN"))
    model = {"mean": means, "scale": scales, "threshold": threshold, "node": args.node,
             "splitCounts": {key: len(rows) for key, rows in groups.items()},
             "evaluation": {**counts, "precision": tp / (tp + fp) if tp + fp else 0,
                            "recall": tp / (tp + fn), "f1": 2 * tp / (2 * tp + fp + fn),
                            "accuracy": (tp + tn) / (tp + tn + fp + fn)}}
    args.output.write_text(json.dumps(model, indent=2) + "\n")
    print(json.dumps(model["evaluation"], indent=2))


if __name__ == "__main__":
    main()
