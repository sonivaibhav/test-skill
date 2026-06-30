# migration-skills

A set of three [Claude Code skills](https://docs.claude.com/en/docs/claude-code/skills) for auditing, comparing, and migrating frontend codebases. They form a pipeline:

```
frontend-audit  →  stack-compare  →  migration-plan
 (per project)     (A vs B)          (A → B playbook)
```

## Skills

| Skill | Output | What it does |
|-------|--------|--------------|
| [`frontend-audit`](skills/frontend-audit/SKILL.md) | `architecture.<slug>.md` | Audits one frontend project — folder structure, package manager, build tooling, frameworks, MSW setup/version, testing stack. Run once per project. |
| [`stack-compare`](skills/stack-compare/SKILL.md) | `mapping.md` | Compares two `architecture.<slug>.md` files side by side and maps how each concern in project A translates to project B. |
| [`migration-plan`](skills/migration-plan/SKILL.md) | `migration-playbook.md` | Turns `mapping.md` into a step-by-step, MSW-mocks-first cutover playbook for migrating project A into target project B. |

Typical flow: audit project A and project B → compare them → generate the migration playbook.

## Install

Skills are made available to Claude Code by placing them under a `skills/` directory that Claude knows about.

**Personal (available in every project):**

```bash
git clone <this-repo-url> migration-skills
cp -R migration-skills/skills/* ~/.claude/skills/
```

**Per-project (available only inside one repo):**

```bash
cp -R migration-skills/skills/* /path/to/your/project/.claude/skills/
```

Or symlink instead of copy so updates stay in sync:

```bash
ln -s "$(pwd)/migration-skills/skills/frontend-audit" ~/.claude/skills/frontend-audit
# ...repeat per skill
```

Once installed, invoke them in Claude Code with `/frontend-audit`, `/stack-compare`, and `/migration-plan`, or just describe the task and Claude will pick the matching skill.

## Repo layout

```
skills/
  frontend-audit/
    SKILL.md
    references/
      audit-commands.md
      msw-detection.md
  stack-compare/
    SKILL.md
  migration-plan/
    SKILL.md
```
