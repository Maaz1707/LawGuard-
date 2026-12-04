# Performance Report

The local probe on 3 CPUs and 9.7 GiB RAM used a clearly synthetic narrative. It is an idle engineering measurement, not a production concurrency benchmark.

| Operation | Mean | Median | p95 |
|---|---:|---:|---:|
| Warm single-record model inference | 15.81 ms | 15.62 ms | 16.75 ms |
| Hybrid statutory retrieval, top 5 | 3.77 ms | 3.68 ms | 3.93 ms |
| Knowledge graph search | 2.73 ms | 2.71 ms | 2.87 ms |
| Frontend root HTTP response | 5.18 ms | 2.61 ms | 5.02 ms |

Cold model load was 869.74 ms. Model loading increased resident memory by about 68.98 MB. The base artefact is 15,873,880 bytes and the calibration artefact is 4,153 bytes. The benchmark process ended at approximately 206 MB RSS.

The API caches the model, graph, retriever and extractors. Dataset and audit APIs paginate; the browser avoids fetching row-level datasets. NetworkX is adequate for the current 849-node graph. PostgreSQL indexes cover ownership, timestamps, decision status and audit resources.

ONNX export and quantisation were investigated but not executed: the serving system combines TF–IDF, scikit-learn multi-output estimators, custom calibration and conformal metadata, and no supported converter is installed. Introducing an unverified conversion could change sparse preprocessing or calibrated outputs. The genuine local model already meets interactive latency on CPU.

Raw measurements: `reports/phase3_performance.json`.
