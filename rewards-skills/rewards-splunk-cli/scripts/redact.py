#!/usr/bin/env python3
"""Mask sensitive values in Splunk output before display.

Reads patterns from config/redaction.yaml and applies them to stdin, or to a
string passed with --text. Fails closed: if a pattern is malformed, nothing is
emitted rather than emitting unmasked text.

Usage:
    splunk_cli.py search '...' | redact.py
    redact.py --text "some output"
    redact.py --check          # validate patterns compile
"""

import argparse
import re
import sys
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "redaction.yaml"


def load_patterns():
    if not CONFIG_PATH.exists():
        sys.exit(f"error: redaction config not found at {CONFIG_PATH}")

    text = CONFIG_PATH.read_text()

    try:
        import yaml  # type: ignore
    except ImportError:
        sys.exit(
            "error: PyYAML required for redaction. Install with: pip install pyyaml\n"
            "Refusing to emit output unredacted."
        )

    data = yaml.safe_load(text) or {}
    raw = data.get("patterns", [])

    compiled = []
    for entry in raw:
        name = entry.get("name", "<unnamed>")
        try:
            compiled.append({
                "name": name,
                "regex": re.compile(entry["regex"]),
                "replacement": entry.get("replacement", "[REDACTED]"),
                "partial_keep": entry.get("partial_keep"),
            })
        except (re.error, KeyError) as exc:
            sys.exit(f"error: pattern '{name}' is invalid: {exc}")

    return compiled, data.get("settings", {})


def _luhn_valid(digits):
    """PAN pattern catches order numbers and timestamps too. Luhn cuts false positives."""
    total, parity = 0, len(digits) % 2
    for i, ch in enumerate(digits):
        d = int(ch)
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def apply(text, patterns):
    for p in patterns:
        if p["name"] == "pan_16_digit":
            def pan_sub(m):
                digits = re.sub(r"\D", "", m.group(0))
                if 13 <= len(digits) <= 19 and _luhn_valid(digits):
                    return p["replacement"]
                return m.group(0)
            text = p["regex"].sub(pan_sub, text)

        elif p["partial_keep"] == "domain":
            def domain_sub(m):
                value = m.group(0)
                return f"[EMAIL]@{value.split('@', 1)[1]}" if "@" in value else p["replacement"]
            text = p["regex"].sub(domain_sub, text)

        else:
            text = p["regex"].sub(p["replacement"], text)

    return text


def main():
    ap = argparse.ArgumentParser(description="Redact sensitive values from Splunk output.")
    ap.add_argument("--text", help="Text to redact (default: read stdin)")
    ap.add_argument("--check", action="store_true", help="Validate patterns and exit")
    args = ap.parse_args()

    patterns, settings = load_patterns()

    if args.check:
        for p in patterns:
            print(f"ok  {p['name']}")
        print(f"\n{len(patterns)} patterns valid.")
        return

    source = args.text if args.text is not None else sys.stdin.read()

    try:
        sys.stdout.write(apply(source, patterns))
    except Exception as exc:
        if settings.get("fail_open"):
            sys.stdout.write(source)
        else:
            sys.exit(f"error: redaction failed ({exc}); output suppressed")


if __name__ == "__main__":
    main()
