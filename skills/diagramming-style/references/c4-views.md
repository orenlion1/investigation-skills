# C4 Views

Part of the [Diagramming Style Guide](diagramming-style.md); its title, caveat, theme,
edge-clearance, and delivery rules apply here. [Notation selection](notation-selection.md)
decides when a C4 view is the right one. The definitions below follow the
[C4 model](https://c4model.com/); [reference provenance](provenance.md#c4-views-and-notation-selection)
lists the pages they were read from.

## Abstractions and views

C4 describes the static structure of a software system with four abstractions:

- A person uses the software: an actor, role, or persona.
- A software system delivers value to its users. It is the highest level of abstraction.
- A container is an application or a data store, a runtime boundary. It is not a Docker
  container. A data store the team owns is a container even when it is hosted elsewhere.
- A component is a grouping of related functionality behind a well-defined interface, inside
  a container. It is not separately deployable.

| View | Scope | Shows | Readers |
| --- | --- | --- | --- |
| System Context | One software system | The system, its users, and the systems it depends on | Everybody |
| Container | One software system | Its applications and data stores, their technology, and how they communicate | Technical readers |
| Component | One container | Its components, their responsibilities, and their dependencies | Architects and developers |
| System Landscape | An organization or department | The software systems in that scope, with no single system in focus | Everybody |
| Dynamic | One feature or use case | Numbered runtime interactions between elements | Technical readers |
| Deployment | One environment | Instances of systems and containers on deployment nodes | Technical readers |

Use only the views that add value. System Context and Container are enough for most
purposes; draw a Component view only when the takeaway is inside one container, and a Dynamic
view sparingly. A Container view says little about deployment; use a Deployment view per
environment for that. C4 does not cover business processes, data models, or state; use the
notation that does.

## What every C4 view carries

The model prescribes no notation, shapes, or colours. It does ask that a view can be mostly
understood without a narrative, which sets these requirements:

- A title that states the view type and its scope, such as "Container diagram for the Order
  Service". Name the view actually drawn: a Dynamic view of components is titled "Dynamic
diagram for sign-in", not "Component diagram". This is the one place a C4 title departs from
the guide's short titles.
- For every element: its name, its type, and a short description of what it does. Every
  container and component also states its technology.
- Every relationship is a single-direction arrow with a label that states its intent, in more
  than one generic word such as "Uses", and that reads correctly in the arrow's direction. A
  relationship between containers also states its technology or protocol.
- Explain every acronym, colour, shape, border style, and line style in a key. In this guide
  the key is the adjacent caption, in keeping with the rule that explanation stays beside the
  drawing; state there that grey elements are outside the system in scope.
- Keep one level of abstraction in a view, and split a crowded view into several simpler ones
  at that same level.

Element text is the content of a C4 view, so the guide's plain-label preference does not
remove an element's type, description, or technology. The caveat rule still holds: limits,
assumptions, and unverified relationships go in the caption, not into a description.

## Tools

Choose the tool by the delivery contract. All three produce the same view; they differ in
layout control and in how both themes are reached.

| Tool | Source | Layout | Both themes |
| --- | --- | --- | --- |
| Mermaid | Text, `C4Context`, `C4Container`, `C4Component`, `C4Dynamic`, `C4Deployment` | Statement order and shapes per row; relationship labels placed by hand | One source with the bundled theme files |
| Python `diagrams` | Python, `diagrams.c4`, rendered by Graphviz | Automatic | One definition rendered once per palette |
| draw.io | A `.drawio` file edited in the application | Manual | Exported once per theme and checked by eye |

### Mermaid

Adapt [c4-context.mmd](../assets/c4-context.mmd) with
[c4-theme-light.json](../assets/c4-theme-light.json) and
[c4-theme-dark.json](../assets/c4-theme-dark.json):

```sh
DIAGRAM_SKILL='/absolute/path/to/diagramming-style'
mmdc -i "$DIAGRAM_SKILL/assets/c4-context.mmd" -b '#ffffff' -o c4-context-light.svg \
  -c "$DIAGRAM_SKILL/assets/c4-theme-light.json"
mmdc -i "$DIAGRAM_SKILL/assets/c4-context.mmd" -b '#0f172a' -o c4-context-dark.svg \
  -c "$DIAGRAM_SKILL/assets/c4-theme-dark.json"
```

- Elements: `Person`, `System`, `SystemDb`, `SystemQueue`, `Container`, `ContainerDb`,
  `ContainerQueue`, `Component`, `ComponentDb`, `ComponentQueue`, each with an `_Ext` form for
  an element outside the scope. Boundaries: `Enterprise_Boundary`, `System_Boundary`,
  `Container_Boundary`, `Boundary`. Deployment: `Deployment_Node`, `Node`.
- Relationships: `Rel(from, to, "label", "technology")`, with `Rel_U`, `Rel_D`, `Rel_L`,
  `Rel_R`, and `Rel_Back`. Avoid `BiRel`; draw two labelled single-direction relationships.
  In a `C4Dynamic` view the sequence number follows the order of the `Rel` statements.
- Layout is not automatic. Order the statements to place the shapes, and set
  `UpdateLayoutConfig($c4ShapeInRow="2", $c4BoundaryInRow="1")` to control rows. Relationship
  labels are drawn at the midpoint of each line and collide by default; move each with
  `UpdateRelStyle(from, to, $offsetX="…", $offsetY="…")` and render again until every label is
  clear of lines, shapes, and other labels.
- The renderer draws relationship lines, labels, and boundaries in one fixed dark grey that
  disappears on a dark canvas. The bundled theme files recolour them, so keep colour
  arguments out of `UpdateRelStyle` and `UpdateElementStyle`; those would fix one theme into
  the source. Element fills stay the same in both themes.
- Mermaid's C4 renderer has no legend, tags, sprites, or links. Put the key in the caption.

The theme files were checked with Mermaid CLI 12.0.0 and select elements by the renderer's
fixed colours; another version may change them, so read the dark render before delivery. The
bundled overlap checker reads Graphviz output only, so a Mermaid C4 view is checked by eye.

### Python diagrams

Adapt [c4_context.py](../assets/c4_context.py), which renders both themes from one
definition. It needs the `diagrams` package and Graphviz; install the package into a
user-scoped virtual environment.

```sh
DIAGRAM_SKILL='/absolute/path/to/diagramming-style'
python3 "$DIAGRAM_SKILL/assets/c4_context.py" .
python3 "$DIAGRAM_SKILL/scripts/check_diagram_overlaps.py" \
  c4-context-light.svg c4-context-dark.svg
```

- `diagrams.c4` provides `Person`, `System`, `Container`, `Database`, `SystemBoundary`, and
  `Relationship`. `System` and `Person` take `external=True`; `Container` and `Database` take
  `technology`. It has no component, dynamic, or deployment element: pass
  `type="Component"` to `Container` for a Component view, and use another tool for the rest.
- Write a relationship's protocol in its label in square brackets, as in
  `Relationship("Sends notifications using [SMTP]")`.
- The package truncates a description after three lines of 40 characters and wraps a
  relationship label at 24 characters, so keep both short and read the render for a cut-off.
- It draws every relationship dashed and every boundary on a white background. Pass
  `style="solid"` to keep a broken line for secondary flows, and pass the canvas colour as
  `bgcolor` to `SystemBoundary` in each theme.
- Layout is automatic. When a label lands on its own line, raise `ranksep` in `graph_attr`
  and run the overlap checker again.

The example was checked with `diagrams` 0.25.1 and Graphviz 16.1.0.

### draw.io

Enable the shapes through More Shapes, then the C4 library in the Software section; the
library provides Person, Software System, Container, and Component shapes, and relationships
are ordinary connectors. Double-click a shape and enter its details in the fields shown. Style a system outside the scope differently, and say how in the caption.

A `.drawio` file is edited by hand, so nothing regenerates it: keep the file as the committed
source, export each theme from it after every change, compare the two exports for the same
elements and labels, and record that the exports were checked by eye. Prefer Mermaid or
Python when the view must be regenerated by a command or reviewed as a text diff.

## Verify

The fictional examples show a customer placing orders with an order service that requests
payment authorization and sends notifications. They describe no real system; replace their
elements and relationships with inspected evidence.

- The title states the view type and scope, and the view holds one level of abstraction.
- Every element has a name, type, and description, with technology where the view requires
  it; every relationship has one direction and a label that states its intent.
- The caption is the key: it explains the colours, the boundary, and any line style.
- Both themes come from one source or one definition, and both renders were read at delivery
  size for label collisions, truncated descriptions, and contrast on the canvas.
