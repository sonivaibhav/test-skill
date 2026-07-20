#!/usr/bin/env python3
"""Build a Splunk Search UI deeplink from raw SPL or a completed job SID.

Host is resolved from config/environments.yaml via --env or $SPLUNK_ENV so the
same SPL produces a working link in UAT and prod without editing the URL.

Usage:
    splunk_link.py --spl 'index=foo error' --env prod
    splunk_link.py --spl '| tstats count where index=foo by host'
    splunk_link.py --sid 1721394857.12345 --env uat
    splunk_link.py --spl '...' --earliest -4h --latest now
"""

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import quote

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "environments.yaml"

# Generating commands begin the pipeline themselves; everything else needs the
# implicit `search` prefix or the UI opens with a syntax error.
GENERATING_PREFIXES = ("|", "search ", "|tstats", "| tstats")


def load_environments():
    """Read environments.yaml. Falls back to a minimal parser if PyYAML is absent."""
    if not CONFIG_PATH.exists():
        sys.exit(f"error: config not found at {CONFIG_PATH}")

    text = CONFIG_PATH.read_text()

    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text) or {}
        return data.get("environments", {})
    except ImportError:
        pass

    # Minimal fallback: two-level "env: / key: value" indentation only.
    envs, current = {}, None
    in_envs = False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        line = raw.strip()
        if indent == 0:
            in_envs = line.rstrip(":") == "environments"
            continue
        if not in_envs:
            continue
        if indent == 2 and line.endswith(":"):
            current = line[:-1]
            envs[current] = {}
        elif indent >= 4 and ":" in line and current:
            k, v = line.split(":", 1)
            envs[current][k.strip()] = v.strip().strip('"').strip("'")
    return envs


def resolve_host(env_name, environments):
    if env_name not in environments:
        available = ", ".join(sorted(environments)) or "none configured"
        sys.exit(f"error: unknown environment '{env_name}'. Available: {available}")

    entry = environments[env_name]
    host = entry.get("base_url", "")

    # Allow ${VAR} substitution so non-public hosts can live in the environment
    # rather than in a committed file.
    if host.startswith("${") and host.endswith("}"):
        var = host[2:-1]
        host = os.environ.get(var, "")
        if not host:
            sys.exit(f"error: environment variable {var} is not set")

    if not host:
        sys.exit(f"error: no base_url configured for '{env_name}'")

    return host.rstrip("/"), entry


def build_spl_link(host, app, spl, earliest=None, latest="now"):
    spl = spl.strip()
    if not spl.startswith(GENERATING_PREFIXES):
        spl = f"search {spl}"

    url = f"{host}/en-US/app/{app}/search?q={quote(spl, safe='')}"

    # Only append time params if the SPL doesn't already carry them — duplicating
    # them makes the UI ignore one and the window silently differs from the CLI run.
    has_inline_time = "earliest=" in spl
    if earliest and not has_inline_time:
        url += f"&earliest={quote(earliest, safe='')}&latest={quote(latest, safe='')}"

    return url + "&display.page.search.mode=verbose"


def build_sid_link(host, app, sid):
    return f"{host}/en-US/app/{app}/search?sid={quote(sid, safe='')}"


def main():
    p = argparse.ArgumentParser(description="Build a Splunk UI deeplink.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--spl", help="Raw SPL to encode")
    src.add_argument("--sid", help="Job SID — links to a completed job without re-running")
    p.add_argument("--env", default=os.environ.get("SPLUNK_ENV", "prod"))
    p.add_argument("--app", default=None, help="Splunk app context (default from config)")
    p.add_argument("--earliest", default=None)
    p.add_argument("--latest", default="now")
    args = p.parse_args()

    environments = load_environments()
    host, entry = resolve_host(args.env, environments)
    app = args.app or entry.get("app", "search")

    if args.sid:
        print(build_sid_link(host, app, args.sid))
    else:
        earliest = args.earliest or entry.get("default_earliest")
        print(build_spl_link(host, app, args.spl, earliest, args.latest))


if __name__ == "__main__":
    main()
