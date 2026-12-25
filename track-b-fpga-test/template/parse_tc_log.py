#!/usr/bin/env python3
"""Zero-dependency parser for FPGA structured [TC_*] UART logs (Python 3.6+ compatible).

Parses (tolerating leading host timestamps, UART prefixes, and ANSI color codes):
    [TC_START]  id=... params=... seed=...
    [TC_FAIL]   id=... stage=... line=... err=... exp=... act=...
    [TC_DUMP]   id=... kind=regs|trace data=...   (also supports legacy regs=... trace=...)
    [TC_RESULT] id=... status=PASS|FAIL|TIMEOUT|SKIP time_us=...
    [TC_ABORT]  reason=... case=...

Exit code policy (zero false-greens):
    Returns 0 ONLY when >=1 test completed and FAIL == 0, TIMEOUT == 0, OTHER == 0,
    orphan_starts == 0, aborts == 0, and failures list is empty.

Usage:
    python3 template/parse_tc_log.py <uart_log.txt> [--json out.json]
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")
TAG_RE = re.compile(r"\[(TC_(?:START|FAIL|DUMP|RESULT|ABORT))\]\s+(.*)$")
ID_RE = re.compile(r"(?:^|\s)id=([^\s]+)")


def extract_id(body: str) -> Optional[str]:
    m = ID_RE.search(body)
    return m.group(1) if m else None


def parse_kv(body: str) -> Dict[str, str]:
    entry = {}  # type: Dict[str, str]
    for tok in body.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            entry[k] = v
    return entry


def parse_log(text: str) -> Dict[str, Any]:
    results = []  # type: List[Dict[str, str]]
    failures = []  # type: List[Dict[str, Any]]
    aborts = []  # type: List[str]

    # Keyed by case id to prevent cross-contamination when multi-Die logs interleave
    open_starts = {}  # type: Dict[str, str]
    open_fails = {}  # type: Dict[str, Dict[str, Any]]
    last_id = None  # type: Optional[str]

    for raw in text.splitlines():
        clean = ANSI_RE.sub("", raw).strip()
        m = TAG_RE.search(clean)
        if not m:
            continue
        tag, body = m.group(1), m.group(2).strip()
        cid = extract_id(body)

        if tag == "TC_START":
            key = cid or "__anon__"
            # If previous run with same id never emitted TC_RESULT, record orphan crash/hang
            if key in open_starts:
                failures.append({
                    "id": key,
                    "start": open_starts[key],
                    "fail": "id=%s reason=ORPHAN_START_REENTERED" % key,
                    "dumps": [],
                })
            open_starts[key] = body
            open_fails.pop(key, None)
            last_id = key

        elif tag == "TC_FAIL":
            key = cid or last_id or "__anon__"
            pkt = open_fails.get(key)
            if pkt is None:
                pkt = {
                    "id": key,
                    "start": open_starts.get(key, ""),
                    "fail": body,
                    "dumps": [],
                }
                open_fails[key] = pkt
                failures.append(pkt)
            else:
                pkt["fail"] = pkt["fail"] + " | " + body
            last_id = key

        elif tag == "TC_DUMP":
            key = cid or last_id or "__anon__"
            pkt = open_fails.get(key)
            if pkt is None:
                pkt = {
                    "id": key,
                    "start": open_starts.get(key, ""),
                    "fail": "id=%s reason=DUMP_WITHOUT_TC_FAIL" % key,
                    "dumps": [],
                }
                open_fails[key] = pkt
                failures.append(pkt)
            pkt["dumps"].append(body)

        elif tag == "TC_RESULT":
            entry = parse_kv(body)
            key = entry.get("id") or last_id or "__anon__"
            st = entry.get("status", "OTHER").upper()
            results.append(entry)

            # Synthesize failure packet if FAIL/TIMEOUT/OTHER had no preceding [TC_FAIL]
            if st not in ("PASS", "SKIP") and key not in open_fails:
                failures.append({
                    "id": key,
                    "start": open_starts.get(key, ""),
                    "fail": "id=%s status=%s reason=RESULT_WITHOUT_TC_FAIL (%s)" % (key, st, body),
                    "dumps": [],
                })

            open_starts.pop(key, None)
            open_fails.pop(key, None)

        elif tag == "TC_ABORT":
            aborts.append(body)
            failures.append({
                "id": extract_id(body) or "SUITE_ABORT",
                "start": "",
                "fail": "SUITE_ABORT " + body,
                "dumps": [],
            })

    # Any remaining open_starts means board hung, crashed, or disconnected mid-test
    orphan_ids = list(open_starts.keys())
    for key in orphan_ids:
        if key not in open_fails:
            failures.append({
                "id": key,
                "start": open_starts[key],
                "fail": "id=%s reason=ORPHAN_START_NO_RESULT (board hung/reset/UART truncated)" % key,
                "dumps": [],
            })

    counts = {"PASS": 0, "FAIL": 0, "TIMEOUT": 0, "SKIP": 0, "OTHER": 0}
    for r in results:
        st = r.get("status", "OTHER").upper()
        counts[st if st in counts else "OTHER"] += 1

    ok = (
        len(results) > 0
        and counts["FAIL"] == 0
        and counts["TIMEOUT"] == 0
        and counts["OTHER"] == 0
        and len(orphan_ids) == 0
        and len(aborts) == 0
        and len(failures) == 0
    )

    return {
        "ok": ok,
        "summary": counts,
        "total_results": len(results),
        "orphan_starts": orphan_ids,
        "aborts": aborts,
        "results": results,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Parse structured [TC_*] FPGA UART logs.")
    parser.add_argument("logfile", help="Path to captured UART log file")
    parser.add_argument("--json", dest="json_out", help="Optional path to write JSON summary")
    args = parser.parse_args()

    path = Path(args.logfile)
    if not path.is_file():
        print("[ERROR] File not found: %s" % path, file=sys.stderr)
        return 2

    data = parse_log(path.read_text(encoding="utf-8", errors="replace"))
    s = data["summary"]
    print(
        "Summary: PASS=%d FAIL=%d TIMEOUT=%d SKIP=%d OTHER=%d (total_results=%d, orphan_starts=%d, aborts=%d)"
        % (
            s["PASS"],
            s["FAIL"],
            s["TIMEOUT"],
            s["SKIP"],
            s["OTHER"],
            data["total_results"],
            len(data["orphan_starts"]),
            len(data["aborts"]),
        )
    )

    if data["total_results"] == 0 and not data["failures"]:
        print("[ERROR] No [TC_START] or [TC_RESULT] lines found in log (check UART capture/baudrate).", file=sys.stderr)

    if data["failures"]:
        print("\n=== Failure Packets (ready for AI root-cause analysis) ===")
        for idx, f in enumerate(data["failures"], 1):
            print("\n--- Failure #%d (id=%s) ---" % (idx, f.get("id", "?")))
            if f["start"]:
                print("[TC_START] %s" % f["start"])
            print("[TC_FAIL]  %s" % f["fail"])
            for d in f["dumps"]:
                print("[TC_DUMP]  %s" % d)

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print("\nWrote JSON report to %s" % out_path)

    return 0 if data["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
