import json
from pathlib import Path


def test_cloud_notebooks_are_valid_and_pin_frozen_split():
    notebooks = sorted(Path("notebooks").glob("*.ipynb"))
    assert len(notebooks) == 2
    for path in notebooks:
        payload = json.loads(path.read_text())
        assert payload["nbformat"] == 4
        assert len(payload["cells"]) >= 8
        assert payload["metadata"]["lawguard"]["target"] == "IPC"
        assert payload["metadata"]["lawguard"]["split_sha256"] == "76885d96f6b7488cf41d21d8d25c9a52b247caed024da8fa7fece5cd736c3636"
        all_text = "".join("".join(cell["source"]) for cell in payload["cells"])
        assert "checkpoint_export" in all_text
        assert "integrate_transformer_checkpoint.py" in all_text
        assert "A GPU runtime is required" in all_text

