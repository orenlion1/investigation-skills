# Notation Selection

Part of the [Diagramming Style Guide](diagramming-style.md); its title, caveat, theme,
edge-clearance, and delivery rules apply to whichever notation is chosen.

Choose the notation from the takeaway the reader must leave with, not from habit or from the
notation's standing. No notation ranks highest in general: route by the takeaway first, and
score candidates only when the route is unclear or the user asks whether one notation, such
as C4, communicates better.

## Route by the takeaway

Write the takeaway as one sentence before drawing. Then find what a reader would have to
see to believe it.

| The reader must see | Use | Because |
| --- | --- | --- |
| The order of interactions: who calls whom, what comes back, a retry, a timeout, a race, a step that never happens | Sequence diagram | Time runs down the page, so order, repetition, and a missing reply are visible without annotation |
| Which applications and data stores make up one system, what each is responsible for, the technology of each, and how they communicate | [C4 Container](c4-views.md) | Every element states its type, technology, and responsibility, so ownership, a boundary, or a shared store is visible |
| What is inside one application: which part holds a responsibility and what it depends on | [C4 Component](c4-views.md) | It scopes the view to one container and names the responsible part and its dependencies |
| What a system is for and what surrounds it: its users and the systems it depends on | [C4 System Context](c4-views.md) | One system in scope, readable by technical and non-technical readers |
| What moves through a pipeline, stage by stage | [Component-flow profile](component-flow-profile.md) | Short flow labels and role shapes with the least text |
| A process: activities, artifacts, handoffs, decisions | [Workflow views](workflow-views.md) | C4 describes the static structure of software, not a process |
| A data model, or values measured over time | [Report graph profile](graph-profile.md) or the graph references | These are outside what a C4 or a sequence view can express |

Signals in the request or the finding:

- Sequence: "before", "after", "then", "retries", "times out", "waits", "twice", "out of
  order", "in response to", a numbered timeline of calls, or a finding that depends on when
  something happened relative to something else.
- C4 Container: "which service owns", "where does this live", "both write to", "shared",
  "boundary", "crosses", "depends on", "single point", "protocol", or a finding that depends
  on which deployable unit holds a responsibility or a dependency.
- C4 Component: the same structural signals, but about the inside of one named application:
  a module, handler, client, or class group, and what it calls.

Draw one diagram per takeaway, and expect one takeaway per finding. A consequence stated in
the finding, such as "so a repeated request posts a duplicate refund", is not a second
takeaway: when the structural view already shows why it happens, say the consequence in the
caption. Offer a second diagram as optional, and say what it would add, instead of planning
it.

Draw both only when the finding makes two claims that a reader must see separately, one
about structure and one about order, such as two units that write to one table and a
timeout that causes a second call. Then keep each at one job: a C4 Container or Component
view locates the problem, and a sequence diagram shows the interaction that exposes it. Use
the same element names in both, state in each caption what the other one shows, and put the
structural view first. Do not load a C4 view with numbered steps or a sequence diagram with
technology and responsibility notes to avoid drawing the second diagram.

Choose the C4 level by the smallest scope that contains the takeaway. A problem between
deployable units is a Container view. Go to Component only when the takeaway is inside one
container, and show only the components that takeaway needs.

A C4 Dynamic view also shows runtime order, as numbered relationships over a free
arrangement of elements. Use it when the takeaway is the route one request takes through the
structure, signalled by "travels through", "the path of", or "hops", and the reader must keep
seeing which container or component each step belongs to. A Container or Component view does
not show that route: its arrows are standing dependencies, not the steps of one request.
Title it as a Dynamic diagram for the feature, whatever level its elements are at; its
numbers come from the order of the relationship statements. Prefer the sequence diagram when
order, replies, or repetition carry the takeaway.

## Evaluate when the route is unclear

Run the evaluation when two rows of the table fit, when the user asks whether C4 or another
notation ranks higher for a view, or when a notation is being adopted as a default. It
compares drafts of the same content; it does not rank notations in the abstract.

1. State the reader's question and the audience.
2. Pick two to four candidate notations from the table. Mark a candidate ineligible, with
   the reason, when it cannot express the subject at all.
3. Draft each eligible candidate from the same evidence: the same elements, relationships,
   and labels, as far as the notation allows. Render the leading candidates in both themes.
4. Score each draft from 0 (fails) to 3 (fully meets) on every criterion, and write a note
   for each score naming what was observed in the draft or its render: a count, a label, a
   missing element, a check result. A score without an observation is a preference.
5. Rank the totals with the bundled script and record the table with the evidence.

| Criterion | Weight | A score of 3 means |
| --- | ---: | --- |
| `answers_question` | 3 | The notation's own elements answer the reader's question, with no workaround annotation |
| `audience` | 3 | The stated readers can read it without being taught the notation |
| `standalone` | 2 | It is mostly understood without the surrounding narrative: elements say what they are and do, and relationships are labelled |
| `economy` | 2 | It uses the fewest elements, relationships, and words that still answer the question, at one level of abstraction |
| `flow_order` | 2 | The direction and order of the flow are visible where the question depends on them |
| `delivery` | 2 | It renders on the delivery host in both themes from one source, with clear labels, as checked |
| `upkeep` | 1 | The source is text that can be diffed and regenerated with a committed command |

Change a weight only for a reason that comes from the reader's question, set before scoring,
and record the reason; the script requires it.

```sh
python3 scripts/rank_notations.py path/to/evaluation.json
```

[notation-evaluation.json](../assets/notation-evaluation.json) is a fictional example of the
input. The script validates it, adds the weighted totals, shares a rank between ties, lists
ineligible candidates without ranking them, names the candidates within three points of the
lead, and states whether a C4 view ranks highest among those evaluated: `yes` only when
every candidate within that margin is a C4 view, `within margin` when a C4 view and another
notation are both that close, `no`, or `not evaluated`. Notations whose name begins with
`c4-` count as C4. It adds up recorded scores; it does not inspect a diagram.

Read the result this way:

- A lead of fewer than three points is not a finding. Prefer the candidate with fewer
  elements, then the route in the table above.
- The result holds for that question, audience, and delivery host. Do not carry it to another
  view or report it as a general ranking of notations.
- Say which candidates were drafted, which were rendered, and which were ineligible. Keep the
  table and its notes with the report's evidence, and state the choice and its margin in the
  prose beside the diagram, not inside it.

## Sequence diagrams

Adapt [sequence.mmd](../assets/sequence.mmd) with
[sequence-theme-light.json](../assets/sequence-theme-light.json) and
[sequence-theme-dark.json](../assets/sequence-theme-dark.json); the source defines no colours,
so one source renders both themes. The theme files were checked with Mermaid CLI 12.0.0.

```sh
DIAGRAM_SKILL='/absolute/path/to/diagramming-style'
mmdc -i "$DIAGRAM_SKILL/assets/sequence.mmd" -b '#ffffff' -o sequence-light.svg \
  -c "$DIAGRAM_SKILL/assets/sequence-theme-light.json"
mmdc -i "$DIAGRAM_SKILL/assets/sequence.mmd" -b '#0f172a' -o sequence-dark.svg \
  -c "$DIAGRAM_SKILL/assets/sequence-theme-dark.json"
```

- Show one scenario per diagram, with the participants that take part in it, named as in any
  structural view beside it.
- Use a solid arrow for a call, a dashed arrow for a reply, and an open arrowhead for an
  asynchronous message, and say so in the caption. Number the messages when the prose refers
  to a step.
- Label each message with what is sent or what happens, in a few words. Show the interaction
  that carries the takeaway, such as the declined reply and the retry, and leave out
  exchanges that do not bear on it.
- Keep timestamps, durations, and evidence identifiers that establish the order in the
  caption or the evidence index unless the reader needs one on a message to follow the point.

The fictional example shows an order whose first payment authorization is declined and
retried before the notification is sent. It is not a description of any real system.
