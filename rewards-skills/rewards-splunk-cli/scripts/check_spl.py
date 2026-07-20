#!/usr/bin/env python3
"""Check SPL against the performance and safety rules before executing it.

Catches the mistakes that produce slow queries or misleading results — an
unbounded window, a post-search filter that should be in the base search, a
leading wildcard, `transaction` where `stats` would be safe.

Exit codes: 0 clean or warnings only, 1 blocking errors found.

Usage:
    check_spl.py '<SPL>'
    check_spl.py '<SPL>' --env prod
    check_spl.py '<SPL>' --strict     # treat warnings as blocking
"""

import argparse
import re
import sys
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "config" / "environments.yaml"


def max_window_hours(env):
    if not CONFIG.exists():
        return 24
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(CONFIG.read_text()) or {}
        return data.get("environments", {}).get(env, {}).get("max_window_hours", 24)
    except ImportError:
        m = re.search(rf"{env}:.*?max_window_hours:\s*(\d+)", CONFIG.read_text(), re.S)
        return int(m.group(1)) if m else 24


def parse_window_hours(spl):
    """Return the window size in hours, or None if not a simple relative window."""
    m = re.search(r"earliest\s*=\s*-?(\d+)([smhdw])", spl)
    if not m:
        return None
    n, unit = int(m.group(1)), m.group(2)
    return n * {"s": 1 / 3600, "m": 1 / 60, "h": 1, "d": 24, "w": 168}[unit]


def check(spl, env, strict=False):
    errors, warnings = [], []
    generating = spl.strip().startswith("|")

    if not generating and not re.search(r"\bindex\s*=", spl):
        errors.append(
            "No index= in the base search. Bare searches scan every index the "
            "account can read."
        )

    if not re.search(r"\bearliest\s*=", spl):
        errors.append(
            "No earliest= — the search is unbounded. Unbounded searches on this "
            "dataset time out and return partial results that look complete."
        )

    hours = parse_window_hours(spl)
    limit = max_window_hours(env)
    if hours and hours > limit:
        errors.append(
            f"Window is {hours:g}h, above the {limit}h limit for '{env}'. "
            f"Confirm with the user before running."
        )

    if re.search(r"(?<![\w*])\*\w", spl):
        errors.append(
            "Leading wildcard (*foo) forces a full index scan. Anchor the term "
            "or use TERM()."
        )

    # `| where field <op> literal` is a filter that belongs in the base search.
    for m in re.finditer(r"\|\s*where\s+([^|]+)", spl):
        clause = m.group(1).strip()
        simple = re.match(r"^\w+\s*(>=|<=|!=|>|<|=)\s*[\"']?[\w.\-]+[\"']?$", clause)
        # Post-stats filtering is legitimate; only flag it pre-aggregate.
        before = spl[: m.start()]
        post_aggregate = re.search(r"\|\s*(stats|tstats|chart|timechart|eventstats)\b", before)
        if simple and not post_aggregate:
            warnings.append(
                f"`| where {clause}` filters after retrieval. Move it into the "
                f"base search to filter at the index layer."
            )

    if re.search(r"\btransaction\b", spl):
        warnings.append(
            "`transaction` is memory-bound and truncates silently under pressure. "
            "Prefer `stats earliest(_time) latest(_time) values(...) by <key>`."
        )

    if not generating:
        fields_pos = spl.find("| fields")
        table_pos = spl.find("| table")
        if fields_pos == -1 and table_pos > -1:
            warnings.append(
                "`| table` without an earlier `| fields`. `table` selects at display "
                "time; `fields` cuts the payload moving between indexers and search head."
            )

    if re.search(r"\bresponseMs\b", spl) and not re.search(r"responseMs\s*/\s*1000", spl):
        if re.search(r"\|\s*(table|fields)\b[^|]*responseMs", spl):
            warnings.append(
                "responseMs is displayed without conversion. It is microseconds — "
                "divide by 1000000 for seconds before showing it."
            )

    high_card = re.findall(r"\b(profileId|traceId|SM_CIGPROFILEID)\s*=\s*[\"']?([\w\-]+)", spl)
    if high_card and "TERM(" not in spl:
        names = ", ".join(sorted(set(f[0] for f in high_card)))
        warnings.append(f"Consider TERM() for high-cardinality fields ({names}) to hit the index directly.")

    return errors, (warnings if not strict else []), (warnings if strict else [])


def main():
    ap = argparse.ArgumentParser(description="Validate SPL against rewards query rules.")
    ap.add_argument("spl")
    ap.add_argument("--env", default="prod")
    ap.add_argument("--strict", action="store_true", help="Treat warnings as blocking")
    args = ap.parse_args()

    errors, warnings, strict_errors = check(args.spl, args.env, args.strict)
    errors = errors + strict_errors

    for e in errors:
        print(f"BLOCK  {e}", file=sys.stderr)
    for w in warnings:
        print(f"WARN   {w}", file=sys.stderr)

    if not errors and not warnings:
        print("ok — no issues found")

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
