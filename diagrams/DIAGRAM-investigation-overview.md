# Investigation overview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="DIAGRAM-investigation-overview-dark.png">
  <img src="DIAGRAM-investigation-overview-light.png" alt="Problem: evidence is scattered across Grafana, AWS, code and tickets, and Slack. How it works: describe the task, gather by reading each store, relate signals on one timeline, narrow to a cause, and report. Benefit: a cause and fix pinned to evidence, verified and inferred findings kept apart, and a published report the next person extends.">
</picture>

The README's opening figure answers three questions in order: what problem the repository
solves, how an investigation flows, and what the team keeps afterwards. Boxes are stores or
outcomes, ovals are activities, solid arrows are the main handoffs and dashed arrows are
read-only queries. The stores shown are examples; a run reads only the resources its task
names. Publishing is a separate request and is not drawn here; see
[DIAGRAM-investigation-workflow.md](DIAGRAM-investigation-workflow.md) for the lifecycle.

Editable [Graphviz source](DIAGRAM-investigation-overview.dot),
[adaptive SVG](DIAGRAM-investigation-overview.svg), and explicit
[light](DIAGRAM-investigation-overview-light.png) /
[dark](DIAGRAM-investigation-overview-dark.png) images are included.
Regenerate with `bash scripts/render-workflow-diagram.sh` from the repository root.
