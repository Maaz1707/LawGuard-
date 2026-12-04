# API service

Phase 2 provides a local-only FastAPI research service backed by the genuine frozen Phase 1 logistic model, Phase 2 Platt calibration, split-conformal uncertainty, official candidate mappings, and qualified-review gates.

```bash
uvicorn services.api.app:app --host 127.0.0.1 --port 8000
```

Do not bind this server to a public interface. There is no production authentication layer. The default reviewer registry is empty, so legal validation and reviewed annotation writes are rejected until a project administrator adds genuinely qualified reviewers to the local, Git-ignored registry.

