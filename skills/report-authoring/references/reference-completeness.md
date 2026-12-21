# Material reference completeness

This contract belongs to Report Authoring and is reused by Publish It. It checks required
relationships that existing-link validation cannot see. It does not rerun an investigation,
change evidence windows, revise incident causality or refresh historical token cutoffs.

Contents: [Build and review the source inventory](#build-and-review-the-source-inventory) · [Review the opening](#review-the-opening) · [Local evidence and hosted-page gates](#local-evidence-and-hosted-page-gates) · [Run before delivery and before publication writes](#run-before-delivery-and-before-publication-writes) · [Publication and read-back](#publication-and-read-back) · [Retained regressions and diagnosis](#retained-regressions-and-diagnosis)

## Build and review the source inventory

Read the entire selected report, including reconciliation prose, tables, evidence-index entries
and captions. Record every material incident, historical investigation, backing chat, conversation,
Slack reply and cross-report evidence identity; enumerate every visible label/alias. Resolve the
expected URL from inspected source evidence and retain its object/version/query scope. Keep an
investigation identity distinct from its backing chat; label a backing-chat destination explicitly.
Do not fabricate object paths or fragments when provenance is missing or inaccessible.

Create a private manifest under caller-resolved workflow asset paths. Minimal example:

```json
{
  "schema": "reference-links/v1",
  "reviewed": true,
  "opening": {
    "mode": "telemetry",
    "review_id": "timing-review-2",
    "inputs": {"samples": {"kind": "metrics", "scope": "Site samples in both windows"}},
    "claims": {
      "sequence": {
        "claim": "Connections peaked after failures", "sources": ["samples"],
        "evidence": "One-minute samples separate both peaks", "status": "confirmed",
        "scores": {"impact": 1, "discrimination": 2, "action": 1},
        "decision": "1. Connections peaked after failures", "why": "Changes the next trace to inspect"
      }
    },
    "rationale": "Connection timing distinguishes two windows that the earlier totals combined.",
    "findings": [
      {
        "heading": "1. Connections peaked after failures",
        "figures": ["Figure 1. Site connections"],
        "candidates": [
          {
            "source": "Site and failure series, both windows",
            "scores": {"directness": 2, "scope": 2, "timing": 2, "coverage": 2},
            "why": "Shows both signals on the affected site at one-minute resolution.",
            "figures": ["Figure 1. Site connections"]
          },
          {
            "source": "Earlier fleet totals",
            "scores": {"directness": 0, "scope": 0, "timing": 0, "coverage": 1},
            "why": "Older fleet totals cannot distinguish the current events.",
            "figures": []
          }
        ]
      }
    ],
    "next_steps": ["P0 · Support verifies recovery", "P1 · Engineering tests the fix"],
    "retained": ["Figure 2. Earlier error counts"]
  },
  "references": [
    {
      "id": "prior-cleanup-evidence",
      "type": "cross-report-evidence",
      "identity": "page 123 evidence E4",
      "labels": ["cleanup OOM evidence", "E4"],
      "section": "Historical reconciliation",
      "url": "https://example.atlassian.net/wiki/spaces/TEST/pages/123#E4",
      "provenance": "verified",
      "source": "inspected page 123 version 2, heading E4; retained source record"
    }
  ]
}
```

`section` is optional and literal: use it to disambiguate identical E labels in different sections.
Never globally map E4 across unrelated reports. For a short contextual alias in addition to global
labels, use `scoped_labels: [{"label": "conversation", "section": "Historical reconciliation"}]`.
This keeps an unrelated phrase such as "conversation usage" outside that object's population.
Use the longest complete visible identity phrase so a name and its adjacent ID count as one
occurrence rather than two overlapping references. The helper recognizes native E headings and the report convention `E13 - …` (including bold
Markdown evidence entries) as logical evidence sections across text and PDF. Other PDF locations
use `page N`, so a scoped HTML/Markdown
inventory may require a separately reviewed PDF manifest retaining the same canonical reference IDs
and destinations. Reconcile those per-format occurrence inventories explicitly; do not substitute
unique-URL membership for occurrence parity. Do not weaken scope to hide unresolved references.

`provenance` is `verified`, `unavailable` or `unverified`. The source field names the actual retained
provenance; a string or boolean in a manifest cannot independently establish that it was inspected.
Set `reviewed: true` only after comparing the registry with the complete visible source. The helper
finds all registered labels and flags unregistered UUIDs, alert-group IDs and E identifiers. Other
semantic references and aliases require human/agent source review: this detector is conservative,
not an exhaustive natural-language classifier. Register and resolve its candidates; do not dismiss
an unresolved candidate as nonmaterial without recording the exact occurrence and reason.

Report-owned declaration headings, quoted source/code and native internal PDF destinations require
separate review when outside the helper's supported URI-reference extraction. Unsupported results
remain incomplete. Never label an unverified extraction path as passed, or claim that scanning only
the registry establishes whole-report reference completeness.

## Review the opening

Start from the supplied sources and prior receipt, never just the visible headings. For
telemetry, record stable IDs in `opening.inputs`. Give each input a `kind` and inspected
`scope`. For these kinds use the following fields instead of a single scope.

- `rhyming-incident` requires `scope`, `linked` (all linked workspace input IDs, possibly
  empty), and `coverage` (discovery location, gaps or reason for no link). Cite the incident and
  each linked source together in the relevant claims. Preserve unavailable links and blockers.
- `thread` requires `parent`, `replies` (pagination, cutoff and attachments) and `corrections`.
- `workspace` uses the reference ID. Check `conversation` through the latest in-scope message,
  the **Report tab** (`report`, including confidence, competing explanations and actions)
  and cited `panels` independently. A transcript cutoff cannot establish Report coverage.
  Reopen each on follow-up. Record revision or observation time and ranges. If inaccessible,
  identify the exact limitation and affected unverified claims. Never report a missing tab
  as inspected. Record why a surface is inapplicable for a prompt-only source.

Before scoring graphs, inventory every material assertion in `opening.claims` with stable IDs.
Split compound conclusions. For each record the attributed `claim` and original confidence,
`sources` (input IDs), exact `evidence` checked and independent `status` (confirmed, contradicted,
inconclusive or unverified). Compare denominators, scopes, windows, corrections and counterexamples.
Score impact evidence, discrimination between explanations and effect on the next action
from 0 to 2 each. Use the maximum individual total per headline, highest first. Explain ties.
Set `decision` to the exact numbered heading, `support` or `omit`. Explain `why` for each,
especially excluded, corrected or demoted claims. Give independently important observations
their own finding. Attribute a material high-confidence assessment in Key findings alongside
the independent result and limits. Mark these claims with `confidence: "high"` and put the
exact source-and-confidence phrase from the bottom line in `attribution`. Preserve the
original confidence on the same claim ID. Record a correction separately and update the
independent verdict. A `support` or `omit` decision can remove the claim as a standalone
finding. The bottom line must still attribute and qualify the assessment. This checks visible
attribution only. A confidence label alone cannot verify causality.
Retain prior source and claim IDs and the sources attached to each claim. Add new
evidence without reassigning the original references. Keep the decision table in the
review record. For example, two rows can explain a change of lead.

| Claim ID | Source IDs | Evidence | Verdict | Decision | Why |
| --- | --- | --- | --- | --- | --- |
| C1 | S1, S2 | The corrected peak preceded the symptom | Contradicted | Omit the overlap claim | The two windows do not coincide |
| C2 | S2 | Requests ceased after a failed attempt | Confirmed | Headline | Measures the interruption directly |

Reconcile the inventory against
the actual sources manually. Structural validation cannot discover an unregistered claim
or verify a reviewer's account of an inspection.

Decide the ranking from inspected evidence before checking the layout. On every update,
record why the lead changed or held in `rationale`. Compare with the prior report and
inventory displaced graphs in `retained` (empty when none). Keep earlier evidence dated.
For newly authored or consolidated incident reports, record the exact ranked Next Steps row
labels in `next_steps`, or an empty array when there are no proposals. The opening check
compares that order with the rendered section. Older reviews without this field remain
readable. Verify section links and alias landings during format-specific review.
Add this review to older manifests before delivery. Never infer the ranking from the order
already rendered. Set `reviewed` only after checking both inventories.

For telemetry, start a fresh `review_id` for each decision. Before rendering, enumerate
every material candidate per finding, including the incumbent and credible alternatives
from supporting sections and source panels. Score each from 0 (absent), 1 (partial) to
2 (strong) for directness of measurement, scope match, time alignment and sample coverage.
Compare the sums out of eight. These editorial scores help select evidence. They cannot
establish causality. Apply the same criteria to proposed and incumbent graphs. Recency,
interactivity, visual polish and earlier validation earn no points.

Give each candidate a distinct `source` identifying the inspected series or panel and window.
Explain its strengths, limits and any tie in `why`. List the exact captions it leads in
`figures`, or an empty list for supporting evidence. Keep inseparable paired windows
together. Selected captions must cover the finding's figures once, in descending score
order, with a highest-scoring candidate first. Retain the current lead when it still wins
and record why. A graph can change even when the claim, heading or caption stays the same.
Check the actual plotted series and their prominence at render time.

**Re-evaluate before reuse.** For an update or explicit re-evaluation, rerank from sources
even when the earlier report passed every check. Give the local command below
`--previous prior-coverage.json` and a new output path. Preserve the previous receipt
as history. The command records its digest and permits a changed or reaffirmed decision,
including migration from an older receipt. A changed ID alone does not establish review.
Without a previous receipt, run the same fresh comparison and omit that flag.

Rebuild only the authorized outputs. For a page-only change, review a local representation
of the proposed page from the frozen evidence and preserve the original report. Use the
new passing local receipt as `--approved` for the composed and published versions. Never
supply the superseded approval as a constraint on the new review or regenerate approval
from a published page to excuse drift. Recheck the live and fallback presentations.

For telemetry use the [layout skeleton](report-layout.md#skeleton). List exact numbered
finding headings in rank order and the distinctive opening words of each numbered caption,
including citations when needed to disambiguate. Use plain visible text with spaces normalized.
Each graphic needs an adjacent caption paragraph or HTML figcaption. List both graphs in
a pair. A Timeline can follow the first complete finding. Keep menus and actions after all
headline graphs. Review retained captions in reading order after the headlines.
For source-only investigations, affected-resource inventories or unavailable telemetry,
use `source-only`, `exposure` or `telemetry-unavailable` respectively with a specific
rationale and omit both lists. Verify the applicable layout separately. Never use an
exception to skip a measured finding.

The checker compares Markdown and HTML block order and PDF text and graphic positions.
It validates recorded scores and order. It cannot discover omitted candidates, judge the
scores, identify a chart by its pixels, evaluate CSS or confirm that a
linked image loads. Inspect the rendered result against the reviewed evidence, including
any multi-column Timeline. Resolve ambiguous extraction before claiming a pass.

## Local evidence and hosted-page gates

A source validator may verify a local evidence path inside approved roots and record its hash.
The hosted-page check still requires exact reader-accessible URLs for each required file. Resolve
these from the verified Doc Storage revision, preserving required fragments and link labels.
Check the composed page before a hosted write. A source receipt or an invented URL cannot
establish hosted reference completeness.

## Run before delivery and before publication writes

Use Python 3.10+ in an isolated environment. Install only the pinned requirements from this complete
skill folder; reuse a compatible environment when present. When no PDF is selected, including
an explicit HTML-only publication override, install only
`scripts/requirements-markdown.txt` from this folder and pass only selected Markdown/HTML artifacts;
PyMuPDF is lazily imported only for a selected PDF. Repository test and tagged-release CI still
install the full `requirements.txt`. See the [format contract](../../investigation-delivery/references/delivery-contract.md#report-formats). Markdown parsing uses markdown-it-py
(MIT); PDF text/URI geometry uses PyMuPDF (AGPL-3.0 or its commercial license). These dependencies
retain their licenses and are not relicensed under this repository's MIT license. No npm package
or host installer is required.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r skills/report-authoring/scripts/requirements.txt
.venv/bin/python skills/report-authoring/scripts/check_reference_links.py --manifest references.json --artifact report.md --artifact report.pdf --artifact report.html --output coverage.json
```

Resolve actual private manifest/receipt paths through Workflow Artifact Naming before writing.
Example filenames above are command arguments, not defaults that override repository configuration.
Never put real investigation manifests, reports or receipts in public source commits.

The helper parses visible Markdown (including reference-style links and tables), HTML anchors and
native media labels, and PDF character positions with URI annotations. It requires the complete
visible label to have one destination; a URL in another paragraph or elsewhere on the PDF page
cannot cover an unlinked occurrence. PDF rows include page and character geometry. HTML/Markdown
rows retain a section, rendered line location and occurrence sequence; they do not claim original
Markdown source-line equivalence. Preformatted source blocks are not treated as narrative references.

Require the Report Authoring command above and a receipt with `passed: true`.
Exit code `0` means both checks passed, `1` means unresolved coverage or opening errors,
and `2` means configuration or extraction was unavailable. Inspect `opening_errors`
separately from `unresolved`. The reusable link library alone checks references only. A passing receipt alone never proves that the
registry was complete, a URL was reachable, or an external anchor landed successfully. All three
checks are required separately. A nonzero applicable preflight blocks its dependent page write.

Keep the JSON receipt: artifact names/hashes, manifest hash, reference type/text/source identity,
section, locator, occurrence sequence, expected and actual link, status and exact unresolved count.
`linked` means authored destination match only. Other statuses distinguish missing links, wrong
targets, broken fragments, local-only links, unregistered/ambiguous references, unavailable/unverified
sources, absent registered references and cross-format occurrence-count mismatch. Count occurrences
and unique expected destinations separately. Use receipts only for their exact input hashes; rerun
after any source, companion, manifest or composed-page change. `verify_freshness` is available to
callers that consume a prior receipt; stale or unresolved receipts fail.

For Confluence, only a title-path suffix normalization preserving the origin, space/page ID, query
and fragment is accepted. An altered page ID or removed/changed evidence fragment fails. External
fragment existence still requires the source read and browser acceptance; equality of two authored
URLs does not establish a working destination.

## Publication and read-back

Pass `--approved <local-coverage.json>` to the same command for both the composed
investigation page and the saved page read-back. Use separate receipts. Preserve the local
`opening` unchanged even when hosted URLs require a separate reference manifest. Check the
authored body in reading order without application chrome. Inspect the actual rendered page
for leading finding and graph parity. Before writing, check each required file link against
its verified Doc Storage revision and confirm the intended audience can read it.

For dashboard evidence, hand off the source panel identities, resolved queries and comparison
windows with the approved figures. Apply [Publish It’s graph coverage check](../../publish-it/references/graph-coverage.md)
before writing and on the exact published revision. Keep additional interactive panels under
the same finding, immediately after its approved figures and captions. Record the chosen
rendering mode per destination independently of the link and opening checks.

Report link and order results separately. For example, if the second headline graph moves
below remediation on the saved page, record “Links passed. Publication verification failed.
The second graph follows remediation.” Keep the approved order, identify the affected version
and repeat both checks after an authorized correction. Never approve the changed order by
regenerating the review from the saved page.

Read back the published version and reconcile canonical identities, fragments and occurrence
counts with the preflight. Use the supported browser to verify required evidence anchors,
media captions and file navigation. Record unavailable browser or viewer checks and preserve
the saved evidence cutoff.

## Retained regressions and diagnosis

Tests must cover a linked and unlinked occurrence sharing one target, wrong targets, broken fragments,
native attachments, unavailable provenance, allowed Confluence title normalization, actual PDF URI
annotations and stale receipt detection. Include the bounded 12-target historical population:
2 Grafana history destinations, 3 prior alert groups, 6 external evidence anchors and 1 Slack reply.
Use sanitized identities in public fixtures; preserve authentic pre-fix evidence privately.

Derive historical omission counts from retained pre-fix artifacts, not the number of corrected targets.
Record a newly introduced target separately from an occurrence that was already linked elsewhere.
Separate demonstrated assembly omissions, traced workflow/code causes and remaining hypotheses;
state precisely which artifacts, versions and reference population were audited and what remains
unexamined. A missing-reference gate added here is not proof that all historical publication paths
have been audited or that every existing report is repaired.

## Audit-only responses

When asked to audit without editing, return the occurrence table with each unresolved
location and its exact source-derived destination, or explicit unavailable provenance.
Saying an anchor exists, reporting only counts, or linking a source elsewhere does not give
the caller the missing destinations. Keep authored-link matching separate from navigation.

Reject nested HTML anchors as invalid link markup even when their URLs match: browser repair and native conversion can change the label-to-target association. Escaped examples and preformatted code samples are not authored links. Keep markup diagnostics separate from reference occurrence counts.
