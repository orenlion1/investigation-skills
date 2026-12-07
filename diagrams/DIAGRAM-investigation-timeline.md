# Investigation timeline

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="DIAGRAM-investigation-timeline-dark.png">
  <img src="DIAGRAM-investigation-timeline-light.png" alt="The Figure 1 incident as one lane per store on a shared UTC axis: Slack 14:07 first customer report E4, Grafana 14:05 p99 alert E1, AWS 14:02 orders reads throttled E2, Code 13:58 PR 412 deployed E3, the cause. Numbered dashed arrows walk back in time from each finding to the next query.">
</picture>

The README's second figure shows the step a chat session usually skips: relating signals on
one clock and narrowing. Each store gets a lane, every event sits at its UTC time, and each
event carries the evidence ID the report cites. The numbered dashed arrows are the narrowing
described in [Investigation Reasoning](../skills/investigation-reasoning/SKILL.md): a finding in
one store becomes the next question in another, walking backward in time until one cause
survives. The cause is outlined more heavily.

The events continue the illustrative incident of
[Figure 1](DIAGRAM-investigation-overview.md); the times and IDs are not from a real
investigation. A real run may start from any store and may need more rounds.

The layout is pinned with Graphviz `neato` (one minute is 0.55 in), so labels and lanes do not
move between renders. Grey rules separate the lanes rather than running under the events.
Editable [Graphviz source](DIAGRAM-investigation-timeline.dot),
[adaptive SVG](DIAGRAM-investigation-timeline.svg), and explicit
[light](DIAGRAM-investigation-timeline-light.png) /
[dark](DIAGRAM-investigation-timeline-dark.png) images are included.
Regenerate with `bash scripts/render-workflow-diagram.sh` from the repository root.
