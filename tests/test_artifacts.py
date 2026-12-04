import json
from pathlib import Path

import joblib

from ml.inference.predict import predict_batch


def test_trained_logistic_artifact_is_real_and_ipc_scoped():
    path = Path("artifacts/tfidf_logreg/model.joblib")
    assert path.stat().st_size > 1_000_000
    bundle = joblib.load(path)
    assert bundle["target_legal_code"] == "IPC"
    assert bundle["bns_status"] == "not a BNS classifier"
    assert len(bundle["classes"]) == 50


def test_batch_inference_executes_with_saved_model():
    results = predict_batch(Path("artifacts/tfidf_logreg/model.joblib"), ["A short neutral test narrative."])
    assert len(results) == 1
    assert results[0]["legal_status"].endswith("human review required")


def test_experiment_metrics_are_measured_not_placeholders():
    record = json.loads(Path("artifacts/tfidf_logreg/experiment.json").read_text())
    assert record["counts"]["test"] > 10_000
    assert 0 <= record["test_metrics"]["micro_f1"] <= 1
    assert len(record["test_metrics"]["per_label"]) == 50
    assert record["training_seconds"] > 0

