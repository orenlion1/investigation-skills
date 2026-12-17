# Slack screenshot evidence

Review material attachments in channel history and thread replies, including image-only
messages. Use Slack file access to retrieve the image bytes and inspect at readable
resolution. A filename, preview listing, or alt text establishes that an attachment
exists. It does not establish its contents. Record inaccessible or unreadable images
and their effect on the conclusion. Keep Slack-only evidence reads within Slack.

For each material screenshot retain the uploader, message permalink, posting time and
timezone, and attachment identity. Record the measured signal, units, visible scope,
clock labels, and any disclosed timezone separate from the Slack posting timestamp.
Treat unlabeled timezone, date, sample coverage, underlying query, and tenant attribution
as unknown. Distinguish approximate chart readings from exact visible table values.
Never reconstruct missing samples or infer sustained load, incident-wide impact, or a
baseline from a cropped image or short window.

When a screen capture shows a database wait spike, explain the components it shows
and whether the image ties that spike to the incident's affected workload. For blocking
grids, distinguish visible waits from repeated rows, independent sessions and affected
users. A visible wait is evidence of a sampled blocking duration. It is not the
investigation duration, impact duration, or proof of the initiating transaction.
Corroborate the mechanism with operator evidence and mitigation read-back. A later image
that confirms a finding does not move an earlier complete diagnosis timestamp.

Integrate material screenshots into the claim ledger, chronology, relevant report
sections and visual sources. Embed a legible safe image, or quote bounded findings and
link the original message when the raw image exposes private account details, personal
data, IDs, query text, or payloads. Inspect the actual pixels before embedding. Captions
explain what the image supports and what remains unknown. Keep screenshot observations
separate from reproduced operational comparisons and from the Slack message activity
chart. Do not change commenter counts just because attachments from already reviewed
posts were inspected.
