import pandas as pd


def test_no_leakage_group_crosses_included_splits():
    frame = pd.read_csv("datasets/processed/split_manifest.csv", dtype=str).fillna("")
    included = frame[frame.split != ""]
    assert included.groupby("leakage_group").split.nunique().max() == 1


def test_test_partition_is_official_and_isolated():
    frame = pd.read_csv("datasets/processed/split_manifest.csv", dtype=str).fillna("")
    assert set(frame.loc[frame.split == "test", "source_partition"]) == {"test"}
    assert set(frame.split) >= {"train", "validation", "calibration", "test", ""}


def test_split_counts_are_nontrivial_and_balanced_dev():
    frame = pd.read_csv("datasets/processed/split_manifest.csv", dtype=str).fillna("")
    counts = frame.split.value_counts()
    assert counts["train"] > 30_000
    assert counts["test"] > 10_000
    assert abs(counts["validation"] - counts["calibration"]) < 100

