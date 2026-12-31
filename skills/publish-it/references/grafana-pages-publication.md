# Grafana Pages publication

Publish a saved TASK or report as a readable Grafana Page. The published page must grant view
access to authenticated members of the destination Grafana organization. Page URLs identify the
same saved artifacts and evidence cutoff as the other Publish It destinations.

## Resolve the stack, page and audience

- Use the HTTPS URL on the destination stack from the request, saved TASK or confirmed
  Config Manager [destination list](destinations.md). The catalog has path `/a/grafana-assistant-app/pages`. A catalog URL with a
  `folder` query parameter names that exact folder UID. A published page URL has a page ID or slug
  after `/pages/` and selects an update. Match IDs and slugs to hosted records. Resolve malformed,
  ambiguous or unsupported URLs before writing, including Assistant workspaces and draft URLs.
- Use `gcx config list-contexts` to match the URL's origin to a configured Grafana Cloud context.
  Use that explicit context throughout, with an authenticated user login for publishing. Read
  `gcx agent skills get grafana-pages -o text` and the installed command help to verify the release
  workflow. Use the host's Grafana CLI setup procedure if supplied.
- Read the folder or existing page in the Pages catalog and inspect current effective sharing.
  The publisher's access alone does not establish the audience. For an update, resolve the stable
  page ID, existing title, category, folder or unlisted state, and current revision before pulling.
- A new page in a catalog without a specified folder is unlisted with organization link sharing.
  For a specified folder, verify that its inherited view permission covers the organization
  before publishing there. If inheritance is restrictive or unverifiable, request an authorized
  organization-readable folder or permission to use an unlisted page with organization link access.
  Leave the folder ACL and the other pages in it untouched.
- For an existing page, preserve the organization-readable folder or unlisted sharing. Where
  sharing is restricted, resolve authorization for the organization-wide audience before writing.
  Grafana can remove a page from its folder when switching to organization link sharing. Confirm
  that placement change if needed under the caller's authorization. Public exposure and editor
  grants are outside the organization-view requirement.

## Compose and validate the frozen report

Apply the [required reference preflight](../SKILL.md#required-reference-preflight) before any
hosted draft creation or update. Resolve cited task, report, log, figure and evidence files to
[verified Doc Storage links](repository-publication.md). Keep the page's citation labels and
anchor destinations. If a required archive link is missing or inaccessible, preserve the
diagnostic and stop the dependent publication.

Create a Grafana Pages draft using the SDK template, or pull the verified existing page into a
private working directory. Compose the saved document as a React/TypeScript page with the supported SDK provider and
readiness signal. Preserve headings, timeline, captions, caveats, findings, and evidence
references. Apply the hosted theme to the full page and test narrow and wide viewports.
Use native presentation components for the readable report and frozen-data drilldowns. For
figures from the archive, use verified existing media links or link the caption where inline
rendering is unavailable. Keep artifact files out of the project and do not add download
payloads or exports of them. Follow [graph coverage](graph-coverage.md). Use viewer-scoped
SDK queries and native panels with fixed evidence-window presets, a refresh control and
visible source labels. Verify the pulled bindings and actual panel use against the dashboard.
Keep saved figures available even when a viewer cannot query the data source.

Validate the composed HTML, reader-accessible archive references and anchors against the
reviewed inventory. Read back the exact built revision before releasing it.

Apply the [timeline contract](timelines.md) to each event sequence and verify the rendered result.

## Report tabs

For every report, measure the distance to each section at desktop and phone sizes using
the [visible content gate](visible-content.md). When a reader must scroll more than two
viewport heights to reach a heading, move that section into a directly accessible tab.
Keep the tab list near the top and reachable while scrolling long tables. Keep the
overview first. Give each distant section its own labelled tab, preserve its content
and ID, and show the content on first selection. Keep all sections visible in print.

For new and updated investigation reports, keep the title and metadata above exactly three
primary tabs. Place additional subsection tabs inside the appropriate primary panel. Remove the “In this report” menu from the Page, including any copy imported from HTML.
Preserve the original report date and verified token counts. Omit “Token count
unavailable” from the header. Show **Last Updated Month D, YYYY** using the publication date
in the report timezone (UTC if unspecified). Refresh it on every publication and verify it
against the hosted revision timestamp. Keep the evidence window and accounting cutoff fixed.
Omit redundant dated status lines.

1. **Key Findings** opens by default. Lead with the conclusion, headline charts, captions,
   citations and material caveats.
2. **Next Steps** keeps ranked remediation rows, their permalinks and follow-up checks together.
3. **Evidence** groups the remaining sections in source order, including timelines, supporting
   analysis, live graphs, checks, evidence index and token usage details where present.

Under **every tab**, make each subsection heading an independently operable disclosure.
Use consistent full-width rows, a visible expand indicator, heading semantics and native
keyboard controls. Group the heading with its content through the next peer or higher
heading. Nest lower-level groups, keeping captions, charts, filters and tables with their
section. Keep unheaded introductions visible. Start findings and actions expanded and
outer evidence sections collapsed. Preserve the reader’s choices across tab switches.
Do not double-wrap existing disclosures or put interactive links inside a toggle button.
Expand all content for print.

Show one panel at a time without another disclosure around either primary section. Use a
labelled tablist, linked tabs and tabpanels, visible focus and selected state, arrow keys,
Home and End. Preserve existing heading and row IDs. For internal links and incoming section
URLs, select the target tab and expand its ancestor disclosures before scrolling to the target.
A direct link takes precedence over the default tab.

Inspect all three tabs at narrow and wide widths. Collapse and reopen a subsection under each tab with keyboard and pointer. Check that sibling states and interactive controls survive. Test keyboard switching, a cross-tab citation,
a copied link into collapsed evidence and a ranked row link in a fresh viewer. Confirm the
header date, absence of duplicate navigation and preservation of charts, links and caveats.

Apply the [visible content gate](visible-content.md) before and after publication.

## Add section and remediation permalinks

<a id="add-heading-permalinks"></a>

Give every subsection in all three tabs a stable unique DOM ID and a visible permalink,
including nested headings, expandable summaries and headings without existing IDs. Place
the link beside the label, separate from the toggle. Activating or copying it must not
collapse the section. On direct load expand the target itself and every containing group.
Inventory all subsection links and verify a one-to-one mapping to their targets. Test a
copied nested link from each tab in a fresh viewer, including after a tab switch.
 Preserve existing published ids when
headings are renamed or reordered. Reserve those ids before assigning any new ones. For new
headings, use readable slugs and deterministic suffixes for collisions, including headings
with the same title. Keep a mapping from source fragments to rendered ids and update the
tab destinations and internal links together.

Add a real heading permalink beside the heading with an accessible name such as “Link to Next
steps”. Its href is the canonical published Page URL with `section=<heading-id>` set using
`URLSearchParams`. Preserve relevant viewer state from the hosted URL and use a URL that works
outside the Page iframe. For updates, build links from the verified catalog identity. A temporary build UID can
differ from the published ID. Preserve existing section-only links. A later explicit tab
choice must survive reload even when an earlier section parameter remains in the address.
In a new project, resolve the published identity from the supported
host context when available, then verify the final canonical URL after first publication.
In an SDK project, use `grafana.navigate({ kind: 'page', id: pageId, section: headingId })` for
ordinary in-page activation and scroll to the matching heading. Preserve the anchor's native
behavior for copying the link and opening it in another tab. Allow for the sticky header so it
does not cover the heading. Follow the installed SDK guidance for host navigation and readiness.

For the ranked Next Steps table, put a stable readable `remediation-<action>` id on each
row and place a visible permalink beside the action label in the Remediation cell. Use
the same canonical `section` URL and in-page activation used for headings, with the row
as the scroll target. Give the link an accessible name derived from the action label.
Base identity on the action and preserve a published row id when its label, rank or
position changes. Retain shared section and table aliases.

Before publishing, check that each permalink and internal link maps to exactly one
rendered target and opens it in the preview. After publishing, open a copied section link
directly in a fresh viewer tab, including a repeated-title heading when present. Verify the
correct heading or remediation row is visible and the URL remains on the intended Page.
Switch to a different tab, reload the resulting address and verify that tab is still selected
before clicking anything. Check every remediation link and open a copied row URL in a fresh viewer tab. Record the checked URLs
and any unavailable browser or viewer checks against the exact revision.

## Publish the verified build

Push using `gcx pages drafts push` in the verified context. Read back the resulting build identity
and wait for the build to finish. Capture and inspect `gcx pages drafts snapshot` for the verified
build using the selected themes and representative viewport widths. Check the page background,
timeline, figures, captions and evidence sections. A timeout, incomplete upload or failed build
requires reconciliation and a successful read-back before publication.

Use the **Investigation** catalog category (`investigation`) for a new Page unless the user
selects another category. Pass the selected value with `--category` for either new placement.
For an existing Page, keep its current category unless the user explicitly requests a change.
Use the exact verified draft and explicit context for the relevant publish command.

```sh
# New page. Authenticated organization members open it by link.
gcx pages drafts publish --context "$context" --dir "$project" --unlisted --link-sharing --category investigation

# New page in the authorized folder, after verifying its inherited organization access.
gcx pages drafts publish --context "$context" --dir "$project" --folder "$folder_uid" --category investigation

# Update the same Page pulled earlier, after reconciling its current published revision.
gcx pages drafts publish --context "$context" --dir "$project"
```

Folder and unlisted options are alternative placements. For a selected existing page that needs
an authorized sharing change, use **Page actions → Share → General access → Anyone in this
organization with the link**. Apply the change to that page, with no expiry unless specified, and
verify the saved setting. Use the supported sharing dialog when the CLI update preserves existing
permissions.

## Verify the hosted result

Read the exact page and its revision back from the published catalog and open its stable URL.
Verify the recorded catalog category against the selected or preserved value.
Check the rendered content, charts and captions, navigation and required references on the
published revision. Verify access in the saved Share dialog or confirmed folder permissions.
For link sharing, verify the organization-only scope and any expiry. Where a separate authorized
viewer session is available, use it to check view access without relying on publisher privileges.
A catalog entry marked unlisted alone is insufficient evidence for organization access.

Record the URL, page ID, published version or revision, category, folder or unlisted placement,
verified audience, expiry if present, and content checks. Reconcile ambiguous create or publish results
using hosted identity and release history before retrying. If the required audience, revision or
render cannot be verified, report the result as incomplete and retain the existing page identity.

See [Build Grafana Pages](https://grafana.com/docs/grafana-cloud/ai-tools/gcx/resources/build-grafana-pages/)
and [Grafana Pages sharing](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/platform/pages/).
