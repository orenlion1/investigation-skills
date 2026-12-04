---
name: workflow-artifact-naming
description: "Name and place TASK, SPEC, PLAN, REPORT, LOG and supporting workflow artifacts. Use when resolving artifact paths, creating or updating workflow documents, or renaming artifacts in scope. Excludes production source and test filenames."
metadata:
  version: "0.2.36"
---

# Workflow Artifact Naming

## Overview

Use the portable [naming and placement contract](references/workflow-artifact-naming.md)
when resolving, creating, updating, or explicitly renaming workflow artifacts. Read the
target repository's applicable instructions and preserve its approved destinations.

Resolve identity and location before a dependent write. The packaged
[read-only resolver](scripts/resolve_artifact_names.py) needs Python 3.8 or newer and
only its standard library. It works from any copied skill location with an explicit
target repository root, without a TASK, lifecycle skill, ticket, or external service.

Naming advice and configuration grant no write or migration authority. Inspect
ownership, collisions, symlinks, and local changes before authorized writes; preserve
historical artifacts and user configuration. Re-read successful outputs and their
links. Copy the complete runtime folder together so references and the helper remain
self-contained.

Without the resolver, apply its rules by hand and show them: destination precedence is an
explicit destination, then the target root's `workflow-artifact-naming.json` `locations`, then
the defaults `docs/tasks/TASK-{slug}.md`, `docs/specs/SPEC-{slug}.md`, `docs/plans/PLAN-{slug}.md`,
`docs/reports/REPORT-{slug}.md` and `logs/LOG-{slug}.md`. The slug is the lowercased title with
each run of characters outside `a-z0-9` replaced by one hyphen. Before any rename, list the
old-to-new map with ownership, inbound references and collisions checked; an existing target
stops that rename.

The host owns editor continuations and report identity. Resolve an existing artifact from
its verified caller-supplied path; a newly calculated name never authorizes renaming it.
This resolver has no sibling-skill runtime dependency.

## When to Use

- Resolving the name, type, extension, or destination of a TASK, SPEC, PLAN, REPORT, or LOG artifact.
- Creating or updating workflow documents and their supporting outputs.
- An explicitly authorized, scoped rename of an existing workflow artifact.

## Common Rationalizations

- "A numeric suffix avoids the collision." Collisions stop the write; never invent suffixes or overwrite existing artifacts.
- "Production files should match the convention too." Production source, tests, native packages, imports, and repository metadata keep their established conventions.
- "The resolver is optional for a quick file." Resolve identity and destination with the read-only resolver before any dependent write.

## Red Flags

- A rename outside the explicitly authorized scope.
- A guessed destination instead of the documented precedence (explicit destination, repository configuration, defaults).
- An overwritten artifact, broken reference, or unnoticed symlink.

## Verification

- The resolver's output matches the written path, name, type, and extension.
- Saved files were reread and their identity, content, format, and links verified.
- Pre-existing artifacts, configuration, and references remain intact.
