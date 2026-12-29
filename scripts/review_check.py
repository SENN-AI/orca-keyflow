#!/usr/bin/env python3
"""Check a review budget from verified snapshots. No API calls or dispatches."""

import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import re
import sys

STATES = {"unknown", "not_started", "active", "failed", "reported"}
STARTED = {"active", "failed", "reported"}


def identifier(value):
    return (
        re.fullmatch(r"\w[\w./:#@+-]{0,255}", value) is not None
        and value.casefold() not in {"unknown", "none", "null", "n/a", "未知"}
    )


def evaluate(args, lines):
    """Deduplicate attempts by their original ID, regardless of the source."""
    records = {}
    missing = set()
    if not args.complete:
        missing.add("incomplete")
    for line in lines:
        parts = line.split()
        if len(parts) != 4 or not all(map(identifier, parts[:3])) or parts[3] not in STATES:
            missing.add("invalid")
            continue
        change, key, revision, state = parts
        if change != args.change:
            missing.add("wrong_change")
            continue
        records.setdefault(key, set()).add((revision, state))
        if state == "unknown":
            missing.add("unknown")
    if not records:
        missing.add("empty")

    # Never use input order to resolve contradictory snapshots.
    current = []
    for snapshots in records.values():
        if len(snapshots) == 1:
            current.extend(snapshots)
        else:
            missing.add("conflict")

    started = sum(state in STARTED for _, state in current)
    reported = current.count((args.head, "reported"))
    stop = set()
    if any(state == "active" for _, state in current):
        stop.add("active")
    if reported:
        stop.add("already_reviewed")
    if started >= args.limit:
        stop.add("limit")
    summary = {
        "started": started,
        "reported_at_head": reported,
        "limit": args.limit,
        "reasons": sorted(missing | stop) or ["room"],
    }
    return summary, 2 if missing else (1 if stop else 0)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Each row contains CHANGE ATTEMPT REVISION STATE. "
               "Exit 0 means room, 1 means stop, 2 means check evidence or arguments.",
        allow_abbrev=False,
    )
    parser.add_argument("change", help="Stable change key shared by all review attempts")
    parser.add_argument("head", help="Current revision or content fingerprint")
    parser.add_argument("--limit", type=int, required=True, help="Applicable positive review cap")
    parser.add_argument("--input", type=Path, help="UTF-8 snapshot file (default: stdin)")
    parser.add_argument("--complete", action="store_true", help="All sources were reconciled")
    args = parser.parse_args()
    if args.limit < 1 or not identifier(args.change) or not identifier(args.head):
        parser.error("Provide valid identifiers and a positive limit.")
    if args.input is None and sys.stdin.isatty():
        parser.error("Pipe snapshots on stdin or provide --input.")
    try:
        if args.input is None:
            sys.stdin.reconfigure(encoding="utf-8-sig", errors="strict")
            source = nullcontext(sys.stdin)
        else:
            source = args.input.open(encoding="utf-8-sig")
        with source as lines:
            summary, code = evaluate(args, lines)
    except (OSError, UnicodeError):
        print(json.dumps({"reasons": ["input_error"]}))
        return 2
    print(json.dumps(summary))
    return code


if __name__ == "__main__":
    sys.exit(main())
