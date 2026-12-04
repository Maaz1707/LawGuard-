#!/usr/bin/env python3
"""Fine-tune a Hugging Face encoder for leakage-controlled multi-label IPC prediction."""

from __future__ import annotations

import argparse
import json
import os
import random
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    if config.get("target") != "IPC":
        raise ValueError("Phase 1 transformer targets must remain IPC; candidate BNS mappings are not ground truth")
    try:
        import torch
        from sklearn.metrics import f1_score, precision_score, recall_score
        from sklearn.preprocessing import MultiLabelBinarizer
        from torch.utils.data import Dataset
        from transformers import (
            AutoModelForSequenceClassification,
            AutoTokenizer,
            EarlyStoppingCallback,
            Trainer,
            TrainingArguments,
            set_seed,
        )
    except ImportError as exc:
        raise SystemExit(
            "Transformer dependencies are absent. Install the `transformer` optional dependencies in a GPU environment. "
            f"Original error: {exc}"
        )

    seed = int(config["seed"])
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    set_seed(seed)
    data = pd.read_csv(
        "datasets/processed/lawguard_dataset.csv",
        usecols=["record_id", "narrative", "selected_ipc_labels"], dtype=str,
    ).fillna("")
    manifest = pd.read_csv("datasets/processed/split_manifest.csv", usecols=["record_id", "split"], dtype=str).fillna("")
    data = data.merge(manifest, on="record_id", validate="one_to_one")
    stats = json.loads(Path("datasets/processed/dataset_statistics.json").read_text(encoding="utf-8"))
    classes = stats["selection"]["selected_labels"]
    mlb = MultiLabelBinarizer(classes=classes)
    mlb.fit([classes])
    tokenizer = AutoTokenizer.from_pretrained(config["model_name"], use_fast=True)

    class LegalDataset(Dataset):
        def __init__(self, frame: pd.DataFrame):
            self.texts = frame.narrative.tolist()
            self.labels = mlb.transform(frame.selected_ipc_labels.map(json.loads)).astype(np.float32)

        def __len__(self):
            return len(self.texts)

        def __getitem__(self, index):
            item = tokenizer(
                self.texts[index], truncation=True, max_length=int(config["max_length"]), padding=False
            )
            item["labels"] = self.labels[index]
            return item

    train_frame = data[data.split == "train"]
    validation_frame = data[data.split == "validation"]
    test_frame = data[data.split == "test"]
    train_labels = mlb.transform(train_frame.selected_ipc_labels.map(json.loads))
    positives = train_labels.sum(axis=0)
    pos_weight = torch.tensor(
        np.clip((len(train_labels) - positives) / np.maximum(positives, 1), 1, 50), dtype=torch.float32
    )
    model = AutoModelForSequenceClassification.from_pretrained(
        config["model_name"],
        num_labels=len(classes),
        problem_type="multi_label_classification",
        id2label={i: label for i, label in enumerate(classes)},
        label2id={label: i for i, label in enumerate(classes)},
    )

    class PosWeightTrainer(Trainer):
        def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
            labels = inputs.pop("labels")
            outputs = model(**inputs)
            loss = torch.nn.functional.binary_cross_entropy_with_logits(
                outputs.logits, labels.float(), pos_weight=pos_weight.to(outputs.logits.device)
            )
            return (loss, outputs) if return_outputs else loss

    def metrics(prediction):
        logits, labels = prediction.predictions, prediction.label_ids
        scores = 1 / (1 + np.exp(-logits))
        predicted = scores >= 0.5
        return {
            "micro_f1": f1_score(labels, predicted, average="micro", zero_division=0),
            "macro_f1": f1_score(labels, predicted, average="macro", zero_division=0),
            "micro_precision": precision_score(labels, predicted, average="micro", zero_division=0),
            "micro_recall": recall_score(labels, predicted, average="micro", zero_division=0),
        }

    output_dir = Path(config["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    arguments = TrainingArguments(
        output_dir=str(output_dir),
        learning_rate=float(config["learning_rate"]),
        num_train_epochs=float(config["epochs"]),
        per_device_train_batch_size=int(config["train_batch_size"]),
        per_device_eval_batch_size=int(config["eval_batch_size"]),
        gradient_accumulation_steps=int(config["gradient_accumulation_steps"]),
        weight_decay=float(config["weight_decay"]),
        warmup_ratio=float(config["warmup_ratio"]),
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_strategy="steps",
        logging_steps=50,
        load_best_model_at_end=True,
        metric_for_best_model="micro_f1",
        greater_is_better=True,
        save_total_limit=2,
        fp16=torch.cuda.is_available(),
        dataloader_num_workers=min(4, os.cpu_count() or 1),
        seed=seed,
        report_to=["mlflow"] if os.environ.get("MLFLOW_TRACKING_URI") else [],
    )
    trainer = PosWeightTrainer(
        model=model,
        args=arguments,
        train_dataset=LegalDataset(train_frame),
        eval_dataset=LegalDataset(validation_frame),
        processing_class=tokenizer,
        compute_metrics=metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=int(config["early_stopping_patience"]))],
    )
    result = trainer.train()
    trainer.save_model(output_dir / "best")
    tokenizer.save_pretrained(output_dir / "best")
    test_metrics = trainer.evaluate(LegalDataset(test_frame), metric_key_prefix="test")
    record = {
        "model_name": config["model_name"],
        "target": "IPC; not BNS",
        "dataset_version": stats["dataset_version"],
        "seed": seed,
        "train_metrics": result.metrics,
        "test_metrics": test_metrics,
        "cuda_available": torch.cuda.is_available(),
        "class_count": len(classes),
    }
    (output_dir / "experiment.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()

