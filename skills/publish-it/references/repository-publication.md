# Repository publication

Use this guidance only within an explicitly authorized publication whose effective destination
list names a repository. It delivers the packaged investigation artifacts to a GitHub or
Bitbucket repository as one publication branch and one pull request. The package, the
reference gate (when supplied by the host) and the evidence
rules are the ones [Publish It](../SKILL.md) already applied; this procedure adds only what a
repository destination needs.

## Resolve the destination

Resolve and record, before any write:

- **Provider and repository.** From the entry's host: a GitHub repository, or a Bitbucket
  workspace and repository. A short name needs verified provider context; never guess one.
- **Base branch.** The branch named in the entry (`/tree/<branch>/…` on GitHub,
  `/src/<branch>/…` on Bitbucket), otherwise the repository's default branch read from the
  provider.
- **Directory.** The directory named in the entry, otherwise the destination repository's
  documented location for investigation reports. There is no fallback directory: when neither
  exists, the destination is incomplete and [Publish It](../SKILL.md#destinations) returns its
  missing-destination feedback instead of choosing a location.
- **Visibility and access.** Read the repository's visibility and confirm, with one bounded
  read, that the current identity can push a branch and open a pull request.

Use the caller's resolved destination, not a hard-coded organization, workspace or repository.
Stop this destination, and report the exact blocker, when the repository cannot be identified,
access is missing, or the directory resolves outside the repository.

A **public** repository needs the user's explicit confirmation of that visibility in the current
conversation before the first push: investigation reports describe live systems. Without it,
record the destination as blocked and continue with the others.

## Access and tooling

- GitHub: approved GitHub tooling with the user's existing access.
- Bitbucket: Rovo Dev MCP (when supplied by the host) for authentication, discovery and pull
  request operations its live tool schemas offer; Git over the user's existing authenticated
  remote for the branch push.

Use the commit identity already configured for that remote. Do not change global Git
configuration, store credentials, or embed tokens in remote URLs, commit messages or evidence.

## Lay out the files

Work in a fresh clone or worktree of the destination repository outside the caller's working
tree, on the branch `publish/<slug>` created from the base branch, where `<slug>` is the
verified artifact slug from Workflow Artifact Naming (when supplied by the host).

Place the package under `<directory>/<slug>/`, keeping the report's own relative layout so its
figures and cited assets resolve without edits:

| Packaged artifact | Path under `<directory>/<slug>/` |
| --- | --- |
| Selected Markdown (Generate Markdown `enabled` only) | `REPORT-<slug>.md` |
| Selected matching PDF (Generate PDF `enabled` only) | `REPORT-<slug>.pdf` |
| Selected matching HTML (Generate HTML `enabled` only) | `REPORT-<slug>.html` |
| Parent TASK | `TASK-<slug>.md` |
| Diagrams, theme variants, editable sources, cited local evidence | The report-relative paths they already have, such as `assets/<slug>/…` |

Commit original bytes. HTML-only input requires no Markdown/PDF companion. Where a relative link in the report would not resolve in this layout —
typically the link to the parent TASK — add a `README.md` in the same directory that links the
selected report formats and the TASK, rather than rewriting the original; disclose any derivative that
was unavoidable. Commit only inventoried files: no task or log directories, credential caches,
transcripts or unreferenced files. A task-only publication commits the TASK and a `README.md`
stating its actual scope.

For an investigation report, always include a package `README.md` with the investigation title,
relative links to the selected report formats and parent TASK, and a concise **Root cause summary**.
Summarize what the report establishes, the causal explanation it supports, and the remediation
it proposes. When root cause is open, state that directly and distinguish observed evidence from
candidate mechanisms, missing verification and proposed fixes. Use only the canonical report;
do not invent a cause or rerun the investigation to populate the README. Keep publication
mechanics, packaging notes and branch/merge status in the publication receipt or pull request,
rather than using them as the README's summary. A task-only package still states its actual scope
and does not invent investigation findings.

When the same investigation also has a content-site publication, include a labeled link near the
report downloads in this README, such as **Confluence report**. Use the verified published report
page URL from this publication's receipt or a caller-supplied page whose identity matches the
report. Link the actual report page, not its configured parent, an unrelated investigation or an
invented child URL. Include each selected, successfully published content-site report once.
For repository-only publication with no verified matching page, omit the link; do not create a
page or reuse another investigation's URL merely to fill the README.

If the repository is published before the page URL is available, finish the page's read-back,
then update the README and its integrity-manifest entry on the same publication branch/PR.
Resume an existing matching publication rather than duplicating it. A failed or pending page
publication remains an explicit gap in the receipt; never label its link as published. Existing
publication, visibility and merge authorization boundaries still apply.

For paired publication, supply the verified package and export file URLs needed for
[Confluence read-back](confluence-publication.md#repository-export-links). Update the README
backlink after page read-back when necessary. Keep the originally linked export revision
reachable and hash-verified, or reverify the links if a separately authorized merge changes
that revision.


## Resume instead of duplicating

Before creating anything, look for an existing `publish/<slug>` branch or an open pull request
from it. A match with verified artifact identity is the same publication: add a new commit to
that branch and reuse its pull request. Never force-push, rewrite published history, or open a
second pull request for the same slug and base. Resolve a branch with unrelated content, or a
same-named directory already on the base branch with a different artifact identity, with the user
before writing. A republished revision is a new commit that replaces the files in place.

## Validate the package

Before branch pushes or pull request writes, run the [shared reference check](../SKILL.md#required-reference-preflight)
on the frozen source and review every occurrence. The hosted-page checker flags relative file
links as `local-only`. For a repository package, resolve those occurrences against the exact
authored and registered source targets. Use the source validator where its local-file check
applies and retain its results as source evidence. Its attachment-only receipt alone cannot
authorize a repository write.

In the staged package, verify that each relative target resolves inside the reviewed inventory
as a regular non-symlink file, that any referenced fragment exists, and that its bytes match
the verified source and package SHA-256 manifest. Check the full staged inventory and report
hashes against the frozen inputs. Record which occurrences passed these package checks. Only
these proven relative links may satisfy the repository-package preflight. Missing, ambiguous or
wrong targets still block the dependent write. Validate composed and saved Confluence HTML
against verified hosted targets under the strict page reference check.

## Publish

1. Let Git run the hooks already installed in the local clone; never skip them. The destination
   repository's documented checks are commands it supplies: run one only after the user approves
   that exact command in the current conversation, and never install hooks or tooling from the
   destination to make it run. Never bypass branch protection or relax a secret or disclosure
   scan to make a push succeed; a rejection is this destination's blocker.
2. Commit with a message naming the investigation title and slug.
3. Push `publish/<slug>`. Never push to the base, default or any protected branch.
4. Open one pull request into the base branch. Its description states what was published, the
   source revision and evidence window recorded in the report, the file inventory, and any gaps.
   Do not add reviewers, labels or mentions the user did not ask for.
5. Stop there. Merging, approving, enabling auto-merge, and deleting the branch remain
   separately authorized.

When the provider tooling cannot open the pull request, keep the pushed branch, record the
destination as partial, and return the branch plus the exact remaining operation.

## Read back

Verify from the provider, not from the local clone:

- the pushed commit on `publish/<slug>` contains exactly the inventoried files, and each
  file's hash matches the package manifest;
- the README's content-site links navigate to the verified matching report pages, and its
  selected report/TASK links still resolve;
- the selected report file bytes match the package, its relative links resolve at the pinned
  revision, and any supported provider preview shows the report's figures and adjacent captions;
- the pull request targets the resolved base branch, contains only the publication's files and
  remains open when publication ends at the pull request. If the caller separately authorized a
  merge, also verify the merged pull request, exact base-branch revision and file bytes there.

Record the repository, base branch, publication branch, commit, pull request URL, file hashes
and check results in the publication manifest. A check the provider or an authentication gap
prevented stays incomplete rather than passing.
