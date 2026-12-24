#!/usr/bin/env python3
"""Zero-dependency exact lookup tool for register/bitfield/command tables (CSV or JSON).

Use this instead of RAG or LLM memory for exact register addresses, bitfields,
reset values, or NAND command codes.

Usage:
    python3 scripts/query_reg.py <file.csv|file.json> <keyword> [--limit 20]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


def search_csv(path: Path, keyword: str, limit: int) -> list[dict[str, str]]:
    kw = keyword.lower()
    hits: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            haystack = " ".join(str(v) for v in row.values() if v is not None).lower()
            if kw in haystack:
                hits.append({k: (v or "") for k, v in row.items()})
                if len(hits) >= limit:
                    break
    return hits


def search_json(path: Path, keyword: str, limit: int) -> list[Any]:
    kw = keyword.lower()
    data = json.loads(path.read_text(encoding="utf-8"))
    items: list[Any]
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = [{k: v} for k, v in data.items()]
    else:
        return []

    hits: list[Any] = []
    for item in items:
        serialized = json.dumps(item, ensure_ascii=False).lower()
        if kw in serialized:
            hits.append(item)
            if len(hits) >= limit:
                break
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description="Exact lookup in CSV/JSON register tables.")
    parser.add_argument("file", help="Path to CSV or JSON register table")
    parser.add_argument("keyword", help="Case-insensitive substring to search")
    parser.add_argument("--limit", type=int, default=20, help="Max results to print (default: 20)")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"[ERROR] File not found: {path}", file=sys.stderr)
        return 2

    suffix = path.suffix.lower()
    if suffix == ".csv":
        hits = search_csv(path, args.keyword, args.limit)
    elif suffix == ".json":
        hits = search_json(path, args.keyword, args.limit)
    else:
        print(f"[ERROR] Unsupported file type '{suffix}' (use .csv or .json)", file=sys.stderr)
        return 2

    if not hits:
        print(f"No matches for '{args.keyword}' in {path}")
        return 1

    print(f"Found {len(hits)} match(es) in {path} (limit={args.limit}):\n")
    for idx, hit in enumerate(hits, 1):
        print(f"--- Match #{idx} ---")
        print(json.dumps(hit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
