# Component-Flow Profile

Part of the [Diagramming Style Guide](diagramming-style.md); its title, caveat, theme,
edge-clearance, and delivery rules apply here.

This profile follows the pattern of the architecture diagrams in Grafana's product
documentation: rounded components, cylinder data stores, labelled path groups, and short flow
labels. It is the default for architecture, component, pipeline, deployment, and data-flow
diagrams: any view whose nodes are running systems and whose edges are what flows between
them, unless [notation selection](notation-selection.md) routes the view to a C4 or sequence
diagram. [Reference provenance](provenance.md#component-flow-profile) lists the diagrams the
pattern was derived from and where this profile departs from them.

Other diagram kinds keep their own conventions: ER and SQL dependency views use the
[report graph profile](graph-profile.md), process and skill diagrams use
[workflow views](workflow-views.md), and measured data uses the graph references. A diagram
that must follow a cloud provider's own architecture conventions belongs to the skill that
owns those conventions.

## When a diagram earns its place

Draw one to clarify an architecture or a flow with several interacting components. Use
prose or a numbered list when the flow is a simple sequence, and never let a diagram replace
text the reader needs. Show only the components relevant to the question; split a view rather
than crowd it. Keep a rendered diagram within 1200 px wide and 900 px tall at delivery size.

## Roles

In this profile a shape and its fill state a role, so they are structure, not decoration.
Use only these roles, give every node exactly one, and never add a shape, fill, or group
that has no entry here.

| Role | Shape | Fill and outline | Mermaid | Graphviz |
| --- | --- | --- | --- | --- |
| Component: a service or process | Rounded rectangle | Canvas fill, accent outline | `id["name"]:::component` | `shape=box, style="rounded,filled"` |
| Entry point: the traffic or client that starts a flow | Pill | Canvas fill, accent outline | `id(["Writes"]):::entry` | Rounded box with `style="rounded"` |
| Data store: object storage, database, cache, queue, or topic | Cylinder | Store fill, light text | `id[("name")]:::store` | `shape=cylinder, style=filled` |
| Supporting or external component: outside the main flow or outside the system | Rounded rectangle | Neutral fill and outline | `id["name"]:::support` | Rounded box with the neutral colours |
| Path component: used only when one view contrasts two paths | Rounded rectangle | Path fill, dark text | `:::ingest` or `:::query` | Rounded box with the path fill |
| Group: a path, deployment unit, or product boundary | Rounded container with a heading | No fill, neutral outline | `subgraph id ["Write path"]` | `subgraph cluster_…` with `style=rounded` |

- Default every component to the outlined style. Use the two path fills only when a single
  view sets a write or ingest path against a read or query path; a component that serves the
  other path keeps that path's fill, which is how a shared component stays recognizable.
- A group must be a real boundary: a named path, one deployable unit, or a product. Name it in
  its heading. Keep groups unfilled in both themes, and show an optional group with a dashed
  outline whose meaning the caption states.
- Graphviz draws a pill and a rounded rectangle alike, so there the entry point's label
  carries its role.

## Flows and labels

- Choose left to right for a pipeline and top to bottom for a stacked request path.
- A solid arrow is the primary request or data flow. A broken arrow (Mermaid `-.->`,
  Graphviz `style=dashed`) is a secondary flow: optional, asynchronous, cached, background, or
  control-plane. State what the broken line means in the caption.
- Label an edge with what flows or the action taken, in a few lowercase words: `samples`,
  `remote_write`, `reads from`. Leave an edge unlabeled when its meaning is obvious from its
  endpoints. Edges stay neutral; the filled nodes and the group show the path.
- Write a component's name as the system writes it (`query-frontend`, `store-gateway`).
  Use sentence case for entry points, groups, and descriptive labels.
- Put a short qualifier, such as a replica count or a protocol, on a second line of the node
  label. Caveats, including "optional", still belong in the caption.
- A point where something is lost, dropped, rejected, or delayed is not a node. Do not add a
  sink such as "Dropped lines" to give the loss somewhere to go. Label the flow that leaves
  the stage where it happens, as in `log lines, dropped on backpressure`, and state where
  the loss occurs and where it does not in the caption.
- Use no logos, brand marks, or product icons. The pattern is the notation, not a brand.

## Palette

| Role | Light / print | Dark |
| --- | --- | --- |
| Canvas and component fill | `#ffffff` | `#0f172a` |
| Label text | `#1f2937` | `#f1f5f9` |
| Edges and group outlines | `#475569` | `#94a3b8` |
| Edge labels | `#0e7490` | `#67e8f9` |
| Component and entry-point outline | `#f05a28` | `#ff8833` |
| Data store fill | `#5c5c70` | `#64748b` |
| Text on a data store | `#fafafa` | `#fafafa` |
| Supporting or external fill | `#e5e7eb` | `#1e293b` |
| Supporting or external outline | `#6b7280` | `#94a3b8` |
| Write or ingest path fill | `#fb9d5a` | `#fb9d5a` |
| Read or query path fill | `#fbc55a` | `#fbc55a` |
| Text on a path fill | `#111827` | `#111827` |

Colour reinforces a role that the shape, the label, or the caption already states. Check each
pairing on its actual fill in both themes, as the guide requires.

## Mermaid

Adapt [component-flow.mmd](../assets/component-flow.mmd). The source assigns role classes and
defines no colours; the palette lives in
[component-flow-theme-light.json](../assets/component-flow-theme-light.json) and
[component-flow-theme-dark.json](../assets/component-flow-theme-dark.json), so one source
renders both themes. Do not add `classDef`, `style`, or `linkStyle` colours to the source.

```sh
DIAGRAM_SKILL='/absolute/path/to/diagramming-style'
mmdc -i "$DIAGRAM_SKILL/assets/component-flow.mmd" -b '#ffffff' -o component-flow-light.svg \
  -c "$DIAGRAM_SKILL/assets/component-flow-theme-light.json"
mmdc -i "$DIAGRAM_SKILL/assets/component-flow.mmd" -b '#0f172a' -o component-flow-dark.svg \
  -c "$DIAGRAM_SKILL/assets/component-flow-theme-dark.json"
```

The theme files were checked with Mermaid CLI 12.0.0. They select the classic look and SVG
text labels, because the role selectors target those elements; another renderer version may
name them differently, so inspect the render. The edge-label offset suits horizontal edges;
adjust it for a top-to-bottom layout. A host that renders inline Mermaid without these files
shows its own theme, so the guide's
[paired-image pattern](diagramming-style.md#markdown-presentation-and-format-consistency)
applies unless the host's theme behavior is verified.

## Graphviz

Adapt [component-flow.dot](../assets/component-flow.dot). Graphviz has no role classes, so
the source is written once in the light palette and
[theme_component_flow.py](../scripts/theme_component_flow.py) derives the dark rendition by
swapping each colour for its counterpart. It rejects any colour outside the palette, so both
themes keep one layout and nothing renders unthemed.

```sh
DIAGRAM_SKILL='/absolute/path/to/diagramming-style'
for theme in light dark; do
  python3 "$DIAGRAM_SKILL/scripts/theme_component_flow.py" \
    "$DIAGRAM_SKILL/assets/component-flow.dot" --theme "$theme" \
    | dot -Tsvg -o "component-flow-$theme.svg"
done
python3 "$DIAGRAM_SKILL/scripts/check_diagram_overlaps.py" \
  component-flow-light.svg component-flow-dark.svg
```

Do not pass the guide's `render_light` and `render_dark` palette flags to a component-flow
source; they would replace its role colours. Give a data store the light text colour as its
outline so the cylinder's rim stays visible on the store fill.

## Verify

The fictional example shows writes entering a write path of two components, which store
blocks in object storage, while a supporting component compacts that storage in the
background. It is not a description of any real system; replace its components and flows
with inspected evidence.

- Every node has one role from the table, and the caption explains the broken line, any
  dashed group, and the path fills when they are used.
- Both themes come from one source through the mechanism above, with identical labels,
  edges, and geometry.
- Read both renders at delivery size: labels clear of outlines and edges, store text legible
  on its fill, group headings clear of incoming arrows, and no renderer-default shadows,
  gradients, or label backplates.
- Each delivered image has alt text that states the flow, not the picture.
