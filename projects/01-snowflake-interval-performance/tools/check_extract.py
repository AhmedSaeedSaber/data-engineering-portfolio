#!/usr/bin/env python3
"""Check the generated extract against the manifest it was written with."""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"


def main() -> int:
    manifest = json.loads((RAW / "manifest.json").read_text())
    failures = []
    for item in manifest["extracts"]:
        path = RAW / item["file"]
        if not path.exists():
            failures.append(f"{item['file']}: missing")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            rows = sum(1 for _ in handle) - 1
        if digest != item["sha256"]:
            failures.append(f"{item['file']}: sha256 differs")
        if rows != item["rows"]:
            failures.append(f"{item['file']}: {rows} rows, manifest says {item['rows']}")
        print(f"{item['file']}: {rows} rows, sha256 ok")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"{len(manifest['extracts'])} extracts match the manifest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
