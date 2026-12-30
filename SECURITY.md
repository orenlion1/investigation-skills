# Publication security

This repository contains reusable skills and synthetic examples. Investigation inputs,
reports, telemetry, customer or patient records, credentials, and institutional identifiers
must stay outside published Git objects. A clean scan is evidence for the configured rules,
not proof that arbitrary prose or encoded data contains no confidential information.

## Before the first push

Scan locally before uploading any commit, branch, or tag. After initializing the fresh
repository, enable the checked-in pre-push hook:

```sh
bash scripts/install-disclosure-hook.sh origin/main
bash scripts/check-disclosure.sh
```

Gitleaks **8.30.1**, Git, Bash, and Python 3.10+ must be available. The hook fails when a
scanner or the public policy is missing. It never installs tools during a push.
Private institution fingerprints are not a local prerequisite: the hook adds them when a
local copy exists, and otherwise scans with the public policy. The required **Trusted
institutional data** check scans every pushed branch and tag with the fingerprints held in
the protected `disclosure-scan` environment, so private coverage is enforced before merge
and before release whether or not the pushing machine has them. Do not use `--no-verify` or relax a rule to publish a finding.
The scanners read Git objects and the index, so
stage intended files again after editing; unstaged and ignored local files are not audited.
Before the initial commit, the institutional preflight can run with
`python3 scripts/scan-institutional-data.py --staged`.

## GitHub gates

[Security](.github/workflows/security.yml) runs on pull requests, merge queues, all branch
and tag pushes, and manual dispatch. It has read-only permissions, disabled checkout
credential persistence, full-depth fetches, SHA-pinned actions,
and a checksum-pinned standalone Gitleaks release. It uses `pull_request`, never privileged
`pull_request_target`, and uploads no scanner output or sensitive findings as artifacts.

- **Secret scan** first runs `python3 scripts/test_secret_scan.py`, then
  `bash scripts/scan-secrets.sh .`. The real-scanner tests exercise deleted credentials,
  detached heads, merge-only content, deleted paths, blob-only tags, ref names,
  commit messages, direct and nested tag annotations, missing tools,
  shallow clones, and suppression attempts. The scan uses a
  temporary bare mirror, every fetched ref, and the exact detached checkout head; repository
  ignore files, inline allow comments, and custom Gitleaks configuration cannot suppress it.
  Gitleaks scans both historical patches and private temporary exports of every reachable
  blob, commit, and tag object, including intermediate annotations without their own refs.
  Every reachable tree's unquoted paths and all ref names are scanned as text too.
  Exports use object IDs as filenames and never materialize repository paths or symlinks.
- [**Trusted institutional data**](.github/workflows/trusted-disclosure.yml) runs from protected
  `main` after Security completes for a push, merge group, or manual run in this repository.
  It checks out the protected scanner and policy, fetches the candidate and tags into a bare
  Git repository, and records the result on the candidate SHA.
  It scans reachable commit trees, ref names, and commit and annotated-tag metadata, including every
  annotation in a nested tag chain even when only its outer ref remains. It blocks private
  artifact paths even if force-added, non-public email addresses, unreviewed URL hosts,
  account and ticket identifiers, and configured institution-name fingerprints. Identifier
  checks also inspect URL paths, queries, and fragments after one URL-decoding pass;
  an approved URL host does not exempt its embedded identifiers. Symlinks,
  submodules, oversize objects, and unreviewed binary content fail closed. Binary exceptions
  require an exact path and SHA-256 digest in the reviewed policy. Scanner failures omit
  matched content and paths, including filenames that could contain workflow commands.

Require **Secret scan**, **Trusted institutional data**,
**Tests**, and **Skill Quality Gate** in its branch rules. Require code-owner review for
workflow, scanner, hook, and policy changes, disallow direct pushes and protection bypasses,
and restrict release tags. Review the destination's native secret protection and push
protection options separately. Local YAML and CODEOWNERS cannot activate hosted protections.
Do not publish a release until both security checks pass on its exact tag SHA.

## Disclosure policy

[security/disclosure-policy.json](security/disclosure-policy.json) stores the reviewed public
URL hosts, public email domains, and institution fingerprints. Reserved example domains are
allowed; add a real public host only after review. Corporate domains are not approved merely
because their website is public. Keep integration endpoints generic and examples synthetic.
The exact GitHub merge-bot email is approved for generated commit metadata; this does
not approve other addresses at its domain.

Institution fingerprints use SHA-256 of NFKC-normalized, case-folded ASCII letters/digits,
plus the normalized length. The scanner hashes sliding windows, detecting names embedded in
domains, longer identifiers, or punctuation-separated text. Fingerprints avoid committing the
literal names; they do not hide easily guessed names from dictionary attacks, so real
fingerprints are never committed. The public policy holds only a placeholder. The scanner adds
an approved JSON list from the `DISCLOSURE_PRIVATE_FINGERPRINTS` secret in the `disclosure-scan`
environment. GitHub permits only `main` to enter that environment. Store this value at environment
scope only. The fingerprint transfer job is also confined to that environment and seals the value
to its pinned destination key. Repository, pull request, merge group, and tag jobs must stay free of
this secret. Fork PRs run the public checks. Before private scanning, a maintainer reviews the
proposed changes and imports the reviewed commit into a branch in this repository. Verify the
private status on the exact head of that branch. Public scan output reports the overall result. To add a public allowlist entry or new binary approval,
merge the reviewed policy change before proposing content that depends on it.
Locally, the pre-push hook and `scripts/check-disclosure.sh` read optional fingerprints from
`~/.config/disclosure/private-fingerprints.json` (or `DISCLOSURE_PRIVATE_FINGERPRINTS_FILE`)
and scan with the public policy when the file is absent. Pass
`--require-private-fingerprints` to `scripts/check-disclosure.sh` to insist on local private
coverage. Do not submit the original values to a
public issue, PR discussion, workflow variable, test fixture, or scan log.

An approved abbreviation can use `"match": "token"` to match a complete ASCII
alphanumeric token after Unicode normalization and case folding. Other entries retain
substring matching. To select token matching when generating JSON from a list, repeat
`--token-line` for each approved source line number.

To install the approved JSON from `~/private/fingerprints.json` and run the private preflight:

```sh
python3 scripts/setup-local-security.py
```

Use `--fingerprints /absolute/path/to/fingerprints.json` to select another source.

If you have the complete approved identifier list, regenerate the JSON through hidden
terminal prompts and run the same private preflight:

```sh
python3 scripts/setup-local-security.py --from-approved-identifiers
```

To generate a separate JSON file from a new list, put one identifier per line in a UTF-8
text file. The generator skips blank lines, combines duplicate fingerprints, and writes a
new file with owner-only permissions.

```sh
python3 scripts/generate_disclosure_fingerprints.py /path/to/identifiers.txt /path/to/fingerprints.json
```

## Live behavioral evaluations

The credentialed job runs from `main` in the `live-evals` environment. Before enabling it,
verify that Anthropic requires this repository's immutable GitHub identity, the
`refs/heads/main` ref, the `live-evals` environment, the `workflow_dispatch` event, the exact
live-eval workflow ref, and the audience `https://api.anthropic.com`. Replace any broader rule
for this workload. Bind the inference-only rule to the dedicated workspace. A runner-owned loopback gateway exchanges GitHub assertions and keeps provider
bearer tokens outside the evaluation UID. It permits only Claude Messages and token-count requests
with approved protocol features, client-defined tools, and inline media.
The evaluation UID has no direct network route. Model output and grading files stay on the runner.
The workflow uploads only the structured spend record.

Set a monthly provider-enforced spend limit on the dedicated Anthropic workspace. Confirm the
workspace ID and cap in the Claude Console before setting the `live-evals` environment variables
`LIVE_EVAL_VERIFIED_WORKSPACE` and `LIVE_EVAL_VERIFIED_CAP_USD`. The cap must be positive and at or
below the repository budget. Leave those variables unset whenever that verification no longer
applies. The runner's cost records and allocations support planning and auditing. Anthropic enforces
the actual billing boundary.

With authenticated GitHub CLI access and the Anthropic CLI installed, an Anthropic
organization admin can tighten and verify the configured rule while the workflow is paused:

```sh
python3 scripts/setup-local-security.py --anthropic-login --configure-federation
```

The helper updates the configured rule and reads it back. Re-enable live evaluations
after the hardened workflow reaches protected main and the federation rule is verified.

Private paths (`docs`, `logs`, `outputs`, `inputs`, tool caches, real environment files, key
material, and history bundles) are blocked independently of `.gitignore`. Use generic source
assets under a skill's established directories. Ordinary public text is scanned, including
tests; test fixtures assemble prohibited examples only in disposable repositories.

## Coverage and response

The gates inspect only available local/fetched refs and staged Git objects. They cannot
inspect deleted server-retained objects, other clones, GitHub PR retention, issues, wikis,
releases, Actions logs/artifacts, or ignored local evidence. Do not infer hosted cleanup
from a passing local scan. Unknown institutional names, semantic disclosures, novel secret
formats, and encoded/steganographic content still require human review. Reviewed binary
approvals are not OCR or content analysis.

If a credential reaches a remote, revoke or rotate it before history cleanup. Remove
institutional data from every affected ref and address hosted copies separately. Avoid
echoing the finding into CI logs or a public issue. Use a private reporting channel with
the repository owner or GitHub private vulnerability reporting.

Install the hook from a reviewed checkout and refresh it after scanner or policy changes.
It keeps a versioned scanner outside the checkout and inspects the outgoing ref names and objects.
Before posting a PR, scan its title and description from a private local file with the
installed helper `"$(git config --get core.hooksPath)/check-public-text" PATH`.

## Dependencies and the agent fix

[Dependency Audit](.github/workflows/dependency-audit.yml) runs daily, and on pull requests that
change a pinned set. It checks every hash-pinned Python set CI installs, including the ones
Dependabot does not read. `scripts/audit-dependencies.sh` lists each reviewed deferral with its
reason and last day; after that day the audit fails again.

[Skill Ownership Fix](.github/workflows/skill-ownership-fix.yml) runs a model over pull request
text, which can carry injected instructions. The model's job holds the `ANTHROPIC_API_KEY`
secret and a read-only token, and its file tools are limited to the checkout. A separate job
with write access treats the resulting patch as untrusted: it refuses protected paths, symlinks
and special files, then audits with the base branch's checks before it pushes. Give that key its
own workspace with a spend limit, because the live-evaluation cap does not cover it.

## GitHub text and code scanning

[GitHub text](.github/workflows/github-text.yml) scans pull request, issue and comment text
from the owner and collaborators, plus a daily sweep that adds reviews and releases. GitHub
blocks `pull_request_target` on public repositories by default, so opening, editing or pushing
to a same-repository pull request starts the scan when Security completes; a failure appears
on the GitHub text run, not on the pull request. It runs
`main`'s scanner in the protected `disclosure-scan` environment, never checks out pull request
code and never logs what matched. Text from anyone else is skipped, so nobody can test guesses
against the private fingerprints. GitHub publishes text before this scan runs, so treat it as
detection, not prevention. To locate a finding, run
`scripts/scan-github-text.py --repository OWNER/REPO --show-locations` locally.

[CodeQL](.github/workflows/codeql.yml) scans the workflows and code. The **Require CodeQL** ruleset blocks a merge
to `main` until CodeQL has analyzed the change, and while it adds an error-level alert or a
security alert rated high or critical. Dismiss a false positive on GitHub with a reason. Remove
the ruleset before making the repository private, because CodeQL may stop running there.

The workflow runs `security-and-quality` for every configured language. The
[Python queries](.github/codeql) also flag functions above 15 cognitive complexity
points and nontrivial strings used at least three times in one file. Both report
errors so the existing CodeQL rule blocks new alerts on pull requests. Review
existing alerts separately. Keep default setup off while this workflow uploads
analysis results.

Replacement refs, local secret files and any Gitleaks version other than 8.30.1 fail the scans.

## Dependabot merges

[Merge Dependabot updates](.github/workflows/merge-dependabot.yml) merges Dependabot pull requests
without a review once every check passes, including checks the branch rules don't require. It runs
only `main`'s own script, never pull request code. It refuses a pull request unless Dependabot wrote
every commit and GitHub signed it. It also refuses one that changes an action GitHub does not own,
such as `anthropics/claude-code-action`, whose workflow holds an API key. A person reviews those. A
daily run fails, and GitHub emails the owner, when one is left open. GitHub starts no push workflows
for these merges, so the merged commit on `main` has no checks of its own; a release needs its usual
preparation pull request.
[CODEOWNERS](.github/CODEOWNERS) leaves the files Dependabot updates unowned for
this, including the workflows. Restore those owners before giving anyone else write access.
