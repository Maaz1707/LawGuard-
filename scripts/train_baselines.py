#!/usr/bin/env python3
"""Train genuine TF-IDF multi-label baselines and evaluate the isolated test split."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import resource
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.naive_bayes import ComplementNB
from sklearn.preprocessing import MultiLabelBinarizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.calibration.thresholds import select_per_label_thresholds
from ml.evaluation.metrics import multilabel_metrics, save_pr_curve


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse(value: str) -> list[str]:
    return json.loads(value)


def probabilities(classifier, matrix) -> np.ndarray:
    scores = classifier.predict_proba(matrix)
    return np.asarray(scores)


def run(config_path: Path, only: str | None = None) -> None:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    processed = Path(config["processed_dir"])
    data = pd.read_csv(
        processed / "lawguard_dataset.csv",
        usecols=["record_id", "narrative", "selected_ipc_labels"],
        dtype=str,
    ).fillna("")
    manifest = pd.read_csv(processed / "split_manifest.csv", usecols=["record_id", "split"], dtype=str).fillna("")
    data = data.merge(manifest, on="record_id", how="inner", validate="one_to_one")
    data["labels"] = data["selected_ipc_labels"].map(parse)
    stats = json.loads((processed / "dataset_statistics.json").read_text(encoding="utf-8"))
    classes = list(stats["selection"]["selected_labels"])
    mlb = MultiLabelBinarizer(classes=classes)
    mlb.fit([classes])

    subsets = {name: data[data.split == name].copy() for name in ["train", "validation", "test"]}
    vectorizer = TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, int(config["tfidf_ngram_max"])),
        max_features=int(config["tfidf_max_features"]),
        min_df=2,
        sublinear_tf=True,
        dtype=np.float32,
    )
    started_vectorizer = time.perf_counter()
    x_train = vectorizer.fit_transform(subsets["train"].narrative)
    x_validation = vectorizer.transform(subsets["validation"].narrative)
    x_test = vectorizer.transform(subsets["test"].narrative)
    vectorizer_seconds = time.perf_counter() - started_vectorizer
    y = {name: mlb.transform(frame.labels) for name, frame in subsets.items()}

    models = {
        "tfidf_logreg": OneVsRestClassifier(
            LogisticRegression(
                class_weight="balanced",
                max_iter=int(config["logistic_max_iter"]),
                solver="liblinear",
                random_state=int(config["seed"]),
            ),
            n_jobs=1,
        ),
        "tfidf_complement_nb": OneVsRestClassifier(ComplementNB(alpha=1.0), n_jobs=1),
    }
    if only:
        models = {only: models[only]}
    experiment_dir = Path("experiments")
    experiment_dir.mkdir(exist_ok=True)
    for name, classifier in models.items():
        started = time.perf_counter()
        before_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        classifier.fit(x_train, y["train"])
        train_seconds = time.perf_counter() - started
        validation_scores = probabilities(classifier, x_validation)
        thresholds = select_per_label_thresholds(y["validation"], validation_scores, config["threshold_grid"])
        validation_metrics = multilabel_metrics(y["validation"], validation_scores, thresholds, classes)
        test_started = time.perf_counter()
        test_scores = probabilities(classifier, x_test)
        test_seconds = time.perf_counter() - test_started
        test_metrics = multilabel_metrics(y["test"], test_scores, thresholds, classes)

        latency_sample = subsets["test"].narrative.iloc[: min(256, len(subsets["test"]))].tolist()
        latency_started = time.perf_counter()
        latency_matrix = vectorizer.transform(latency_sample)
        probabilities(classifier, latency_matrix)
        latency_seconds = time.perf_counter() - latency_started
        peak_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

        artifact_dir = Path("artifacts") / name
        artifact_dir.mkdir(parents=True, exist_ok=True)
        bundle_path = artifact_dir / "model.joblib"
        joblib.dump(
            {
                "model_name": name,
                "vectorizer": vectorizer,
                "classifier": classifier,
                "classes": classes,
                "thresholds": thresholds.tolist(),
                "target_legal_code": "IPC",
                "bns_status": "not a BNS classifier",
            },
            bundle_path,
            compress=3,
        )
        save_pr_curve(y["validation"], validation_scores, Path("reports/figures") / f"{name}_validation_pr.png", f"{name}: validation precision-recall")
        save_pr_curve(y["test"], test_scores, Path("reports/figures") / f"{name}_test_pr.png", f"{name}: independent test precision-recall")
        record = {
            "experiment_version": "1.0.0",
            "model_name": name,
            "target": "50-label IPC multi-label classification; candidate BNS mappings are not targets",
            "seed": int(config["seed"]),
            "dataset_version": stats["dataset_version"],
            "split_manifest_sha256": sha256(processed / "split_manifest.csv"),
            "config_sha256": sha256(config_path),
            "software": {"python": platform.python_version(), "scikit_learn": sklearn.__version__},
            "counts": {key: len(value) for key, value in subsets.items()},
            "features": int(x_train.shape[1]),
            "vectorizer_seconds": vectorizer_seconds,
            "training_seconds": train_seconds,
            "test_scoring_seconds": test_seconds,
            "latency_sample_records": len(latency_sample),
            "latency_ms_per_record": 1000 * latency_seconds / max(len(latency_sample), 1),
            "peak_rss_kib": int(peak_rss),
            "rss_growth_kib": int(max(0, peak_rss - before_rss)),
            "validation_metrics": validation_metrics,
            "test_metrics": test_metrics,
            "artifact": str(bundle_path),
            "artifact_sha256": sha256(bundle_path),
        }
        (artifact_dir / "experiment.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        (experiment_dir / f"{name}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        print(json.dumps({
            "model": name,
            "training_seconds": train_seconds,
            "test_micro_f1": test_metrics["micro_f1"],
            "test_macro_f1": test_metrics["macro_f1"],
            "artifact": str(bundle_path),
        }, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/pipeline.json"))
    parser.add_argument("--only", choices=["tfidf_logreg", "tfidf_complement_nb"])
    args = parser.parse_args()
    run(args.config, args.only)

