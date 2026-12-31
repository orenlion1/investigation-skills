---
name: publish-it
description: "Publish an existing task or investigation report as a readable Confluence page or Grafana Page and verify the result. Link to files already verified in Doc Storage. Use when the user says publish it, publish-it, or requests page publication."
compatibility: "Requires Python 3.11+"
---

# Publish It

## Overview

Publish a readable page from a saved TASK, report, or both. Use Doc Storage for any
authorized archive. Never upload investigation files or derivatives as attachments or
page-project downloads, or use the page publisher to write to a repository.

## When to Use

Use for authorized Confluence or Grafana Page creation or updates from saved content.

## Destinations

- Accept explicit local TASK or report paths. Resolve an omitted companion from a verified link
  or matching artifact identity. Honor any active editor barrier.
- Follow [destination selection](references/destinations.md). Use the current request, then
  saved TASK `Publish:` entries, then Config Manager's `destinations` command for `PUBLISH`
  in `.settings` or a selected profile. Confirm the saved or configured list and audiences
  before writing unless already confirmed. Never infer page targets from history settings.
- Treat repositories and directories as file stores. Report legacy entries separately and
  continue with authorized pages. If none remain, ask for a page destination.
- Follow the destination workflow for [Confluence](references/confluence-publication.md) or
  [Grafana Pages](references/grafana-pages-publication.md). Use approved provider access and
  verify the intended audience and placement. If an explicitly requested destination is unsupported,
  report it and obtain authorization before selecting another destination.

## Hydrate and store on publish

Two independent settings prepare saved files. Each applies only when the host's TASK
template offers it:

- `HYDRATE_ON_PUBLISH` updates the saved TASK. Skip it when publishing a report alone.
- `DOC_STORAGE_ARCHIVE` stores the selected files, with or without a TASK.

A template that still offers `HYDRATE_AND_STORE_ON_PUBLISH` sets both with that value.
Resolve each through Config Manager. Use the current instruction, then the saved TASK,
then effective settings. Default to `enabled`. Reject invalid or duplicate values before
writes. Skip a `disabled` step, and both for page-only requests.
Standalone hydration and storage requests remain independent.

Before writing any selected page, prepare once for all destinations:

1. Verify the saved files, page targets, editor closure and disclosure scope. Hydration
   requires Hydrate Task. Archiving requires Doc Storage and its destination. Resolve
   missing inputs or authority before editing. The default and saved settings grant
   no permission. If needed, ask once for the TASK edit and separate archive transfer
   alongside page confirmation. Honor existing grants and separate Git merge gates.
2. To hydrate, use Hydrate Task to update and reread the TASK. Preserve the evidence and accounting
   cutoffs. Reuse a current verified handoff without rewriting it on retry.
3. To archive, use Doc Storage to prepare, store and verify any TASK with selected current
   REPORT formats, required assets and authorized logs under one identity. Reuse
   a verified identical snapshot after checking destination, manifest and bytes.
4. Stop before page writes on failure. Preserve completed work and resume at the first
   incomplete step after revalidation. Use the verified archive for links below.
   Report hydration, storage revision or path, and each page outcome separately.

## Resolve saved content and evidence

1. Use the saved findings and the selected current formats. Preserve the evidence window,
   findings, revision pins and token-accounting cutoff. Publication never reruns the
   investigation or regenerates historical evidence.
2. Compose the page in the saved report's section order or apply the layout change the
   user requested for that page. For an existing page update, reconcile the saved source
   with its current published revision. Match page navigation to the resulting section
   order. For all investigation reports, replace any source contents menu with
   **Key Findings**, **Next Steps**, **Evidence** in that order. Keep charts with findings,
   ranked actions with checks, and supporting sections including usage details in Evidence.
   Use [Grafana tabs](references/grafana-pages-publication.md#report-tabs) or the
   [Confluence layout](references/confluence-publication.md#compose-the-report).
   Refresh **Last Updated Month D, YYYY** in the header for each publication, replacing
   unavailable token placeholders. Verify against the saved version date in the report
   timezone (default UTC). Retain verified counts, original dates and evidence cutoffs.
   Remove legacy “Original report took” and “Report processing duration” fields from
   reports and templates. Preserve incident durations and source timestamps.
   Use a short status line only when it adds current, decision-relevant information. Leave
   dated status history with the evidence that establishes it.
   Preserve heading and remediation row anchors, findings, proposed actions, caveats and evidence links.
   Use the saved or explicitly requested incident title as the display title and page heading.
   Keep an incident ID available in its metadata or evidence link when the display title omits it.
   When a saved report combines its ranked remediation and follow-up checks under **Next Steps**,
   keep one section with the same title, ranked row order and follow-up placement. Put retired
   section aliases on the combined section or ranked table where the destination supports them.
   Preserve a stable, unique permalink for each remediation in the ranked table. Verify the row,
   canonical section and previously shared links. Report any unavailable destination.
   Use labels, units, legends and controls to explain native visuals. Before publishing,
   remove dated status lines already recorded in the timeline, prose that restates a
   heading, chart, caption or table, and routine process narration. Keep current status
   that changes an action, and preserve material interpretation, scope limits, citations
   and accessible text alternatives. Put a repeated claim's evidence link with the
   surviving claim. Native tables and charts may present frozen evidence directly.
3. For a cited local file or a file link presented to readers, use a verified existing
   [Doc Storage link](references/repository-publication.md). Link to its actual accessible
   version and verify the reader audience independently. Do not invent links from a
   configured store or publish a local pathname. Where an existing asset cannot be referenced
   as inline media, use its verified link and adjacent caption. A required missing or
   inaccessible artifact blocks the dependent page write. An explicitly requested storage
   operation runs separately through Doc Storage before the dependent page can publish.
4. Use [HTML packaging](references/html-packaging.md) for saved HTML and the
   [PDF anchoring workflow](references/pdf-anchoring.md) for requested PDF rendering. Select
   only current artifacts. A disabled format creates no download or QA requirement.

## Timelines

Apply the [timeline contract](references/timelines.md) to every saved chronology
on every selected surface, including layout-only updates. Verify the rendered
sequence and its evidence links against the same saved events.

## Dashboard graphs

Recheck [graph coverage](references/graph-coverage.md) on every revision. Use live,
then data-source-linked, then static graphs as reader access permits. Keep dated evidence.
Verify each chart and its explanation independently of links before and after publication.

## Required reference preflight

Run [check_reference_links.py](scripts/check_reference_links.py) on the final proposed page
before any hosted draft, page creation, or update. Use a caller-reviewed `reference-links/v1`
manifest that inventories every material occurrence and its source-derived destination. Map
required local citations to their verified hosted archive links, including exact fragments
where required. Require zero unresolved occurrences. Existing package hashes, a local link,
or an attachment-only preflight cannot serve as proof of valid page references.

When the check fails, preserve its diagnostics and continue independent authorized pages.
After reading back each published revision, repeat the reference check and verify the rendered
anchors, chart captions, audience, and navigation wherever the host permits. Record an unavailable
browser or viewer-session check separately instead of reporting it as passed.

## Common Rationalizations

- “The page needs files, so I can upload a copy.” Use verified Doc Storage links.
- “A publish target lists a repository.” Read it as legacy configuration and resolve the page.

## Red Flags

- Proposed attachments, downloads, commits or pull requests during a page request.
- Required citations without a verified reader-accessible destination.

## Verification

For each destination, report the page URL, exact published version, folder or parent, effective
audience, graph modes and fallback reasons, reference and visual read-back, and any unresolved file links. Identify the archive
revision for each verified Doc Storage link. Record the unchanged evidence window and token
accounting cutoff. Page publication and file storage have independent outcomes.
