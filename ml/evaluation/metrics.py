from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    hamming_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
)


def multilabel_metrics(
    y_true: np.ndarray,
    scores: np.ndarray,
    thresholds: np.ndarray,
    classes: list[str],
) -> dict[str, Any]:
    predictions = (scores >= thresholds.reshape(1, -1)).astype(int)
    per_label_f1 = f1_score(y_true, predictions, average=None, zero_division=0)
    support = y_true.sum(axis=0)
    return {
        "micro_f1": float(f1_score(y_true, predictions, average="micro", zero_division=0)),
        "macro_f1": float(f1_score(y_true, predictions, average="macro", zero_division=0)),
        "micro_precision": float(precision_score(y_true, predictions, average="micro", zero_division=0)),
        "micro_recall": float(recall_score(y_true, predictions, average="micro", zero_division=0)),
        "macro_precision": float(precision_score(y_true, predictions, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_true, predictions, average="macro", zero_division=0)),
        "hamming_loss": float(hamming_loss(y_true, predictions)),
        "exact_match_ratio": float(accuracy_score(y_true, predictions)),
        "micro_average_precision": float(average_precision_score(y_true, scores, average="micro")),
        "per_label": [
            {
                "label": label,
                "f1": float(per_label_f1[i]),
                "support": int(support[i]),
                "threshold": float(thresholds[i]),
            }
            for i, label in enumerate(classes)
        ],
    }


def save_pr_curve(y_true: np.ndarray, scores: np.ndarray, output: Path, title: str) -> None:
    precision, recall, _ = precision_recall_curve(y_true.ravel(), scores.ravel())
    ap = average_precision_score(y_true, scores, average="micro")
    output.parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(7, 5))
    plt.plot(recall, precision, color="#174a7e", linewidth=2, label=f"micro AP={ap:.3f}")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.title(title)
    plt.grid(alpha=.2)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output, dpi=200)
    plt.close()

