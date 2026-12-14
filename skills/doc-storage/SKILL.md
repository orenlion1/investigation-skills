---
name: doc-storage
description: 'Configure profile-backed document storage and store selected workflow TASK, REPORT, log and asset snapshots in a separate GitHub or Bitbucket repository or filesystem data store. Use when setting up doc-storage, archiving snapshots, or verifying stored files.'
metadata:
  version: "0.1.10"
---

# Doc Storage

## Overview

Store selected working documents and their supporting files in a profile-selected destination.
Place each snapshot under the source repository name and the dated task name. Preserve
source-relative paths inside that folder so links between artifacts still work. Workflow Artifact Naming
owns working locations. Use the host's publication workflow for audience-facing report
publication such as Confluence.

## When to Use

Use for a storage setup, a requested archive transfer, or verification of a stored snapshot.

## Setup

For setup, use Profile Manager to set `DOCUMENT_STORAGE` in the named profile. The receiving
repository exposes `Document storage` in its Profile Manager template. Read the schema first,
preview the profile update and read it back. Accept a GitHub or Bitbucket repository URL or a
`file:///absolute/path` URI for an existing filesystem store. Use the
[storage procedure](references/storage.md) for host integration and examples.

## Store a Snapshot

For an explicit request to store documents, resolve the profile using the
[helper](scripts/doc_storage.py). A saved destination supplies configuration; the current request
must authorize the transfer. Select exact source-relative files and related assets from the
same saved snapshot. Supply the stable `--task-name YYYY-MM-DD-task-slug` when preparing it.
Use the task’s recorded date and slug. For an undated task, use the date of its first archive.
Reuse that name for subsequent snapshots. Honor the host's editor barrier, disclosure checks and asset selections.
Keep credentials, raw transcripts and unrelated files outside the snapshot.

Use `prepare` to review the file set, destination and baselines, `stage` to copy those bytes,
and `verify` to read them back. For a Git repository, use a separate branch and pull request.
Follow the provider-specific read-back and merge procedure in the storage reference. The
`gate` command checks GitHub. Bitbucket pull requests use the host's approved Bitbucket workflow
and protected merge controls. Report the destination, file count, revision when applicable and any
incomplete steps. Local working files stay available throughout.

## Common Rationalizations

- “The profile already names the store, so copy every old report.” Select the files the
  current transfer request authorizes.
- “The branch was pushed, so the eventual merge has the same bytes.” Verify the exact
  revision and report whether verification covered the PR head or its merge revision.

## Red Flags

- A destination URL with embedded credentials, or a checkout whose origin differs from the profile.
- An unrelated destination file at a selected path, or a manifest that no longer matches its source.

## Verification

Read back each selected file at the actual destination and compare its hash and mode with
the reviewed manifest. For GitHub, record the PR and exact hosted revision used for verification.
