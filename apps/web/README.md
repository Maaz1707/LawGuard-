# LawGuard local review console

The Phase 2 console supports supervised complaint analysis, candidate mapping review, and benchmark annotation. It is served by the local FastAPI application and must not be published because legal records and reviewer information are restricted.

The interface keeps three concepts visually separate:

1. IPC model predictions from the frozen Phase 1 classifier.
2. Official-source candidate IPC-to-BNS correspondences that remain unreviewed by default.
3. Legally reviewed BNS recommendations, which stay empty unless an authorized qualified reviewer validates the mapping and reviewed statutory conditions are available and satisfied.

Start it with `uvicorn services.api.app:app --host 127.0.0.1 --port 8000` and open `http://127.0.0.1:8000`.


