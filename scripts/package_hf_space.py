"""Build an allow-listed, local-only Hugging Face Docker Space package."""
from pathlib import Path
import hashlib
import json
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = Path(tempfile.mkdtemp(prefix="lawguard-space-"))
    for folder in ["ml", "services", "apps/web"]:
        shutil.copytree(ROOT / folder, target / folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    files = ["pyproject.toml", "configs/phase2.json", "configs/phase3.json", "configs/model_registry.json",
             "knowledge/mappings/ipc_bns_mapping.csv", "knowledge/statutes/conditions-v1.json",
             "artifacts/tfidf_logreg/model.joblib", "artifacts/tfidf_logreg_calibrated/calibration.joblib"]
    manifest = {}
    for name in files:
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, destination)
        manifest[name] = hashlib.sha256(destination.read_bytes()).hexdigest()
    (target / "datasets/annotations").mkdir(parents=True)
    (target / "configs/reviewer_registry.json").write_text('{"registry_version":"1.0.0","reviewers":[]}\n')
    (target / "deployment_manifest.json").write_text(json.dumps(manifest, indent=2))
    (target / "README.md").write_text('''---
title: LawGuard API
emoji: ⚖️
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
---
LawGuard demonstration API. Use synthetic situations only. Candidate legal provisions require qualified review.
Free Space storage is ephemeral: cases may disappear on restart. No original legal dataset or existing case database is included.
''')
    (target / "Dockerfile").write_text('''FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 LAWGUARD_ENV=production LAWGUARD_ALLOW_BOOTSTRAP=0 LAWGUARD_GUEST_ACCESS=1
WORKDIR /app
COPY . .
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr libgomp1 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir . scikit-learn==1.8.0 && useradd -m -u 1000 app && chown -R app:app /app
USER app
EXPOSE 7860
CMD ["uvicorn", "services.api.app:app", "--host", "0.0.0.0", "--port", "7860"]
''')
    print(target)


if __name__ == "__main__":
    main()
