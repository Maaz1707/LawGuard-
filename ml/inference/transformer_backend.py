from __future__ import annotations

from pathlib import Path

from ml.inference.base import BackendResult, InferenceBackend


class HuggingFaceTransformerBackend(InferenceBackend):
    """Adapter reserved for genuine exported transformer checkpoints.

    It refuses to initialize without an actual checkpoint and dependencies; it never
    simulates transformer output.
    """

    def __init__(self, checkpoint: Path):
        checkpoint = Path(checkpoint)
        if not checkpoint.exists():
            raise FileNotFoundError(f"transformer checkpoint does not exist: {checkpoint}")
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("PyTorch and Transformers are required for this backend") from exc
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(checkpoint)
        self.model = AutoModelForSequenceClassification.from_pretrained(checkpoint)
        self.model.eval()
        self.checkpoint = checkpoint

    @property
    def model_id(self) -> str:
        return f"huggingface:{self.checkpoint.name}"

    def predict(self, texts: list[str], explain: bool = True) -> list[BackendResult]:
        raise NotImplementedError(
            "Checkpoint-specific calibration and label metadata must be integrated before transformer inference is enabled"
        )

