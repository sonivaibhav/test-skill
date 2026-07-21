# rewards-skills

Domain knowledge for Ultimate Rewards and ForgeRock Splunk investigations.
Knowledge only — no scripts, no config.

## Prerequisite

Requires the base `splunk-cli` skill. It owns authentication, environment and
host resolution, retries, and redaction. Install it first, then verify it works:

```bash
python3 {SKILLS_DIR}/splunk-cli/scripts/splunk_cli.py indexes
```

If that command fails, fix the base skill before continuing — nothing here will
work without it.

## Install

```bash
git clone <repo-url> rewards-skills
cd rewards-skills && ./setup.sh
ln -s "$(pwd)/rewards-splunk-cli" ~/.copilot/skills/rewards-splunk-cli
```

No dependencies.

## What's inside

`rewards-splunk-cli/SKILL.md` is the entry point. It defines the investigation
flow and points to everything else. Start there.

Two files are meant to be edited per team:

- `references/output-format.md` — how results are rendered
- `references/query-performance.md` — query rules and thresholds

`assets/query-library.md` grows over time — proven queries get appended as
investigations happen.

## Before you trust it

Noise catalog baselines are unmeasured (`status: unverified`) and ForgeRock
field names are unconfirmed. Both are flagged in-file. See Maintenance in
SKILL.md.
