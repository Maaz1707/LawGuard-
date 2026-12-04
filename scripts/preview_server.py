#!/usr/bin/env python3
"""Adapter for the managed local preview daemon's Vite-style CLI flags."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--strictPort", action="store_true")
    args, _ = parser.parse_known_args()
    uvicorn.run("services.api.app:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
