#!/usr/bin/env bash
# Check every hash-pinned dependency set that CI installs for known vulnerabilities.
set -euo pipefail
cd "$(dirname "$0")/.."

# Reviewed deferrals: "advisory last-day reason". Each stops applying after its last day.
deferrals=(
  'GHSA-rr9w-vmjp-9cg9 2027-03-31 Pillow ImageMath crash; no fixed release, and the evals never call ImageMath'
)
ignored=()
today=$(date -u +%Y-%m-%d)
for deferral in "${deferrals[@]}"; do
  read -r advisory last_day reason <<< "$deferral"
  if [[ "$today" > "$last_day" ]]; then
    echo "Deferral expired: $advisory ($reason)" >&2
  else
    echo "Deferred until $last_day: $advisory ($reason)"
    ignored+=(--ignore-vuln "$advisory")
  fi
done

embedded=$(mktemp)
trap 'rm -f "$embedded"' EXIT
awk '/^ *TRANSFER_REQUIREMENTS$/ { inside = 0 } inside && !/^ *--(index-url|only-binary|require-hashes)/ { sub(/^ {10}/, ""); print }
     /<<.TRANSFER_REQUIREMENTS.$/ { inside = 1 }' \
  .github/workflows/transfer-disclosure-fingerprints.yml > "$embedded"
grep -q '^PyNaCl==' "$embedded" || { echo 'Embedded transfer requirements not found.' >&2; exit 2; }

result=0
for requirements in .github/dependency-audit-requirements.txt .github/validation-requirements.txt \
    skill_evals/requirements-ci.lock "$embedded"; do
  echo "== $([[ "$requirements" == "$embedded" ]] && echo 'transfer workflow (embedded)' || echo "$requirements")"
  pip-audit --disable-pip --require-hashes --progress-spinner off -r "$requirements" \
    ${ignored[@]+"${ignored[@]}"} || result=1
done
exit "$result"
