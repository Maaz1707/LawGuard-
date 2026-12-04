import json
from pathlib import Path

from ml.inference.base import InferenceBackend
from ml.inference.registry import ModelRegistry


def test_model_registry_loads_real_model_agnostic_backend():
    backend = ModelRegistry(Path("."), Path("configs/phase2.json")).load("sklearn_tfidf")
    assert isinstance(backend, InferenceBackend)
    result = backend.predict(["Several persons allegedly assaulted the complainant and threatened him."], explain=True)[0]
    assert result.target_legal_code == "IPC"
    assert len(result.predictions) == 50
    assert all(0 <= item.calibrated_probability <= 1 for item in result.predictions)


def test_phase1_reproduction_evidence_passed():
    report = json.loads(Path("reports/phase1_reproduction.json").read_text())
    assert report["passed"] is True
    assert report["included_partitioned_records"] == 60213
    assert report["checks"]["all_metrics_reproduced"] is True

