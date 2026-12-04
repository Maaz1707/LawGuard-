#!/usr/bin/env python3
"""Extended frozen-test reliability report; performs no fitting or model selection."""
from __future__ import annotations

import hashlib, json, sys
from pathlib import Path
import joblib, matplotlib.pyplot as plt, numpy as np, pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.calibration.metrics import expected_calibration_error, multilabel_brier

ROOT = Path(__file__).resolve().parents[1]
SEED = 42


def sha(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()


def reliability_bins(y: np.ndarray, p: np.ndarray, bins: int = 15) -> list[dict]:
    edges = np.linspace(0, 1, bins + 1); output = []
    for i in range(bins):
        mask = (p >= edges[i]) & (p < edges[i + 1] if i < bins - 1 else p <= edges[i + 1])
        if mask.any(): output.append({"lower": float(edges[i]), "upper": float(edges[i + 1]), "count": int(mask.sum()), "mean_probability": float(p[mask].mean()), "observed_frequency": float(y[mask].mean())})
    return output


def bootstrap_interval(values: np.ndarray, statistic, samples: int = 300) -> dict:
    rng = np.random.default_rng(SEED); estimates = []
    for _ in range(samples):
        indices = rng.integers(0, len(values), len(values)); estimates.append(float(statistic(values[indices])))
    return {"estimate": float(statistic(values)), "lower_95": float(np.quantile(estimates, .025)), "upper_95": float(np.quantile(estimates, .975)), "bootstrap_samples": samples, "seed": SEED}


def main() -> None:
    config = json.loads((ROOT / "configs/phase2.json").read_text())
    base_path, cal_path = ROOT / config["base_artifact"], ROOT / config["calibrated_artifact"]
    base, calibration = joblib.load(base_path), joblib.load(cal_path)
    manifest = pd.read_csv(ROOT / config["split_manifest"], dtype=str, usecols=["record_id", "split"])
    ids = set(manifest.loc[manifest.split == "test", "record_id"])
    chunks = []
    for chunk in pd.read_csv(ROOT / config["processed_dataset"], dtype=str, usecols=["record_id", "narrative", "selected_ipc_labels"], chunksize=3000):
        selected = chunk[chunk.record_id.isin(ids)]
        if len(selected): chunks.append(selected)
    test = pd.concat(chunks, ignore_index=True)
    if len(test) != len(ids): raise RuntimeError("frozen test manifest does not match processed records")
    classes = list(base["classes"]); mlb = MultiLabelBinarizer(classes=classes); mlb.fit([classes])
    y = mlb.transform(test.selected_ipc_labels.map(json.loads)); raw = base["classifier"].predict_proba(base["vectorizer"].transform(test.narrative)); p = calibration["platt_calibrator"].predict_proba(raw)
    thresholds = np.asarray(base["thresholds"]); predicted = raw >= thresholds
    positive, negative = calibration["conformal"].plausibility(p); states = calibration["conformal"].states(p)
    supports = y.sum(axis=0); strata = np.where(supports < 100, "rare", np.where(supports < 500, "medium", "frequent"))
    per_label = []
    for i, label in enumerate(classes):
        positive_mask = y[:, i] == 1
        per_label.append({"label": label, "support": int(supports[i]), "ece": expected_calibration_error(y[:, i:i+1], p[:, i:i+1]), "brier": multilabel_brier(y[:, i:i+1], p[:, i:i+1]), "positive_mean_probability": float(p[positive_mask, i].mean()) if positive_mask.any() else None, "positive_calibration_gap": float(1 - p[positive_mask, i].mean()) if positive_mask.any() else None, "frequency_stratum": strata[i], "conformal_mode": calibration["conformal"].thresholds[i].mode})
    frequency = {}
    for group in ["rare", "medium", "frequent"]:
        mask = strata == group
        frequency[group] = {"labels": int(mask.sum()), "label_instances": int(y[:, mask].size), "ece": expected_calibration_error(y[:, mask], p[:, mask]) if mask.any() else None, "brier": multilabel_brier(y[:, mask], p[:, mask]) if mask.any() else None, "positive_coverage": float(positive[:, mask][y[:, mask] == 1].mean()) if mask.any() and y[:, mask].any() else None}
    case_correct = (predicted == y).mean(axis=1); confidence = np.mean(np.abs(p - .5) * 2, axis=1); order = np.argsort(-confidence)
    risk_curve = []
    for coverage in np.linspace(.1, 1, 10):
        selected = order[:max(1, int(len(order) * coverage))]; risk_curve.append({"coverage": float(coverage), "selective_hamming_risk": float(1 - case_correct[selected].mean()), "abstention_rate": float(1 - coverage)})
    lengths = test.narrative.str.len().to_numpy(); low, high = np.quantile(lengths, [.25, .75]); short, long = lengths <= low, lengths >= high
    brier_per_case = np.mean((y - p) ** 2, axis=1); ece_instances = np.abs(y - p).mean(axis=1)
    report = {
        "version": "3.0.0", "generated_from_frozen_test": True, "protocol": "reporting only; no fitting, tuning, threshold selection or model selection", "target": "50-label IPC classification; not legal correctness", "test_records": len(test), "seed": SEED,
        "evidence_hashes": {"split_manifest_sha256": sha(ROOT / config["split_manifest"]), "base_artifact_sha256": sha(base_path), "calibration_artifact_sha256": sha(cal_path)},
        "global": {"raw_brier": multilabel_brier(y, raw), "calibrated_brier": multilabel_brier(y, p), "raw_ece": expected_calibration_error(y, raw), "calibrated_ece": expected_calibration_error(y, p), "macro_per_label_ece": float(np.mean([item["ece"] for item in per_label])), "calibration_sample_count": int(y.size)},
        "bootstrap_confidence_intervals": {"case_mean_brier": bootstrap_interval(brier_per_case, np.mean), "case_mean_absolute_probability_error": bootstrap_interval(ece_instances, np.mean)},
        "reliability_bins": reliability_bins(y.ravel(), p.ravel()), "per_label": per_label, "class_frequency_strata": frequency,
        "conformal": {"objective": "marginal label-conditional plausibility coverage under exchangeability", "positive_label_instance_coverage": float(positive[y == 1].mean()), "negative_label_instance_coverage": float(negative[y == 0].mean()), "case_level_simultaneous_coverage": float(np.all(np.where(y == 1, positive, negative), axis=1).mean()), "mean_positive_prediction_set_size": float(positive.sum(axis=1).mean()), "prediction_set_size_distribution": {str(k): int(v) for k, v in zip(*np.unique(positive.sum(axis=1), return_counts=True))}, "state_distribution": {str(k): int(v) for k, v in zip(*np.unique(states, return_counts=True))}},
        "selective_risk_curve": risk_curve,
        "distribution_shift_sensitivity": {"proxy": "narrative character-length quartiles; descriptive, not a validated deployment shift", "short_quartile_records": int(short.sum()), "long_quartile_records": int(long.sum()), "short_brier": float(brier_per_case[short].mean()), "long_brier": float(brier_per_case[long].mean())},
        "unsupported_labels": [item["label"] for item in per_label if item["support"] == 0 or item["conformal_mode"] == "pooled-marginal-fallback"],
        "interpretation": "Coverage and probability calibration describe statistical IPC label behaviour. They do not measure BNS performance, legal accuracy, factual truth, or guilt.",
    }
    output = ROOT / "reports/phase3_reliability_evaluation.json"; output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    chart_dir = ROOT / "reports/charts"; chart_dir.mkdir(parents=True, exist_ok=True)
    bins = report["reliability_bins"]; fig, ax = plt.subplots(figsize=(6.5, 5)); ax.plot([0,1],[0,1],"--",color="#64748b",label="ideal"); ax.plot([x["mean_probability"] for x in bins],[x["observed_frequency"] for x in bins],marker="o",color="#1d4ed8",label="calibrated"); ax.set(xlabel="Mean predicted probability",ylabel="Observed frequency",title="LawGuard calibrated reliability (IPC labels)"); ax.legend(); fig.tight_layout(); fig.savefig(chart_dir / "phase3_reliability_diagram.png",dpi=180); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6.5,5)); ax.plot([x["coverage"] for x in risk_curve],[x["selective_hamming_risk"] for x in risk_curve],marker="o",color="#0f766e"); ax.set(xlabel="Coverage",ylabel="Selective hamming risk",title="Risk–coverage curve"); fig.tight_layout(); fig.savefig(chart_dir / "phase3_risk_coverage.png",dpi=180); plt.close(fig)
    print(json.dumps({"output": str(output.relative_to(ROOT)), "test_records": len(test), "global": report["global"], "unsupported_labels": len(report["unsupported_labels"])}, indent=2))


if __name__ == "__main__": main()
