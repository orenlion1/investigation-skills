# Investigation overview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="DIAGRAM-investigation-overview-dark.png">
  <img src="DIAGRAM-investigation-overview-light.png" alt="One checkout-latency incident followed along two paths: by hand in one chat session, where stores are read separately, related from memory and the conclusion is pasted into Slack without evidence; and with Investigation Skills, where a task file drives parallel reads and the AWS branch prompts AWS Ops Agent, the signals line up on one UTC timeline that narrows to pull request 412's per-item reads, and the report labels each claim verified, inferred or proposed with evidence IDs.">
</picture>

The README's opening figure states the problem and the solution through one worked example,
in the style of Skill Sync's *one update, two paths* and Skill Ownership's *life of a fix*:
the same incident is followed down two lanes, and each row shows the same moment on both.
Amber marks the problem path, blue the solution path; the pair stays distinct under common
colour-vision deficiencies. Code blocks show what a person actually sees: the task file's
Resources lines, the shared timeline and the report's labelled claims.

The service, table, pull request, times and evidence IDs are illustrative, not from a real
investigation. Resource field names follow [templates/TASK.md](../templates/TASK.md). A run reads
only the resources its task names, and publishing remains a separate request.

Editable [Graphviz source](DIAGRAM-investigation-overview.dot),
[adaptive SVG](DIAGRAM-investigation-overview.svg), and explicit
[light](DIAGRAM-investigation-overview-light.png) /
[dark](DIAGRAM-investigation-overview-dark.png) images are included. The source is written in
the light palette; the renderer maps every colour to its dark counterpart and fails on an
unmapped one. Paired steps share a fixed minimum height so both lanes stay top-aligned.
Regenerate with `bash scripts/render-workflow-diagram.sh` from the repository root.
