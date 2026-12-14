# How an investigation flows

Source notes for the lifecycle view and the README's skill-routing figure. The authoritative Graphviz sources are:

- [Lifecycle and integrations](DIAGRAM-investigation-workflow.dot)
- [Skill routing](DIAGRAM-investigation-skill-routing.dot)

The README embeds each source's `-light.png` and `-dark.png` renditions through a
theme-aware `picture` element. Regenerate all PNG and SVG renditions, including
adaptive SVGs, with [render-workflow-diagram.sh](../scripts/render-workflow-diagram.sh).
The renderer derives both palettes from the same source and checks overlaps.

The overview follows the left-to-right lifecycle and dashed invocation layout of
`agent-tasks/docs/diagrams/HOW-A-TASK-FLOWS-dark.svg`: oval lifecycle activities,
boxed integrations, shaded groups, and matching theme palettes. Solid arrows
show activity handoffs, including Report → Publish. Publication requires
separate authorization. The investigation activity artifacts are `TASK.md`, the saved task,
findings and evidence, and Markdown/PDF reports, respectively. Dashed arrows
from Investigate show invocation of the AWS, Grafana, Slack, and Atlassian integrations as needed.
The AWS path combines direct AWS MCP reads with the default Ops Agent prompt. An explicit opt-out
skips the prompt. The [AWS Ops Agent workflow](../skills/investigation-delivery/references/aws-ops-agent.md)
defines how the AWS branch or inline execution sends it. Saving
and closing the editor starts the execution continuation after supplied checks
succeed and the saved task is reread. New tasks receive their title-derived
`TASK-{slug}.md` name; existing tasks keep their established names. At least one
actual resource is required; individual resource fields remain optional.

The routing view expands the activities into their skill responsibilities, one
box per phase, in the same amber/blue palette as the README's Figures 1 and 2. Each
phase title carries the editor mode it runs in — Initialize is Open and Edit,
Investigate is Close and Execute — so the routing and lifecycle views describe
the same modes in the same words. Grey arrows are the phase handoffs; the dashed
arrow means invocation; skills listed in one box are peers, and their placement
does not establish ordering. Only the integrations needed by the task are invoked.
Investigate routes through the orchestration
skills: Per-Store Fan-Out delegates a multi-store task to one read-only
sub-agent per store (the default, user-disableable), and Parallel Grafana
Investigation runs Assistant and direct gcx sub-agents for every Grafana query — nested inside the fan-out's Grafana branch when both apply. Those
orchestration skills invoke the resource skills; other single-store tasks
invoke their resource skill directly, a path the drawing folds into the
same box. Edit-only and initialization-only requests limit
the continuation. Execution and reporting retain the user's authorization and
the repository's required gates.

Initialize's skill group also lists Profile Manager, which can fill the task's
Resources section from a saved local profile before the editor opens. It is
optional setup rather than a required step, and loading a profile is neither a
close signal nor an authorization.

Publish is the view's fourth phase, marked *only when asked*. It lists Publish It, Release It and
Rovo Dev MCP, and the single blue arrow is a delivery rather than an invocation: the artifact
lands in a repository or content system so the next lifecycle step can pick it
up. Delivery still requires separate publication authorization.

The workflow is defined by [Open/Edit/Close/Execute](../skills/open-edit-close-execute/SKILL.md), the
[editor contract](../skills/open-edit-close-execute/references/open-edit-close-execute.md),
and the linked skill entrypoints in the [README](../README.md#skills).
