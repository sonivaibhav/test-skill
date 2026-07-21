#!/usr/bin/env bash
# One-time setup on a new machine.
#   ./setup.sh                                    # init locally
#   ./setup.sh git@github.com:you/rewards-skills.git
set -euo pipefail

GIT_NAME="${GIT_AUTHOR_NAME_OVERRIDE:-sonivaibhav332}"
GIT_EMAIL="sonivaibhav332@gmail.com"
REMOTE="${1:-}"

cd "$(dirname "$0")"

if [ ! -d .git ]; then
  git init -q && git checkout -q -b main 2>/dev/null || true
  echo "initialized git repo"
fi

git config user.name  "$GIT_NAME"
git config user.email "$GIT_EMAIL"
echo "commit author: $GIT_NAME <$GIT_EMAIL>"

git add -A
if git diff --cached --quiet; then
  echo "nothing to commit"
else
  git commit -q -m "rewards-splunk-cli: knowledge-only skill for UR and ForgeRock

Domain wrapper over the splunk-cli base skill. Markdown only — auth,
environment/host resolution, and redaction stay in the base skill.

- Explicit 8-step investigation flow naming the file to read at each step
- Field display maps for UR app, UR access, and ForgeRock
- Correlation map with timing skew and failure signatures
- Known-noise catalogs with baselines, escalation triggers, and expiry
- Query performance rules with pre-execution checks
- Output format contract, separately tweakable per team
- Pitfalls checklist covering interpretation and result sanity"
  echo "committed"
fi

if [ -n "$REMOTE" ]; then
  git remote remove origin 2>/dev/null || true
  git remote add origin "$REMOTE"
  echo "remote set: $REMOTE"
  echo "push with: git push -u origin main"
else
  echo "add a remote:  git remote add origin <url> && git push -u origin main"
fi

echo ""
echo "install: ln -s \"\$(pwd)/rewards-splunk-cli\" ~/.copilot/skills/rewards-splunk-cli"
