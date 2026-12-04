from __future__ import annotations

import json
from pathlib import Path

from ml.inference.base import InferenceBackend
from ml.inference.sklearn_backend import SklearnTfidfBackend


class ModelRegistry:
    def __init__(self, root: Path, config_path: Path):
        self.root = Path(root)
        self.config = json.loads(Path(config_path).read_text(encoding="utf-8"))

    def load(self, backend_name: str = "sklearn_tfidf") -> InferenceBackend:
        if backend_name == "sklearn_tfidf":
            return SklearnTfidfBackend(
                self.root / self.config["base_artifact"],
                self.root / self.config["calibrated_artifact"],
            )
        raise KeyError(f"unknown or unavailable inference backend: {backend_name}")

