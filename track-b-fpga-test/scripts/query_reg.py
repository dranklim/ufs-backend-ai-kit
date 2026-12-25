#!/usr/bin/env python3
"""Zero-dependency deterministic lookup tool for register/bitfield/command tables (CSV or JSON).

Compatible with Python 3.6+. Use this instead of RAG or LLM memory for exact register
addresses, bitfields, reset values, or NAND command codes.
(If your register table is in Excel .xlsx or IP-XACT .xml, export it to .csv or .json first.)

Usage:
    python3 query_reg.py <file.csv|file.json> <keyword> [--limit 20] [--exact] [--col name]
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def read_text_with_fallback(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "gb18030", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def make_matcher(keyword: str, exact: bool):
    kw = keyword.lower()
    if exact:
        # Match whole token / identifier / hex value rather than arbitrary substring
        pat = re.compile(r"(?<![a-z0-9_])" + re.escape(kw) + r"(?![a-z0-9_])")
        return lambda s: bool(pat.search(s.lower()))
    return lambda s: kw in s.lower()


def search_csv(
    path: Path, keyword: str, limit: int, exact: bool, col: Optional[str]
) -> Tuple[List[Dict[str, Any]], int]:
    text = read_text_with_fallback(path)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return [], 0

    # Skip leading single-cell Excel title/banner rows if followed by a multi-column header
    start_idx = 0
    while start_idx + 1 < min(len(lines), 6):
        if lines[start_idx].count(",") == 0 and lines[start_idx + 1].count(",") >= 1:
            start_idx += 1
        else:
            break

    matcher = make_matcher(keyword, exact)
    col_lc = col.lower() if col else None
    hits = []  # type: List[Dict[str, Any]]
    total = 0

    reader = csv.DictReader(lines[start_idx:], restkey="_extra_cols")
    for row in reader:
        clean_row = {}  # type: Dict[str, Any]
        matched = False
        for k, v in row.items():
            key_str = "_extra_cols" if k is None else str(k).strip()
            val_obj = v if isinstance(v, list) else ("" if v is None else str(v).strip())
            clean_row[key_str] = val_obj
            if col_lc and key_str.lower() != col_lc:
                continue
            val_text = " ".join(val_obj) if isinstance(val_obj, list) else val_obj
            if matcher(val_text):
                matched = True

        if matched:
            total += 1
            if limit > 0 and len(hits) < limit:
                hits.append(clean_row)

    return hits, total


def extract_json_records(data: Any, prefix: str = "") -> List[Any]:
    """Unwrap nested module/register JSON structures into individual register records."""
    if isinstance(data, list):
        records = []  # type: List[Any]
        for item in data:
            if isinstance(item, dict):
                # Check if item is a module container holding a nested 'registers' list
                sub_lists = [
                    (k, v) for k, v in item.items()
                    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)
                    and k.lower() in ("registers", "regs", "items", "entries", "commands")
                ]
                if sub_lists:
                    mod_name = str(item.get("module") or item.get("name") or prefix or "")
                    for _, sub in sub_lists:
                        records.extend(extract_json_records(sub, mod_name))
                else:
                    if prefix and "_module" not in item:
                        tagged = {"_module": prefix}
                        tagged.update(item)
                        records.append(tagged)
                    else:
                        records.append(item)
            else:
                records.append(item)
        return records

    if isinstance(data, dict):
        # Case 1: wrapper dict like {"module": "NFC", "registers": [...]}
        list_fields = [
            (k, v) for k, v in data.items()
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)
        ]
        if list_fields:
            mod_name = str(data.get("module") or data.get("name") or prefix or "")
            out = []  # type: List[Any]
            for k, v in list_fields:
                out.extend(extract_json_records(v, mod_name or k))
            return out

        # Case 2: map of register_name -> register_object_or_addr
        out = []
        for k, v in data.items():
            if isinstance(v, dict):
                rec = {"_key": k}
                rec.update(v)
                out.append(rec)
            else:
                out.append({k: v})
        return out

    return [data]


def values_to_strings(obj: Any, col_lc: Optional[str]) -> List[str]:
    out = []  # type: List[str]
    if isinstance(obj, dict):
        for k, v in obj.items():
            if col_lc and str(k).lower() != col_lc:
                if isinstance(v, (dict, list)):
                    out.extend(values_to_strings(v, col_lc))
                continue
            if isinstance(v, (dict, list)):
                out.extend(values_to_strings(v, None))
            elif v is not None:
                out.append(str(v))
    elif isinstance(obj, list):
        for item in obj:
            out.extend(values_to_strings(item, col_lc))
    elif obj is not None and not col_lc:
        out.append(str(obj))
    return out


def search_json(
    path: Path, keyword: str, limit: int, exact: bool, col: Optional[str]
) -> Tuple[List[Any], int]:
    text = read_text_with_fallback(path)
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ValueError("Invalid JSON in %s: %s" % (path, exc))

    records = extract_json_records(data)
    matcher = make_matcher(keyword, exact)
    col_lc = col.lower() if col else None

    hits = []  # type: List[Any]
    total = 0
    for rec in records:
        candidates = values_to_strings(rec, col_lc)
        if any(matcher(s) for s in candidates):
            total += 1
            if limit > 0 and len(hits) < limit:
                hits.append(rec)
    return hits, total


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic lookup in CSV/JSON register tables.")
    parser.add_argument("file", help="Path to CSV or JSON register/command table")
    parser.add_argument("keyword", help="Search string (substring by default, token with --exact)")
    parser.add_argument("--limit", type=int, default=20, help="Max matches to display (default: 20)")
    parser.add_argument("--exact", action="store_true", help="Match whole identifier/hex token boundaries")
    parser.add_argument("--col", default=None, help="Restrict search to a specific column/field name")
    args = parser.parse_args()

    if args.limit < 0:
        print("[ERROR] --limit must be >= 0", file=sys.stderr)
        return 2

    path = Path(args.file)
    if not path.is_file():
        print("[ERROR] File not found: %s" % path, file=sys.stderr)
        return 2

    suffix = path.suffix.lower()
    try:
        if suffix in (".csv", ".tsv"):
            hits, total = search_csv(path, args.keyword, args.limit, args.exact, args.col)
        elif suffix == ".json":
            hits, total = search_json(path, args.keyword, args.limit, args.exact, args.col)
        else:
            print(
                "[ERROR] Unsupported file type '%s' (export Excel/XML/headers to .csv or .json first)" % suffix,
                file=sys.stderr,
            )
            return 2
    except ValueError as exc:
        print("[ERROR] %s" % exc, file=sys.stderr)
        return 2

    if total == 0:
        print("No matches for '%s' in %s" % (args.keyword, path))
        return 1

    print("Found %d total match(es) in %s (showing %d):\n" % (total, path, len(hits)))
    for idx, hit in enumerate(hits, 1):
        print("--- Match #%d ---" % idx)
        print(json.dumps(hit, ensure_ascii=False, indent=2))

    if total > len(hits):
        print(
            "\n[WARN] TRUNCATED: %d additional match(es) omitted! "
            "Re-run with --exact, --col <field>, a more specific keyword, or higher --limit."
            % (total - len(hits)),
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
