#!/usr/bin/env bash
# One-time setup for the rewards-skills repo on a new machine.
#
# Usage:
#   ./setup.sh                                  # init locally, no remote
#   ./setup.sh git@github.com:you/rewards-skills.git
#
# Sets the commit author to the account you specified. Repo-local config only —
# your global git identity is left alone.

set -euo pipefail

GIT_NAME="${GIT_AUTHOR_NAME_OVERRIDE:-sonivaibhav332}"
GIT_EMAIL="sonivaibhav332@gmail.com"
REMOTE="${1:-}"

cd "$(dirname "$0")"

if [ ! -d .git ]; then
  git init -q
  git checkout -q -b main 2>/dev/null || true
  echo "initialized git repo"
else
  echo "git repo already present"
fi

git config user.name  "$GIT_NAME"
git config user.email "$GIT_EMAIL"
echo "commit author: $GIT_NAME <$GIT_EMAIL>"

# Verify nothing sensitive is about to be committed.
if git ls-files --others --exclude-standard | grep -qE '(^|/)\.env$'; then
  echo "ERROR: .env is untracked but not ignored. Check .gitignore before committing." >&2
  exit 1
fi

chmod +x rewards-splunk-cli/scripts/*.py 2>/dev/null || true

git add -A
if git diff --cached --quiet; then
  echo "nothing to commit"
else
  git commit -q -m "Add rewards-splunk-cli skill

Domain wrapper over the splunk-cli base skill for Ultimate Rewards and
ForgeRock investigations.

- Index/sourcetype presets with raw-to-display field mapping
- Cross-index correlation map with timing skew and failure signatures
- Known-noise catalog with baselines, escalation triggers, and expiry
- Pitfalls checklist covering data, query, and reporting traps
- Query templates and a parameterized query library
- Deeplink builder resolving host from environment config
- Redaction, SPL guardrail checks, and query audit logging"
  echo "committed"
fi

if [ -n "$REMOTE" ]; then
  git remote remove origin 2>/dev/null || true
  git remote add origin "$REMOTE"
  echo "remote set: $REMOTE"
  echo
  echo "Push with:  git push -u origin main"
else
  echo
  echo "No remote given. Add one with:"
  echo "  git remote add origin git@github.com:<you>/rewards-skills.git"
  echo "  git push -u origin main"
fi

echo
echo "Install the skill:"
echo "  ln -s \"\$(pwd)/rewards-splunk-cli\" ~/.copilot/skills/rewards-splunk-cli"
