# Document storage

## Setup

Add the following bullet to the Resources section of the host’s Config Manager template.

```markdown
- Document storage: `<GitHub or Bitbucket repository URL or file URI>`
```
Config Manager derives the scalar field
`DOCUMENT_STORAGE` from the label and keeps its value in a private store. Without `--profile`,
this package reads the `default` group in `.settings` with Config Manager's `settings-show`
command, and no `.env` file or profile is needed:

```bash
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . \
  settings-set --group default --field DOCUMENT_STORAGE=https://github.com/OWNER/delivery-docs
```

With `--profile NAME`, it reads that profile with the `show` command, where the `default` group
still takes precedence. It does not read a legacy Agent Tasks mapping, shell variables or a
saved task's Publish entries. `DOC_STORAGE_ARCHIVE` only tells Publish It to archive before a page
write; it is not a destination. Neither `PUBLISH` nor a repository in `RHYMING_ENDPOINTS`
selects an archive, even when configured in the same workspace group. A profile need not be loaded into a task. A host with Config Manager
in a different location may pass its script with `--profile-helper`.

Choose a GitHub repository URL such as `https://github.com/OWNER/delivery-docs`, a Bitbucket
Cloud URL such as `https://bitbucket.org/example-org/observability-config/src/master/`, or a file URI
such as `file:///Volumes/TeamArchive/delivery-docs`. On Bitbucket, a URL ending in
`/src/master/` selects `master` as the base branch. Encode slashes in a branch name as
`%2F` and omit any directory suffix. A repository URL without a branch selects the remote
default. URL-encode spaces in a file URI. The path must exist outside Git worktrees and outside the source tree. A mounted
store uses filesystem semantics, including support for advisory locks, atomic rename and
hard links. A repository store needs an existing independent checkout with both origin URLs
matching the configured destination. Doc Storage recognizes the Bitbucket Cloud SSH hostname
`ssh.bitbucket.org` used in Ignition clones. The default checkout is the source's sibling named for that repository.
Supply `--checkout /absolute/path` for another checkout or worktree. Use Git to clone the repo
when needed, after verifying the remote and access. No checkout or network operation is part
of saving the setting. GitHub CLI is only needed for hosted repository checks and delivery.

## Select and stage a snapshot

1. Verify the saved task and report identities, host policy, selected formats, and ownership
   of the artifacts and destination paths. Follow relative links to select the related files
   needed to preserve the snapshot. Use the host's disclosure and reference checks where
   applicable. Never select a whole working directory or stale exports by default.
2. For a repository, verify its identity, visibility and selected base branch. Use a clean feature
   worktree from that remote branch. Preserve other worktrees and reconcile matching
   publication branches or PRs before creating new ones. Directory stores need no Git worktree.
   `stage` and `gate` stop if the storage repository is public or its visibility cannot be
   determined. Pass `--allow-public` only when the user authorized publishing these documents.
3. Use the same destination arguments throughout. Review the manifest before staging. The
   manifest is private and must be outside the selected file set. A different file at the
   destination blocks preparation by default. Only pass `--replace-owned` after verifying that
   the existing files being changed belong to the same task. Matching bytes are safe to retry.
4. `stage` checks every source hash, file mode and destination baseline before writes. It
   changes only the selected files and never stages the Git index. Retry the same manifest
   after a partial copy if remaining baselines still match. A changed source or unrelated
   destination edit requires a new reviewed manifest. Directory-store writers using the helper
   serialize their writes. Coordinate outside writers before replacing shared files.

```bash
storage=(python3 -B skills/doc-storage/scripts/doc_storage.py --repository-root .)
"${storage[@]}" resolve
"${storage[@]}" prepare --file docs/tasks/TASK-example.md \
  --file docs/reports/REPORT-example.md \
  --file docs/reports/assets/example.svg > "$snapshot"
"${storage[@]}" stage --manifest "$snapshot"
```

Add `--profile NAME` to `storage` when a saved profile selects the destination. Set `snapshot` to a private temporary file before the example and add the verified checkout to
`storage` when needed. Only pass `--slug` for a task whose parent log is part of the authorized
snapshot. With that flag the helper also selects matching per-ticket logs and task log assets
from `--log-directory` (default `logs`). All paths are source-relative, including the log directory.
The manifest records an archive prefix, which is `<source-repository>` by default.
The source name comes from the Git origin, or the only configured remote when there is no
origin. For a local-only repository or a checkout with several remotes and no origin, use
the name of the primary checkout. The destination provider does not determine the source name.

Review ownership if two sources share a repository name. Two tasks with the same artifact
name use the same path, and preparation stops rather than replace a different file.

For a source called `source-repo` and the example above, the selected files go under:

```text
delivery-docs/
  source-repo/
    docs/
    logs/
    README.md
```

Follow the layout the destination already uses. For one that keeps a dated folder per task,
add `--task-name 2026-12-14-example` to `prepare`. Files then go under
`source-repo/2026-12-14-example/`. Use the task's original date and slug when available, or a
stable date and name chosen for its first archive. A later revision reuses the same name;
a different one creates a second copy.

A log directory or README is included when the selected snapshot contains it. Relative links
between selected files stay valid. A manifest without an archive prefix can still verify
previously delivered bytes. Prepare a new manifest to stage or merge a new snapshot.

## Deliver and verify

For a directory store, run `verify --manifest "$snapshot"` after staging. The helper reads the
actual destination files and checks SHA-256 and mode. A mounted service's replication or
retention requires that service's own verification.

For a repository, add only the returned paths after `git add --`. Review the exact candidate, commit
with the repository's local identity and push its feature branch. Open or reuse the scoped
documentation PR against the selected base. Read back its repository, base, head and changed files.

### GitHub

Run `verify --manifest "$snapshot" --revision HEAD_SHA` against the hosted PR head.

If merge is authorized, recheck effective branch rules and required review, then run
`gate --manifest "$snapshot" --pull-request NUMBER --expected-head HEAD_SHA`. This checks
required status results, merge state, changed-file scope and snapshot bytes at the reviewed
head. Use `gh pr merge NUMBER --repo OWNER/REPO --squash --match-head-commit HEAD_SHA` only
after the gate passes. GitHub protections remain authoritative. Read back the merged PR and
run `verify --manifest "$snapshot" --revision MERGE_SHA` against its actual merge revision.
A blocked verification leaves delivery incomplete. Report its precise status and any
verified receipt.

### Bitbucket Cloud

Use the host's approved Bitbucket tooling to open or reuse the pull request in the destination
repository. Confirm its source branch, exact head, destination branch and changed files through
the provider. Run:

```bash
"${storage[@]}" verify --manifest "$snapshot" --revision HEAD_SHA --branch FEATURE_BRANCH
```

The helper fetches the branch into a temporary Git object database, requires the fetched tip
to match the reviewed SHA and verifies each selected file's mode and SHA-256. The checkout and
its local refs are preserved. Verification takes Git credentials from the configured Git transport.

For a separately authorized merge, follow the host's Bitbucket merge procedure. Read back
the exact PR head and destination immediately before the merge and honor required checks
and reviews. Confirm the merged PR and its exact resulting commit, then run
`verify --manifest "$snapshot" --revision MERGE_SHA`. The helper fetches the selected base
and checks that the supplied commit is reachable there before verifying its files. Where the
host requires an atomic expected-head merge, keep the verified PR open until that requirement
can be satisfied.


## Hand off verified references for page publication

After hosted read-back, record the archive prefix, exact verified revision, selected file
hashes, and viewer-accessible commit-pinned links. For a filesystem archive, report whether
a separate reader-accessible link exists. Give the receipt to the caller or the page publisher.
A request to publish a readable page does not authorize a storage mutation. The page publishes
links to existing archived files and keeps its own version and audience verification.
