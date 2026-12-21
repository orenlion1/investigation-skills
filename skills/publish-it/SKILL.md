---
name: publish-it
description: "Publish an existing task or investigation report as a readable Confluence page, Grafana Page, or explicitly selected Grafana Notebook and verify the result. Link to files already verified in Doc Storage. Use when the user says publish it, publish-it, or requests page or Notebook publication."
---

# Publish It

## Overview

Publish a readable page or an explicitly selected Grafana Notebook from a saved TASK, report, or both. Doc Storage
owns the file archive. A Publish It request authorizes publication to the selected destination only. It cannot start a
storage run, upload investigation files as attachments, add file downloads to a page project, or
create repository commits and pull requests. This applies to original files and derivatives,
including task files, reports, logs, transcripts, evidence exports, diagrams and theme variants.

## When to Use

Use for authorized Confluence or Grafana Page creation or updates from saved content, or when the caller explicitly requests a Grafana Notebook.

## Destinations

- Accept explicit local TASK or report paths. Resolve an omitted companion from a verified link
  or matching artifact identity. Honor any active editor barrier.
- Use explicit Confluence parent or existing page and Grafana Pages destinations in the request.
  Otherwise read the saved TASK's `Publish:` lines, list the selected page destinations and their
  audiences, and confirm the saved list before writing unless already confirmed in the conversation.
- A Confluence parent selects a new child. An explicit existing page selects an update. A Grafana
  folder or catalog selects a new Page. A verified Page ID or URL selects an update.
- A repository, directory, or `Document storage:` setting is a file store. If legacy `Publish:`
  entries name stores, report them and process the authorized page destinations independently.
  If no page destination remains, ask for one or route a separate explicit archive request to
  Doc Storage. Resolve ambiguity before dependent writes. There is no default destination.
- Follow the destination workflow for [Confluence](references/confluence-publication.md),
  [Grafana Pages](references/grafana-pages-publication.md), or
  [Grafana Notebooks](references/grafana-notebooks-publication.md). Use approved provider
  access and verify the intended audience and placement. Select a Notebook only when explicitly
  authorized. For an update, resolve the existing Notebook UID before writing.

## Resolve saved content and evidence

1. Use the saved findings and the selected current formats. Preserve the evidence window,
   findings, revision pins and token-accounting cutoff. Publication never reruns the
   investigation or regenerates historical evidence.
2. Compose the page in the saved report's section order or apply the layout change the
   user requested for that page. For an existing page update, reconcile the saved source
   with its current published revision. Match page navigation to the resulting section
   order. Preserve heading anchors, findings, proposed actions, caveats and evidence links.
   Use the saved or explicitly requested incident title as the display title and page heading.
   Keep an incident ID available in its metadata or evidence link when the display title omits it.
   When a saved report combines its ranked remediation and follow-up checks under **Next Steps**,
   keep one section with the same title, ranked row order and follow-up placement. Put retired
   section aliases on the combined section or ranked table where the destination supports them.
   Verify both the canonical and previously shared landings and report any unavailable alias.
   Use labels, units, legends and controls to explain native visuals. For requested prose
   edits, remove narration that repeats the visual and retain material interpretation,
   scope limits, citations and accessible text alternatives. Native tables and charts may
   present the frozen evidence directly; they do not serve as file storage.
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
