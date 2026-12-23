#!/usr/bin/env bash
# Run ./scripts/setup-ownership-fix.sh in an interactive terminal.
# Paste the API key only into GitHub CLI's hidden prompt. Never put it in this file.
set -euo pipefail
export GH_HOST=github.com
repo=orenlion1/investigation-skills
secret=ANTHROPIC_API_KEY

if [[ ! -t 0 || ! -t 1 || $# != 0 ]]; then
  echo 'Run this script interactively without arguments.' >&2
  exit 1
fi
gh auth status --hostname github.com >/dev/null
list_secrets() {
  gh secret list --repo "$repo" --app actions --json name --jq '.[].name'
}
names=$(list_secrets)
if grep -Fxq "$secret" <<< "$names"; then
  read -r -p "Replace existing $secret in $repo? [y/N] " answer
  [[ "$answer" == y || "$answer" == Y ]] || exit 0
fi
echo "Setting $secret for GitHub Actions in $repo. Automated fixes may incur Anthropic charges."
gh secret set "$secret" --repo "$repo" --app actions
names=$(list_secrets)
grep -Fxq "$secret" <<< "$names"
echo "Verified the secret name in $repo. No model request was made by this script."
