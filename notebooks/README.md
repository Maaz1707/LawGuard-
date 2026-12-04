# Cloud transformer notebooks

Generate the notebooks with `python scripts/build_gpu_notebooks.py`.

- `LawGuard_Colab_Transformer_Training.ipynb` expects a privately uploaded secure bundle at `/content/lawguard_secure_bundle.zip`.
- `LawGuard_Kaggle_Transformer_Training.ipynb` expects a private Kaggle dataset named `lawguard-secure-bundle` containing `lawguard_secure_bundle.zip`.

Both notebooks verify the frozen Phase 1 split-manifest SHA-256, train only IPC targets, require a real GPU, use the repository's early stopping/checkpoint code, and export checkpoint archives with SHA-256 hashes. They do not claim that training has occurred. Do not upload LawGuard records to a public notebook, public Kaggle dataset, or public Drive link.

