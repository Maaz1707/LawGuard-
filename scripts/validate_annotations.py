#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.common.schemas import BenchmarkAnnotation


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    failures = []
    count = 0
    with args.path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            count += 1
            try:
                BenchmarkAnnotation.model_validate(json.loads(line))
            except (ValidationError, json.JSONDecodeError) as exc:
                failures.append({"line": line_number, "error": str(exc)})
    print(json.dumps({"records": count, "invalid": len(failures), "failures": failures[:50]}, indent=2))
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()

