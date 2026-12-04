from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np


def predict_batch(artifact_path: Path, texts: list[str]) -> list[dict[str, object]]:
    bundle = joblib.load(artifact_path)
    matrix = bundle["vectorizer"].transform(texts)
    scores = bundle["classifier"].predict_proba(matrix)
    thresholds = np.asarray(bundle["thresholds"])
    classes = list(bundle["classes"])
    results = []
    for row in scores:
        labels = [
            {"ipc_label": classes[i], "score": float(row[i]), "threshold": float(thresholds[i])}
            for i in range(len(classes)) if row[i] >= thresholds[i]
        ]
        results.append({"predicted_ipc_labels": labels, "legal_status": "model prediction; human review required"})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--input-jsonl", type=Path, required=True)
    parser.add_argument("--output-jsonl", type=Path, required=True)
    args = parser.parse_args()
    texts = [json.loads(line)["narrative"] for line in args.input_jsonl.open(encoding="utf-8")]
    output = predict_batch(args.artifact, texts)
    with args.output_jsonl.open("w", encoding="utf-8") as handle:
        for item in output:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")

