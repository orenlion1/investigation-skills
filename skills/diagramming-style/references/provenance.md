# Reference Provenance

Origins of the [Diagramming Style Guide](diagramming-style.md) conventions. Nothing here is
required to use the skill.

The workflow-view concepts were checked against the local `agent-tasks` checkout at
commit `ceda802460c60a619d78960f4df23a63b12ebddd`, with no working changes, on
November 2, 2026:

- [HOW-A-TASK-FLOWS.dot](https://github.com/orenlion1/agent-tasks/blob/ceda802460c60a619d78960f4df23a63b12ebddd/docs/diagrams/HOW-A-TASK-FLOWS.dot)
  separates the main lifecycle from the skills it routes into.
- [TASK-FLOW-DIAGRAM.dot](https://github.com/orenlion1/agent-tasks/blob/ceda802460c60a619d78960f4df23a63b12ebddd/docs/diagrams/TASK-FLOW-DIAGRAM.dot)
  makes activity/artifact handoffs and invocation/output edges explicit, and uses rank,
  weight, ports, and invisible edges to arrange related paths.
- [pull-request-flow-diagram.md](https://github.com/orenlion1/agent-tasks/blob/ceda802460c60a619d78960f4df23a63b12ebddd/docs/diagrams/pull-request-flow-diagram.md)
  separates merge routing from five review dimensions. Its drawn chain does not establish
  that those dimensions must execute sequentially; the [workflow views](workflow-views.md) guidance avoids that inference.
- [render-diagrams.sh](https://github.com/orenlion1/agent-tasks/blob/ceda802460c60a619d78960f4df23a63b12ebddd/docs/diagrams/render-diagrams.sh)
  derives paired theme exports from committed Graphviz sources; the accompanying Markdown
  documents source ownership and regeneration, and uses primary themed images.

The portable examples are adaptations, not copies of that repository's execution contract.
No sibling checkout is required to use them. The remaining provenance describes earlier supplied
references; its screenshot hash is historical, not a digest of the inspected checkout.

The user-supplied Agent Tasks image `TASK-FLOW-DIAGRAM-dark.png` inspired the dark palette,
typography, spacing, and colored action words. The accompanying `TASK-FLOW-DIAGRAM.md` uses
paired images in a primary `picture` element, the model for the guide's Markdown pattern.
The image's SHA-256 is
`5154ef122819f670847451f9e34a82b3ba1ea0067aea7b41fc894e4e48dc8b91`.
The same Agent Tasks diagram set keeps one committed light Graphviz source per diagram and
derives the dark rendition with a committed palette-substitution script (`render-diagrams.sh`),
plus shared per-theme Mermaid configuration files; that practice is the model for the
single-canonical-source derivation guidance.
The reference also contains shapes and filled panels; this adaptation follows the plain-label
rules and is not an exact reproduction. The reference image is not bundled or required
to use this guide.

The supplied one-page document `The Tufte Aesthetic for Grafana Dashboard Design.pdf`
informed the information-hierarchy and context principles. Its SHA-256 is
`256ecbb65a691c83100851ce1331639ff7d8fff00098a3f0786d75f75f92fa90`.
This is an adaptation of the supplied document, not independent verification of Tufte's work
or Grafana standards. Its numbered references 1-6 have no corresponding sources in the
supplied file. Its Singlestat, Bar Gauge, Retro LCD/Basic, exact goal-threshold colors, and
dashboard row-placement recommendations are source-specific guidance, not universal diagram
rules. Its statement about a particular red meeting AA does not establish contrast compliance
for arbitrary backgrounds, text sizes, or themes. The PDF is not required to use this package.

## Component-flow profile

The [component-flow profile](component-flow-profile.md) was derived on December 13, 2026 from
diagrams in Grafana Labs' public documentation repositories, read at these commits:

- Mermaid sources in
  [Alloy](https://github.com/grafana/alloy/tree/79ab8a65e2bd0bd7f0198b07b0b490ebecbe7174/docs/sources)
  (`introduction/telemetry.md`, `introduction/otel_alloy.md`, `configure/proxy.md`),
  [Loki](https://github.com/grafana/loki/tree/5e75c5df94590a76c33a282cc2930fd051741c51/docs/sources)
  (`get-started/architecture.md`, `get-started/deployment-modes.md`, `operations/kafka.md`),
  and [Pyroscope](https://github.com/grafana/pyroscope/tree/f6aca9783f9974920acb20a5207bc665f32fd45f/docs/sources)
  (both architecture references). They supply the rounded components with an orange outline
  (a class the Alloy sources name "Grafana styling"), cylinder stores, labelled path and
  deployment subgraphs, dotted secondary flows, and short lowercase edge labels.
- Drawn SVGs in
  [Mimir](https://github.com/grafana/mimir/tree/8fc552493410f08c3b1692b92fd96ccd0dcb75d2/docs/sources/mimir/get-started/about-grafana-mimir-architecture)
  (`write-path.svg`, `read-path.svg`) and
  [Tempo](https://github.com/grafana/tempo/tree/2f850d1ed8538de93a2db5bf4fe7282dd6b6e5f8/docs/sources/tempo/introduction)
  (`tempo-ai-tooling.svg`). They supply the outlined entry pill, the write and read path
  fills, the slate store with light text, the neutral supporting component, and outlined
  groups with a heading.
- The Writers' Toolkit
  [image and diagram guidelines](https://github.com/grafana/writers-toolkit/blob/ca158634f070772d4c24fcbeddae99f710e5da9f/docs/sources/write/image-guidelines/index.md)
  supply when a diagram is warranted, the 1200 by 900 pixel bound, and required alt text.
  They specify no shapes, colours, fonts, or layout.

Grafana Labs publishes no visual specification for these diagrams, and the observed diagrams
differ from one another, so the profile is a reading of their common pattern, not a Grafana
standard. It departs from them deliberately: one source must render both themes, so roles
are classes or palette colours instead of inline styles; groups are unfilled and edges
neutral, where some sources tint groups or colour edges by path; the dark palette, the
supporting-component colours, and the edge-label accent are this guide's own; and logos and
product icons, which some source diagrams include, are excluded. None of those repositories
is required to use this package.

## C4 views and notation selection

The [C4 views](c4-views.md) reference and the routing in
[notation selection](notation-selection.md) were written on December 13, 2026 from these
pages as published that day:

- The [C4 model](https://c4model.com/) site: its abstractions, diagrams, notation, review
  checklist, and FAQ pages supply the definitions, the scope and readers of each view, the
  recommendation that System Context and Container views suffice for most teams, the
  notation-independence statement, what every element and relationship should state, and
  the statement that the model covers static structure and not business processes, data
  models, or state. Its [tooling](https://c4model.com/tooling) page lists questions for
  choosing a tool and recommends none; its tool table could not be read, so no claim is made
  about which tools it lists.
- [Mermaid C4 syntax](https://mermaid.js.org/syntax/c4.html) supplies the diagram keywords,
  element and relationship statements, the manual layout statement, and the unsupported
  features. The label collisions and the fixed grey that disappears on a dark canvas were
  observed by rendering with Mermaid CLI 12.0.0.
- The draw.io [C4 modelling](https://www.drawio.com/blog/c4-modelling) article supplies the
  shape library steps. It does not cover export; the export guidance is this guide's own.
- The Python diagrams [C4 nodes](https://diagrams.mingrammer.com/docs/nodes/c4) page supplies
  the classes. The truncation, wrapping, dashed-relationship, and white-boundary defaults were
  read from the installed `diagrams` 0.25.1 package.

The routing table, the evaluation criteria, and their weights are this guide's own. They are
a procedure for comparing drafts of one view, not a published or measured ranking of
notations, and no source above claims that C4 communicates better than other notations.
