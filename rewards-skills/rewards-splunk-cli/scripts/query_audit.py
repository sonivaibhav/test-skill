#!/usr/bin/env python3
"""Append-only log of executed SPL.

Serves two purposes: an audit trail of what was run against production, and the
data behind the library-promotion rule — a query that shows up three times is a
candidate for assets/queries.yaml.

SPL is redacted before writing, since a query can carry a literal account number
in a filter.

Usage:
    query_audit.py log --spl '...' --env prod --sid 123.45 --scanned 120000 --duration 4.2
    query_audit.py candidates          # queries run 3+ times, not yet in the library
    query_audit.py stats
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = Path(os.environ.get("SPLUNK_AUDIT_LOG", SKILL_ROOT / ".audit" / "queries.jsonl"))
REDACT = SKILL_ROOT / "scripts" / "redact.py"


def normalize(spl):
    """Collapse whitespace and blank out literals so the same query shape with
    different parameters hashes identically."""
    s = re.sub(r"\s+", " ", spl.strip())
    s = re.sub(r'"[^"]*"', '"?"', s)
    s = re.sub(r"TERM\([^)]*\)", "TERM(?)", s)
    s = re.sub(r"\b\d{4,}\b", "?", s)
    s = re.sub(r"earliest=\S+", "earliest=?", s)
    s = re.sub(r"latest=\S+", "latest=?", s)
    return s


def redact(text):
    if not REDACT.exists():
        return text
    try:
        r = subprocess.run(
            [sys.executable, str(REDACT)],
            input=text, capture_output=True, text=True, timeout=10,
        )
        return r.stdout if r.returncode == 0 else "[REDACTION-FAILED]"
    except Exception:
        return "[REDACTION-FAILED]"


def cmd_log(args):
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    shape = normalize(args.spl)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "user": os.environ.get("USER") or os.environ.get("USERNAME") or "unknown",
        "env": args.env,
        "spl": redact(args.spl),
        "shape_hash": hashlib.sha256(shape.encode()).hexdigest()[:12],
        "shape": redact(shape),
        "sid": args.sid,
        "scanned": args.scanned,
        "duration_s": args.duration,
        "query_id": args.query_id,
    }

    with LOG_PATH.open("a") as f:
        f.write(json.dumps(entry) + "\n")

    if not args.quiet:
        print(f"logged {entry['shape_hash']} -> {LOG_PATH}")


def read_log():
    if not LOG_PATH.exists():
        return []
    out = []
    for line in LOG_PATH.read_text().splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def library_ids():
    path = SKILL_ROOT / "assets" / "queries.yaml"
    if not path.exists():
        return set()
    return set(re.findall(r"^\s*-\s*id:\s*(\S+)", path.read_text(), re.M))


def cmd_candidates(args):
    entries = read_log()
    if not entries:
        print("no audit entries yet")
        return

    known = library_ids()
    ad_hoc = [e for e in entries if not e.get("query_id")]
    counts = Counter(e["shape_hash"] for e in ad_hoc)

    promoted = [(h, c) for h, c in counts.most_common() if c >= args.threshold]
    if not promoted:
        print(f"no ad-hoc query run {args.threshold}+ times yet")
        return

    print(f"Promotion candidates (run {args.threshold}+ times, not in library):\n")
    for h, count in promoted:
        sample = next(e for e in ad_hoc if e["shape_hash"] == h)
        print(f"  {h}  ×{count}")
        print(f"    {sample['shape'][:160]}")
        print()
    print(f"{len(known)} queries currently in assets/queries.yaml")


def cmd_stats(args):
    entries = read_log()
    if not entries:
        print("no audit entries yet")
        return

    scanned = [e["scanned"] for e in entries if e.get("scanned")]
    durations = [e["duration_s"] for e in entries if e.get("duration_s")]

    print(f"Total queries:    {len(entries)}")
    print(f"Distinct shapes:  {len(set(e['shape_hash'] for e in entries))}")
    print(f"By environment:   {dict(Counter(e['env'] for e in entries))}")
    if scanned:
        print(f"Events scanned:   total {sum(scanned):,}  avg {sum(scanned)//len(scanned):,}")
    if durations:
        print(f"Duration:         avg {sum(durations)/len(durations):.2f}s  max {max(durations):.2f}s")


def main():
    ap = argparse.ArgumentParser(description="Audit log for executed SPL.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    lg = sub.add_parser("log")
    lg.add_argument("--spl", required=True)
    lg.add_argument("--env", default=os.environ.get("SPLUNK_ENV", "prod"))
    lg.add_argument("--sid", default=None)
    lg.add_argument("--scanned", type=int, default=None)
    lg.add_argument("--duration", type=float, default=None)
    lg.add_argument("--query-id", default=None, help="ID from assets/queries.yaml, if applicable")
    lg.add_argument("--quiet", action="store_true")
    lg.set_defaults(func=cmd_log)

    cd = sub.add_parser("candidates")
    cd.add_argument("--threshold", type=int, default=3)
    cd.set_defaults(func=cmd_candidates)

    st = sub.add_parser("stats")
    st.set_defaults(func=cmd_stats)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
