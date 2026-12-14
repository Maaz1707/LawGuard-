#!/usr/bin/env python3
"""Run the built website and real local API together; never substitutes mock models."""
import argparse
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check local assets without starting servers")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--api-port", type=int, default=3001)
    args = parser.parse_args()
    required = ["artifacts/tfidf_logreg/model.joblib", "artifacts/tfidf_logreg_calibrated/calibration.joblib",
                "apps/web-next/.next/standalone/server.js"]
    missing = [name for name in required if not (ROOT / name).is_file()]
    if missing:
        parser.error("Missing local assets: " + ", ".join(missing) + ". See README recovery instructions.")
    if args.check:
        print("Local model, calibration and production web build are present.")
        return
    env = dict(os.environ)
    env.setdefault("LAWGUARD_SECRET_KEY", secrets.token_urlsafe(48))
    env.setdefault("LAWGUARD_ALLOW_BOOTSTRAP", "0")
    env.setdefault("LAWGUARD_GUEST_ACCESS", "1")
    env.setdefault("OPENBLAS_NUM_THREADS", "1")
    env.setdefault("OMP_NUM_THREADS", "1")
    processes = []
    try:
        api = subprocess.Popen([sys.executable, "-m", "uvicorn", "services.api.app:app", "--host",
                                "127.0.0.1", "--port", str(args.api_port)], cwd=ROOT, env=env)
        processes.append(api)
        for _ in range(60):
            if api.poll() is not None:
                raise RuntimeError("API exited before becoming ready")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{args.api_port}/api/v3/health", timeout=2) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("API health check timed out")
        env.update(HOSTNAME="0.0.0.0", PORT=str(args.port),
                   LAWGUARD_API_INTERNAL_URL=f"http://127.0.0.1:{args.api_port}")
        env.pop("VERCEL", None)
        processes.append(subprocess.Popen(["node", ".next/standalone/server.js"], cwd=ROOT / "apps/web-next", env=env))
        print(f"Local LawGuard: http://localhost:{args.port} (isolated guest sessions)", flush=True)
        while all(process.poll() is None for process in processes):
            time.sleep(1)
        raise RuntimeError("A service exited; shutting down both services")
    except KeyboardInterrupt:
        pass
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    main()
