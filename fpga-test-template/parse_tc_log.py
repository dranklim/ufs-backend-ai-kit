#!/usr/bin/env python3
"""Zero-dependency parser for FPGA structured [TC_*] UART logs.

Parses:
    [TC_START]  id=... params=... seed=...
    [TC_FAIL]   id=... stage=... line=... err=... exp=... act=...
    [TC_DUMP]   regs=... trace=...
    [TC_RESULT] id=... status=PASS|FAIL|TIMEOUT time_us=...

Usage:
    python3 fpga-test-template/parse_tc_log.py <uart_log.txt> [--json out.json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

LINE_RE = re.compile(r"^\[(TC_(?:START|FAIL|DUMP|RESULT))\]\s+(.*)$")


def parse_log(text: str) -> dict[str, Any]:
    results: list[dict[str, str]] = []
    failures: list[dict[str, Any]] = []
    active_ctx: dict[str, str] = {}
    last_fail: dict[str, Any] | None = None

    for raw in text.splitlines():
        m = LINE_RE.match(raw.strip())
        if not m:
            continue
        tag, body = m.group(1), m.group(2)

        if tag == "TC_START":
            active_ctx = {"start": body}
            last_fail = None
        elif tag == "TC_FAIL":
            last_fail = {"fail": body, "start": active_ctx.get("start", ""), "dumps": []}
            failures.append(last_fail)
        elif tag == "TC_DUMP":
            if last_fail is not None:
                last_fail["dumps"].append(body)
        elif tag == "TC_RESULT":
            entry: dict[str, str] = {}
            for tok in body.split():
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    entry[k] = v
            results.append(entry)

    counts = {"PASS": 0, "FAIL": 0, "TIMEOUT": 0, "OTHER": 0}
    for r in results:
        st = r.get("status", "OTHER").upper()
        counts[st if st in counts else "OTHER"] += 1

    return {"summary": counts, "results": results, "failures": failures}


def main() -> int:
    parser = argparse.ArgumentParser(description="Parse structured [TC_*] FPGA UART logs.")
    parser.add_argument("logfile", help="Path to captured UART log file")
    parser.add_argument("--json", dest="json_out", help="Optional path to write JSON summary")
    args = parser.parse_args()

    path = Path(args.logfile)
    if not path.is_file():
        print(f"[ERROR] File not found: {path}", file=sys.stderr)
        return 2

    data = parse_log(path.read_text(encoding="utf-8", errors="replace"))
    s = data["summary"]
    print(f"Summary: PASS={s['PASS']} FAIL={s['FAIL']} TIMEOUT={s['TIMEOUT']} OTHER={s['OTHER']}")

    if data["failures"]:
        print("\n=== Failure Packets (ready for AI root-cause analysis) ===")
        for idx, f in enumerate(data["failures"], 1):
            print(f"\n--- Failure #{idx} ---")
            if f["start"]:
                print(f"[TC_START] {f['start']}")
            print(f"[TC_FAIL]  {f['fail']}")
            for d in f["dumps"]:
                print(f"[TC_DUMP]  {d}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nWrote JSON report to {args.json_out}")

    return 1 if (s["FAIL"] > 0 or s["TIMEOUT"] > 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
