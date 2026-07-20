# rewards-skills

Domain skill packs layered over the base `splunk-cli` skill.

## Layout

```
rewards-skills/
├── setup.sh                    # git init + author config
├── .env.example                # credentials template (copy to .env)
└── rewards-splunk-cli/
    ├── SKILL.md                # entry point — delegation, flow, output contract
    ├── config/
    │   ├── environments.yaml   # hosts, defaults, guardrails per env
    │   └── redaction.yaml      # output masking patterns
    ├── references/
    │   ├── indexes/            # index + sourcetype + field display map
    │   ├── correlation/        # cross-index join keys, timing, signatures
    │   ├── noise/              # known ignorable errors with baselines
    │   └── pitfalls.md         # pre-conclusion checklist
    ├── assets/
    │   ├── query-templates/    # human-readable starters
    │   └── queries.yaml        # parameterized query library
    └── scripts/
        ├── splunk_link.py      # deeplink builder
        ├── check_spl.py        # pre-execution guardrails
        ├── redact.py           # output masking
        └── query_audit.py      # execution log + promotion candidates
```

## Setup on a new machine

```bash
git clone <your-repo-url> rewards-skills
cd rewards-skills
./setup.sh

cp .env.example .env          # fill in credentials
pip install pyyaml            # required by the scripts

ln -s "$(pwd)/rewards-splunk-cli" ~/.copilot/skills/rewards-splunk-cli
```

Verify:

```bash
cd rewards-splunk-cli
python3 scripts/redact.py --check
python3 scripts/splunk_link.py --spl 'index=foo earliest=-1h' --env prod
python3 scripts/check_spl.py 'index=foo earliest=-1h'
```

## Scripts

**Deeplink** — resolves the host from `SPLUNK_ENV`, so the same command works in
UAT and prod without editing a URL:

```bash
python3 scripts/splunk_link.py --spl '<SPL>' --env prod
python3 scripts/splunk_link.py --sid <SID> --env prod   # links to a completed job
```

Prefer the `--sid` form when the CLI returns a job ID. It shows the exact result
set being described rather than re-running the search.

**Guardrails** — run before executing. Exit 1 means blocking issues:

```bash
python3 scripts/check_spl.py '<SPL>' --env prod
```

Blocks on: missing `index=`, missing `earliest=`, window over the env limit,
leading wildcards. Warns on: `| where` used as a pre-aggregate filter, `transaction`,
`| table` without `| fields`, unconverted `responseMs`, high-cardinality fields
without `TERM()`.

**Redaction** — applied to output before display:

```bash
splunk_cli.py search '<SPL>' | python3 scripts/redact.py
```

Masks PANs (Luhn-validated to avoid flagging order numbers), tokens, JWTs,
passwords, SSNs, session cookies. Emails keep their domain. `profileId` and
`traceId` are deliberately preserved — they are correlation anchors.

**Audit** — logs executions and surfaces library candidates:

```bash
python3 scripts/query_audit.py log --spl '<SPL>' --env prod --sid <SID> \
  --scanned 120000 --duration 4.2
python3 scripts/query_audit.py candidates   # ad-hoc queries run 3+ times
python3 scripts/query_audit.py stats
```

Queries are normalized by shape, so the same query with different profileIds
counts as one candidate. SPL is redacted before it is written.

## Adding a new domain to this pack

Add one file to each of `references/indexes/`, `references/correlation/`,
`references/noise/`, and `assets/query-templates/`, then link them from the
Rewards Knowledge Pack table in `SKILL.md`.

Group by domain, not by index. UR and ForgeRock live together because they share
`traceId`. Split a domain out when it gets a separate owner, not when it gains an index.

## Adding a new team

Create a sibling skill directory (`<team>-splunk-cli`) with the same layout and the
same delegation contract. The base `splunk-cli` skill never changes — that's the
property that makes this scale across teams.

## Maintenance

| Task | Cadence |
|---|---|
| Regenerate field maps via `fieldsummary` / `metadata`, diff, PR the delta | quarterly |
| Review noise catalog entries past their `Review by` date | at expiry |
| Fill in `TBD` baselines in the noise catalog | before trusting suppression |
| Promote repeat ad-hoc queries into `queries.yaml` | monthly |
| Prune library queries unused for a year | annually |
