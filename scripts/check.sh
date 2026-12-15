#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Keep subprocesses that invoke python3 on the same interpreter as the suite.
if [[ -x .venv/bin/python3 ]]; then
  export PATH="$PWD/.venv/bin:$PATH"
fi
if ! python3 -c 'import markdown_it, pymupdf'; then
  echo "Validation dependencies unavailable for $(command -v python3)." >&2
  echo "See README.md (Contributing) to install .github/validation-requirements.txt." >&2
  exit 1
fi

python3 scripts/verify-skill-locks.py --repository .
python3 scripts/release.py
python3 skills/skill-ownership/scripts/ownership.py check --repository .
python3 -m compileall -q scripts skills tests
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s skills/diagramming-style/tests -v
cmp AGENTS.md CLAUDE.md
git diff --check
