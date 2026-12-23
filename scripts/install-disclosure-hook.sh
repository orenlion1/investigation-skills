#!/usr/bin/env bash
# Run from a reviewed checkout. Install only committed bytes from the selected revision.
set -euo pipefail
umask 077
revision=$(git rev-parse --verify --end-of-options "${1:-origin/main}^{commit}")
common=$(git rev-parse --path-format=absolute --git-common-dir)
current=$(git config --get core.hooksPath || true)
case "$current" in
  "") if [ -x "$common/hooks/pre-push" ]; then
        echo 'Existing pre-push hook needs manual integration.' >&2
        exit 1
      fi ;;
  "$common"/disclosure-hook.*) test -f "$current/scan-institutional-data.py" || exit 1 ;;
  *) echo 'Existing hook directory needs manual integration.' >&2; exit 1 ;;
esac
bundle=$(mktemp -d "$common/disclosure-hook.XXXXXXXX")
mkdir "$bundle/security"
for entry in .githooks/pre-push scripts/scan-secrets.sh scripts/scan-institutional-data.py scripts/check-public-text; do
  git show "$revision:$entry" > "$bundle/${entry##*/}"
done
git show "$revision:security/disclosure-policy.json" > "$bundle/security/disclosure-policy.json"
chmod 700 "$bundle/pre-push" "$bundle/check-public-text"
git config --local core.hooksPath "$bundle"
