---
name: publish-it
description: "Publish an existing task, report, or both to Grafana Pages, Confluence, GitHub or Bitbucket, then verify each result. For paired Confluence and repository publication, link report exports to their verified repository revision from the readable page. Use when handling `publish it` or `publish-it` with a TASK or report path. Does not run an investigation or publish a software release."
---

# Publish It

## Overview

Resolve destinations, package existing artifacts, and publish and verify each selected Grafana
Page, Confluence page, or GitHub or Bitbucket repository pull request. Use host-supplied Rovo
Dev MCP for Atlassian authentication, scoped grants, tool discovery and transport. Use approved
GitHub tooling with existing access for GitHub.

## When to Use

- `publish it` or `publish-it` requests with a saved TASK path, report path, or both.
- Authorized publication to one or more destinations named in the task or request.
- Packaging selected report formats, diagrams and cited assets for publication.

## Arguments

Accept `task` and/or `report` (at least one) as explicit local file paths, plus zero or more
destinations. These are arguments to the agent's skill invocation, not an installed shell
command; accept equivalent natural-language arguments:

```text
publish it --task docs/tasks/TASK-example.md
publish it --report docs/reports/REPORT-example.md --parent <Confluence parent URL> --repo <repository URL>
publish it --task <TASK path> --report <report path> --page <existing Confluence page URL>
publish it --report <report path> --grafana <Grafana Pages URL>
```

| Argument | Identity (do not confuse them) |
| --- | --- |
| `task` | The parent TASK document |
| `report` | The report document |
| `parent` (may repeat) | Confluence page that will contain a new child report page |
| `page` | Existing Confluence report page to update |
| `grafana` (may repeat) | Grafana Pages catalog, folder, or existing published page URL |
| `repo` (may repeat) | Repository that receives the artifacts through a pull request |

## Destinations

Resolve the effective destination list before any write:

1. Destinations in the current request (`--parent`, `--page`, `--repo`, `--grafana`, or their
   natural-language equivalents) replace the saved list for this publication.
2. Otherwise use every `Publish:` bullet in the verified saved task's Resources, in order. A
   profile loaded through Profile Manager (when supplied by the host) renders one bullet per
   stored destination; read the saved task, never the profile store.
3. A request may narrow the saved list ("Confluence only", "skip the repository").

When any destination comes from the saved task rather than the current request, list the
effective destinations with their kinds, sites, identities and visibility. Confirm the list
in the current conversation before the first write. Local packaging and preflight may run first.
Reuse confirmation already given in this conversation.

There is no default destination. Do not reuse a previous investigation's site, parent or
repository, or invent a location. When neither the request nor the saved task's Resources names
a destination, write nothing and tell the requester that no publish destination is configured,
offering both ways forward:

- **Supply one now.** Append the supplied destination as a `- Publish:` bullet under the saved
  task's Resources, one bullet per destination, leaving every other line unchanged; read the
  task back, then publish from the saved task. Record that the task changed, as for any task
  edit before publication.
- **Configure it once.** Add the destination to the profile through
  Profile Manager (when supplied by the host) and reload the profile into the task, so later
  publications of tasks that load the profile do not stop here.

Give the same feedback for a repository destination that names no directory and whose
repository documents no location for investigation reports: the destination is incomplete, and
the requester either supplies the directory, which replaces that task bullet, or updates the
profile and reloads it. Complete destinations without that dependency still publish.

Classify each entry, deduplicating aliases of the same destination:

| Entry | Destination kind | Procedure |
| --- | --- | --- |
| Grafana Pages catalog, folder, or published page URL on a verified Grafana Cloud stack | Grafana Page with organization-wide viewing | [Grafana Pages publication](references/grafana-pages-publication.md) |
| Confluence page URL, page ID, or page title | Page: a new child of that parent, or an update when `page` selects an existing report page | [Confluence publication](references/confluence-publication.md) |
| GitHub or Bitbucket repository URL, optionally with a branch and directory, or a short name with verified provider context | Repository: a publication branch and pull request | [Repository publication](references/repository-publication.md) |

Resolve unclassified or ambiguous entries with the user before dependent writes. Never guess
a provider, site or repository from a bare name.

An explicit publish request, together with that confirmation for saved destinations, authorizes
the page and its uploads within the verified audience and placement, or one publication branch,
its commits and one pull request in each repository. It does not authorize investigation execution, messages,
tickets, releases, merging or approving the pull request, pushing to a default or protected
branch, other source-control changes, changes to production resources, or changes to other pages
or repositories. Existing authorization needs no repeat prompt.

Package and run reference preflight. For a report going to both Confluence and a repository,
attempt and verify repository publication first. Follow the
[repository export link procedure](references/confluence-publication.md#repository-export-links)
to link verified exports or use the Confluence attachment fallback after a definitive repository
failure. Reconcile pending or ambiguous repository operations before choosing the fallback.
Independent destinations proceed in resolved order. Record and return each destination's outcome.

## Resolve and package

1. Read the supplied saved files and verify ownership, format, title, identity and relevant policy.
   Honor any active editor/check barrier before consuming its task; do not reopen an editor just
   to publish an already saved input. Resolve a relative path against the caller's target repository.
2. Locate an omitted companion using explicit artifact links, canonical metadata, or the verified
   task identity through Workflow Artifact Naming (when supplied by the host).
   Honor explicit paths and configured directories; never select the latest similarly named file,
   rename an existing task, or scan unrelated directories. Reject conflicting task/report identities.
   If no companion exists, publish the available input within scope and disclose what is missing;
   do not claim both were published. If the caller requires both, stop that publication until both
   are available. A task-only publication presents its saved requirements and recorded outcomes;
   it does not execute them or invent a completed investigation report.
3. Accept the caller's frozen artifact inventory, explicit selected formats/themes, source
   identity/hashes and authorized output paths. Without a host settings adapter, use the
   supplied artifact formats and preserve their verified appearance; ask for a missing choice
   only before an operation that needs it. Never invent profile defaults or require a profile
   manager, task template, investigation workflow or report companion. If the host supplies
   validated settings, honor disabled formats and reject unresolved task/report conflicts.
   Rendering a missing variant requires an authorized host renderer and verified source;
   stop that derivative operation if either is unavailable. Follow
   [HTML packaging](references/html-packaging.md) and
   [HTML-only Confluence](references/confluence-html-only.md) for format/theme overrides.
   Build a bounded inventory: parent TASK, selected original reports and matching generated companions,
   every report diagram and caption, theme variants, editable diagram sources, and actually cited
   local evidence. Follow links only within verified authorized roots. Do not upload whole task/log
   directories, credential caches, conversation transcripts or unreferenced files. Resolve filename
   collisions and unsafe symlinks before upload. Preserve original filenames and bytes; disclose
   any necessary sanitized derivative rather than silently rewriting an original.
4. Inspect the current report validation and diagram inventory. Require selected deliverables to
   match the same source/version; do not silently attach a stale PDF. Publication alone preserves
   evidence windows, revision pins, findings, captions, caveats and token-accounting cutoffs.
   Reference Token Usage (when supplied by the host) for accounting requirements rather than
   recounting publishing as historical investigation. Generate selected HTML under its procedure;
   other new formats or evidence refreshes require authorization and their report/diagram checks.
5. Resolve any local publication manifest, composed HTML and read-back evidence paths through
   the caller's explicit authorized paths, applying host naming policy when configured. Record input hashes, the selected destination, file
   roles, attachment/media mappings, published version, checks and remaining gaps. Preserve local
   source files and user configuration; never store upload credentials or signed URLs in evidence.

## Required reference preflight

The standalone validator is [check_reference_links.py](scripts/check_reference_links.py).
Its reviewed manifest uses `reference-links/v1` with a nonempty `references` list: each
entry has unique `id`, `type`, `identity`, `source`, nonempty `labels`, `provenance`
(`verified`, `unavailable` or `unverified`) and a source-derived `url` when verified.
A missing or unreviewed manifest blocks publication; never synthesize proof from a link list.
For HTML/Markdown install only [Markdown requirements](scripts/requirements-markdown.txt);
PDF input additionally uses [full requirements](scripts/requirements.txt). Run the checker
with `--manifest`, repeated `--artifact`, and a private `--output` receipt. It requires zero
unresolved authored occurrences; destination navigation remains a separate check.


Before **any publication write** to any destination, including attachment preparation/uploads,
draft creation, branch pushes and pull requests,
apply the bundled reference validator and the caller's reviewed reference manifest.
For Confluence, apply the attachment-only source check before uploads, then the strict
hosted-reference check before writing the page. For a repository package with relative references, apply
the [repository package preflight](references/repository-publication.md#validate-the-package).
Require zero unresolved occurrences under the applicable procedure. Link lists, inventories,
hashes or conversion dry runs cannot substitute.
Keep every occurrence in the inventory, linked or not: local evidence links and plain-text
identifiers such as an incident ID stay in it, and an unlinked required occurrence blocks however
many links and hashes pass. The attachment-only check, Publish It's
[source validator](scripts/validate_publication_source.py), accepts a local occurrence only when
its authored and registered targets match, its regular non-symlink file exists inside the
approved roots and its hash is read back; its receipt permits only those uploads, never a page write.
Stop publication on a missing, wrong-target, broken-fragment, ambiguous, unavailable or unverified
required reference. Preserve the diagnostics; never invent a destination to pass the gate.

For Confluence, repeat the occurrence check after publication against saved published HTML from
the same page identity/version, verify native media with adjacent captions and selected report downloads,
and compare download hashes. Retain the preflight and saved-page receipts with explicit browser,
anchor-landing and preview results. A browser capability or authentication gap stays incomplete.

## Publish and verify

Follow each selected destination procedure above before external writes.

For Confluence, compose a readable page with native figures, captions and supporting evidence.
Use a labeled repository package link and direct revision-pinned links for verified exports.
Upload the selected exports as labeled download cards when no repository counterpart is selected
or repository publication or file verification definitively fails. Keep parent TASK and evidence provenance
available under the [page procedure](references/confluence-publication.md). For HTML, apply the
[download, theme and verification procedure](references/confluence-html-only.md) and report its
outcomes for the selected delivery path.

Confluence completion requires the intended published page and hierarchy, all selected file downloads,
the full diagram/caption/evidence inventory, working anchors and native media, and the requested
download/hash checks. Use the browser for visual acceptance where needed. Record partial delivery
and the exact remaining operation or unmet requirement if a capability is unavailable; retain the
existing page identity for resumption instead of creating duplicates. Update an owned local task or publication record
only within scope. After a task changes, refresh its selected download or repository link and
verify the new file hash, or explicitly identify the linked saved snapshot.

Return, for each destination, the page URL or the pull request URL with its branch and commit,
what was published and attached, verification results, and any gaps. For Grafana Pages, include
the verified audience, listing, expiry if present, and published version. In every plan or result,
state that the investigation is not rerun and its evidence window and token-accounting cutoff
stay unchanged.

## Common Rationalizations

- "Rerun the investigation so the numbers look fresh." Publication never reruns the investigation or refreshes its evidence window and token-accounting cutoff.
- "The page link is proof enough." Read the published page back and verify content, attachments, and media.
- "One destination succeeded, so it is published." Every destination in the effective list gets its own outcome; report the ones that failed or were skipped.
- "No destination is configured, so pick a sensible one." There is no default: tell the requester, then append the supplied destination to the task's Resources or have the profile updated and reloaded.
- "Push straight to main; it is only documentation." A repository destination receives a publication branch and a pull request; merging stays separately authorized.
- "Skip the original files; the page summarizes them." For Confluence, the original report and available parent TASK ship as downloadable supporting evidence.

## Red Flags

- Regenerated or re-dated historical evidence during publication.
- Missing or unverified task/report downloads, or additional attachments for already verified repository exports.
- An unresolved, guessed or defaulted destination or repository directory, or a saved `Publish:` bullet silently dropped.
- A direct push to a default or protected branch, a force push, or a merge without separate authorization.
- Atlassian authentication handled outside Rovo Dev MCP.

## Verification

- Each published page was read back and matches the packaged artifacts.
- A Grafana Page has verified organization-wide view access and renders the verified report revision.
- Selected exports resolve and match the verified package. Attachments download and cited native media render, including diagram themes.
- Each repository pull request was read back and its published files match the package. Verify
  the open pull request when publication ends there, or the exact merged target revision if
  the caller separately authorized the merge.
- Every destination in the effective list has a recorded outcome, and each destination, its permissions, and its page or repository identity match the authorized request.
