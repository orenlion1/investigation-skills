# Confluence page publication

Use the host's approved Rovo Dev MCP access and live tool schemas. Resolve the site,
space, parent or explicit existing page, exact version, and audience before writing.
A supplied parent authorizes a new child. An explicit existing page selects a version
update using the provider's concurrency guard. Reconcile title collisions or ambiguous
writes against the stable page identity before retrying.

## Prepare the page

Read the saved inputs. Follow [destination selection](destinations.md) for TASK and
Config Manager targets, including confirmation of the audience and placement. For HTML-only reports use [HTML-only Confluence publication](confluence-html-only.md).
The page contains readable findings, proposed actions, timeline and supporting references.
File snapshots belong in Doc Storage. Page writes don't upload TASK, REPORT, LOG, HTML, PDF,
images, source files, or evidence as attachments.

Apply the [visible content gate](visible-content.md) before and after publication.

## Compose the report

For new pages and revisions, including HTML-only sources, use the three report groups
and Last Updated metadata from [Publish It](../SKILL.md). Use reader-accessible native tabs
when available, with Key Findings selected initially. Otherwise use three ordered top-level
headings and nest supporting headings under Evidence. Omit the “In this report” menu.
Use native expand controls for subsections in all three groups where supported.
Start findings and actions open and evidence collapsed when configurable. Confirm that
links reveal nested targets and verify each group by closing and reopening a subsection.
Where expansion would hide a link target permanently, retain visible headings and report
the platform limitation. Give each subsection, including nested expand panels, a unique stable heading anchor
and a visible link beside the heading. Preserve old destinations, distinguish repeated
titles and verify copied links in a fresh reader view across all three groups. Verify all three groups, links into Evidence,
ranked actions and the version date in the published reader view.

Compose native Confluence paragraphs, headings, tables and links using a supported content
representation. Preserve headings and required anchor landings from the source. Keep diagrams,
captions and the evidence cross-references in their original narrative order. Use verified
existing media or a viewer-accessible Doc Storage reference if the renderer supports it.
Otherwise show the caption with a verified figure link and keep the readable content.

Apply [graph coverage](graph-coverage.md) to dashboard evidence. Verify a supported
chart integration actually renders for readers before relying on it. Use the static
figure when the destination cannot render a data-bound graph.

### Timelines

Apply the [timeline contract](timelines.md) to each chronology, even when the saved
source is a table. Keep the linked event transcript and any expandable detail.
Use a verified archived timeline figure inline when supported or link its caption
beside the native visualization. Verify the result in the saved page.

## Repository export links

Resolve existing verified [Doc Storage links](repository-publication.md) for report exports,
task, supporting files and cited evidence. A confirmed page write is independent of a
storage transfer. Do not fall back to attachments or repository writes if storage is missing
or inaccessible.

## Reference gate before the first write

Use Publish It's reviewed reference checker on the composed page. Map every required
occurrence to an exact accessible link and confirm its anchor target. Local archive receipts
and file hashes support scope and identity. They do not replace authored-link coverage.
Require zero unresolved occurrences before creating or updating the page.

## Validate and prove publication

Read back the same page by stable ID and version. Verify its content, heading anchors,
timeline, figures and captions and every required archive link. Confirm the parent, audience
and access restrictions. Use browser verification for available media, preview and navigation
checks and disclose any unverified interaction. A successful write alone is not a verification.

## Record and resume

Record the page URL and version, parent and audience, saved evidence and accounting cutoffs,
verified archive revision and reference or rendering gaps. On an ambiguous response check
the known page or child list before retrying. Preserve any existing stored snapshot.

## Conditional format inventory

Use only the current selected source and archive variants. A disabled format does not
require a derivative, dependency, link or preview. The page itself remains readable
with the available verified source.
