# Publish a verified incident review

## Resolve publication destinations

For `publish it` targeting a verified post-incident review, resolve the saved artifact
and its incident ownership before choosing destinations. For a revision, resolve
the exact existing page and its current revision. If its identity is unclear,
clarify the target before writing. For a new publication, apply this order:

1. Use destinations explicitly supplied in the current request.
2. Otherwise use the verified TASK's explicit `Publish:` entries under `## Resources`.
3. If neither supplies a destination, use the dedicated incident review publication
   setting only when the receiving host declares one. A missing or invalid host
   destination blocks publication until the user supplies or corrects it.

Verify TASK and host destinations, including placement and audience, and confirm
the effective list before the first write. Reuse applicable confirmation already
given in the current conversation. Pass the confirmed list to the installed
Publish It skill as scoped invocation arguments. This package defines no default
destination, provider credentials, or configuration file. The source investigation
and its publication settings supply evidence only.

## Publish and verify

Carry the [vertical timeline](report-visualizations.md#one-integrated-action-chronology)
from the verified ledger into each selected view, including presentation-only revisions.
Use Publish It’s timeline workflow when installed. On Grafana Pages, HTML and PDF keep
the source colors, markers and linked text. For Grafana Notebooks and Confluence use
native linked event blocks with visible markers and connectors if styling is restricted.
Verify each saved view against the ledger. Disclose losses of color or geometry. Never
replace the timeline with only a table or a figure link. This does not select additional
formats or destinations.

- Hand an explicitly requested saved report or PDF to Publish It. For a request to revise a published review, resolve its existing page ID and revision. Update that page and its selected download together. A presentation-only change reuses the saved evidence and cutoff. An evidence correction can include newly inspected material within the saved evidence boundary without turning publication into an unrelated rescan.
- For a Grafana Pages folder name, verify its title and UID on the intended stack. Store the catalog URL with that UID when the user requests a local destination preference. Use the host's Profile Manager, if available for profile updates and follow the host guide. Update only the selected Grafana Pages entry in a multi-destination setting. Preserve other entries and the private, ignored store. Updating a profile does not mutate a saved TASK or authorize writes to other destinations.
- Use the installed Publish It skill's Grafana Pages procedure for user authentication, organization View access, draft rendering, and publication. Reconcile the live revision and folder before updating an existing page. Transfer the report title, header facts, sections, captions, source links, and current PDF together.
- Inspect original source and export citations, including bare incident or investigation identifiers. If reference preflight blocks on a real unlinked identifier, verify the destination against the incident source and obtain approval for a corrected publication copy when the user selected the original PDF. Keep its text, visuals, findings, and evidence cutoff unless the requested change affects them. Verify the derivative and retain the original when the user approved a separate copy. Verify archived and revised files by hash and rerun preflight on the exact composed Page and PDF.
- For explicitly requested [datasource-backed graphs](grafana-assistant-evidence.md#add-datasource-backed-graphs-on-explicit-request), stage the host-owned live panels alongside the fixed review. Verify their query behavior separately from static reference preflight. Ordinary publication remains a frozen snapshot.
- Read back page identity, version, revision, folder and inherited viewer access. Compare the hosted report and embedded PDF or verified download with the staged bytes. Inspect desktop and narrow-viewport renders. Record separately whether the browser download was exercised and whether a sign-in or capability gap prevented it.
