# Investigation duration

For channel-backed reports, measure from the actual Slack channel creation time
to the earliest human-authored message or sequence that establishes the supported
causal explanation stated in Root Cause. Inspect later corroboration, corrections,
retractions and recovery verification before accepting that endpoint. A statement
that requests hit the wrong database or that errors occurred is an observation,
not a complete explanation of how the failure arose and persisted. Complete means
the supported causal chain in this report, not proof of every deeper code path.
A proximate mechanism can qualify when it explains that chain; a symptom alone
cannot. A successful
restart alone does not establish that explanation either.

Record candidate milestones and why each qualifies or does not. Preserve early
symptom recognition, technical findings, complete root-cause identification and
formal resolution as distinct events. Do not use the first plausible proximate
observation merely because it precedes the full diagnosis. Do not wait for ticket
creation, administrative closure or a later restatement if an earlier complete
supported explanation exists. A material change to Root Cause requires the
endpoint and all affected duration views to be reassessed.

Use human confirmation required by the selected channel mode. Automated analysis
alone cannot establish its endpoint. For a direct non-channel review, honor the
requested source contract and use a verified formal investigation start when
applicable. Never silently substitute a different start definition. If a complete
supported diagnosis or the required start cannot be established, state
`Not established`; separately report available diagnostic milestones. Do not
label a shorter observation-to-observation interval as investigation duration.

Calculate with source precision and verify internally. The reader-facing callout
contains a human-readable elapsed duration, start/end local times and timezone,
plus a descriptive evidence link. Use sensible rounding and qualify it as
approximate when needed. Do not include Unix timestamps, subtraction equations,
floating-point arithmetic or boilerplate about deeper explanations/metadata
precision. Put only ambiguity that materially affects interpretation into the
methods/evidence section. Keep investigation, response/lifecycle, mitigation,
customer-impact and communication windows separately named.

On refresh, derive the duration callout, duration table, timeline identification
marker and captions from the same selected endpoints and reason. Verify their
agreement with the current root-cause explanation before replacing outputs.
