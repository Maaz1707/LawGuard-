#!/usr/bin/env python3
"""Re-evaluate a saved baseline on the isolated split without fitting."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.evaluation.metrics import multilabel_metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--split", choices=["validation", "calibration", "test"], default="test")
    args = parser.parse_args()
    bundle = joblib.load(args.artifact)
    data = pd.read_csv("datasets/processed/lawguard_dataset.csv", usecols=["record_id", "narrative", "selected_ipc_labels"], dtype=str).fillna("")
    manifest = pd.read_csv("datasets/processed/split_manifest.csv", usecols=["record_id", "split"], dtype=str).fillna("")
    data = data.merge(manifest, on="record_id", validate="one_to_one")
    data = data[data.split == args.split]
    mlb = MultiLabelBinarizer(classes=bundle["classes"])
    mlb.fit([bundle["classes"]])
    y_true = mlb.transform(data.selected_ipc_labels.map(json.loads))
    matrix = bundle["vectorizer"].transform(data.narrative)
    scores = bundle["classifier"].predict_proba(matrix)
    metrics = multilabel_metrics(y_true, scores, np.asarray(bundle["thresholds"]), bundle["classes"])
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()

