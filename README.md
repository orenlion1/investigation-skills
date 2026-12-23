# Investigation Skills

**Describe a production problem once; your coding agent investigates it across Grafana, AWS,
code, tickets and Slack, and writes a report your team can trust and build on.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/DIAGRAM-investigation-overview-dark.png">
  <img alt="One checkout-latency incident followed along two paths. The example: a latency alert fires at 14:05 UTC; Grafana shows checkout p99 above 2 seconds, AWS shows DynamoDB read throttling on the orders table, the code shows pull request 412 deployed shortly before, and Slack has a customer asking whether checkout is slow. Problem path, by hand in one chat session: 1, each store is opened separately, in different timezones, and the throttling metric is never opened; 2, the signals are related from memory, so the deploy becomes the story and why it hurt is never established; 3, 'Probably PR 412. Rolled back.' is pasted into Slack with no link to evidence; result, the conclusion survives but the reasoning does not, so the later fix cannot be checked against what went wrong. Solution path, with Investigation Skills: 1, a task file names the Grafana context, AWS account and Region, repository and Slack channel, and each store is read in parallel. The AWS branch runs direct AWS MCP reads and prompts AWS Ops Agent; 2, the signals line up on one UTC timeline, 13:58 deploy E3, 14:02 throttling E2, 14:05 alert E1, 14:07 first customer report E4, and the throttling sends the next query to the code, which reads the orders table once per cart item; 3, the report labels each claim verified, inferred or proposed and cites evidence, and is published only when asked; result, the cause and fix point at pinned evidence, the redeploy is checked against E2, and the report is a record the next person extends." src="diagrams/DIAGRAM-investigation-overview-light.png">
</picture>

**Figure 1 — One incident, two ways to investigate it.** Each row shows the same moment on
both paths. Amber, labelled PROBLEM: the stores are read by hand in one chat session. Blue,
labelled SOLUTION: a task file drives the run. The service, times and evidence IDs (`[E1]`…)
are illustrative.
([source](diagrams/DIAGRAM-investigation-overview.dot) ·
[notes](diagrams/DIAGRAM-investigation-overview.md))

## Quick start

**You talk to the agent; the agent runs the tools.** Text shown as `text` below is a request
to your coding agent with this repository open, not a shell command.

**You need** a coding agent that reads [AGENTS.md](AGENTS.md) or [CLAUDE.md](CLAUDE.md), and
access to the systems your task names. The agent installs CodeGraph, Python 3 and each
integration's tooling itself when first needed
([Required Dependencies](AGENTS.md#required-dependencies)). An IDE with the agent in its
terminal works best: the draft opens in a tab beside the session.

1. **Save your resources once** *(optional, and worth it).* A
   [profile](skills/profile-manager/templates/.env.example) names the systems an
   investigation reads, so you never retype them:

   ```text
   add profile prod-us
   add profile app-alpha
   ```

   Here `prod-us` is an environment and `app-alpha` an application; use your own names.
   [Profile Manager](skills/profile-manager/SKILL.md) keeps them in a local, untracked `.env`.

2. **Open a draft.** Say what is wrong and which profiles apply:

   ```text
   open task
   investigate: elevated checkout latency
   load profile: prod-us, app-alpha
   ```

   The agent creates `docs/tasks/TASK.md` from the [template](templates/TASK.md), prefills the
   problem and Resources, and opens it. One profile is enough (`load profile: prod-us`), and
   so is a bare `open task` with nothing prefilled. `init task` starts the same workflow. An
   existing draft is kept, not replaced.

3. **Check four things.** Fill in whatever the profiles did not.

   | Section | What to write |
   | --- | --- |
   | Title | A short name; the task and report files are named from it. |
   | Problem | What is wrong; pasting the alert text or thread is fine. |
   | Acceptance Tests | At least one observable outcome, such as *identify the root cause*. |
   | Resources | At least one real resource: a repository, Slack channel, AWS profile and Region, Grafana context or alert. Loaded profiles fill these in; values you type win. Delete lines that do not apply. |

4. **Save and close the editor tab.** That starts the investigation. Saving without closing
   does not.

5. **Read the report.** The agent writes `docs/reports/REPORT-{slug}.md` and a PDF, and renames
   the task to `docs/tasks/TASK-{slug}.md`.

6. **Publish it** when the team should have it — see [Publish the report](#publish-the-report).

Profiles are read from [`.env`](skills/profile-manager/templates/.env.example), with shared
defaults from [`.settings`](skills/profile-manager/templates/.settings.example), each time a
task opens; no combined profile is saved.

**`.settings` is where you set workflow defaults once** — which report formats to generate,
whether sub-agents fan out, whether Grafana Assistant may be prompted — instead of repeating
them in every task. A line in a task's Resources still overrides a default for that run; see
[Task settings](#task-settings).

For app-specific Slack channels and historical searches, see
[routing by environment](skills/profile-manager/references/profile-store.md#live-selection).
To preview the combined Resources without opening a task, run this in a shell:

```sh
python3 -B skills/profile-manager/scripts/profile_env.py --repository-root . \
  render --profile prod-us --profile app-alpha
```

To revisit an investigation, name its file: `edit task docs/tasks/TASK-example.md`. To stop
before execution, ask for **edit only** (or **initialization only** for a new draft).

Before handing off an existing investigation or clearing its conversation, ask the agent:

```text
hydrate task docs/tasks/TASK-example.md
```

[Hydrate Task](skills/hydrate-task/SKILL.md) adds a continuation section to the saved task
with the evidence to open, decisions to carry forward, and the next steps another agent can verify.
The [report resumption contract](skills/report-continuation/references/resumable-context.md)
governs canonical report selection, the checkpoint, and transfer readiness.

### Example: a flapping alert

*Illustrative, not a recorded finding.* **In:** the alert text as the problem; the Slack
channel, Grafana context, AWS profile and Region, and owning repository as resources; *identify
the root cause*, *propose a resolution* and *say what remains unverified* as acceptance tests.
**Out:** one timeline of alert transitions, metric series, the deploy and the thread; the cause
the evidence supports; a diagram of the path involved; a proposed fix; open questions; and the
run's duration and token cost. A flapping alert is often a symptom — say, a duplicated
collection path double-counting a series. Widening the threshold hides it; the report names it,
and the next person who sees the alert flap starts there.

## Why use it

A root cause is rarely visible in one place. The latency spike is in Grafana, the throttled
resource is in AWS, the deploy that preceded it is in a pull request, and the first customer
symptom is a Slack thread. Reading each store is easy; relating them is the work. Done in a
chat session, the conclusion survives and the reasoning behind it does not.

Investigation Skills keeps both. You describe the problem in one task file; the agent reads
every store you name, puts the signals on one timeline, and leaves a report whose claims link
to evidence.

| Benefit | Because |
| --- | --- |
| **One entry point** | `open task` drafts the task; closing the editor runs it. No per-investigation prompt engineering. |
| **Correlation, not collection** | Metrics, logs, traces, AWS state, code, tickets and conversation share one timeline. |
| **Your existing systems** | AWS, Grafana, Slack, Bitbucket, GitHub, Jira and Confluence, through read-only skills — only those your task names. |
| **No stalls on access** | Each skill owns its sign-in and diagnoses its own failures. |
| **Evidence you can audit** | Inspected source, observed behavior, inference and proposal stay separate, linked to pinned evidence. |
| **Work that compounds** | A published report is a record a teammate extends, not a transcript that expires. |
| **You keep authorization** | A task describes work; it never grants permission to commit, update a ticket, deploy or publish. |

## How it works

You write a short task file. Saving and closing it starts the run:

1. **Gather.** Each store the task names is queried through its own read-only skill, with
   account, context, Region and time window resolved first rather than guessed.
2. **Relate.** Signals line up on one explicit time window and timezone. Human reports count
   as data: a Slack message timestamps the first user-visible symptom.
3. **Narrow.** A finding in one store becomes the next query in another, until one cause
   survives the evidence.
4. **Report.** Verified findings, inferences and open questions stay apart, and every material
   claim links to a pinned evidence index.
5. **Publish** — only when you ask — to a Confluence or Grafana Page the team can read.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/DIAGRAM-investigation-skill-routing-dark.png">
  <img alt="Four lifecycle phases, left to right, each listing the skills that own it. 1, Initialize, in Open and Edit mode: Open/Edit/Close/Execute, Workflow Artifact Naming and Profile Manager. 2, Investigate, in Close and Execute mode: the orchestration skills Investigation Reasoning, Investigation Delivery, Per-Store Fan-Out, Parallel Grafana Investigation and Rhyming Issue Search invoke the read-only resource skills Grafana CLI, AWS MCP, Slack MCP, Rovo Dev MCP and Source Investigation. The AWS investigation path includes the Ops Agent prompt. 3, Report: Report Continuation, Report Authoring, Diagramming Style, AWS Architecture Diagrams, Token Usage and Workflow Artifact Naming. 4, Publish, only when asked: Publish It, Release It and Rovo Dev MCP, which handle page publication and repository releases." src="diagrams/DIAGRAM-investigation-skill-routing-light.png">
</picture>

**Figure 2 — Who does what.** The same run as four phases, each listing the skills that own
it: Initialize is the task file, Investigate covers Gather, Relate and Narrow, then Report and
Publish. Grey arrows are the phase handoffs, the dashed arrow is invocation and the blue arrow
is delivery. Skills in one box are peers, not an order; each is linked under [Skills](#skills).
([source](diagrams/DIAGRAM-investigation-skill-routing.dot) ·
[notes](diagrams/DIAGRAM-investigation-workflow.md))

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/DIAGRAM-investigation-timeline-dark.png">
  <img alt="The Figure 1 incident as one lane per store on a shared UTC axis from 13:55 to 14:10. Slack: 14:07, E4, first customer report. Grafana: 14:05, E1, p99 alert fires. AWS: 14:02, E2, orders reads throttled. Code: 13:58, E3, PR 412 deployed, outlined as the cause, one read per cart item. Dashed arrows walk back in time across the lanes: 1, when did it start, from the Slack report to the alert; 2, what else changed then, from the alert to the throttling; 3, what changed the reads, from the throttling to the deploy." src="diagrams/DIAGRAM-investigation-timeline-light.png">
</picture>

**Figure 3 — Relate and narrow.** The Investigate phase on the Figure 1 incident: one lane per
store on one clock. Each numbered arrow is a finding that sets the next query in another
store, walking back in time until one cause survives.
([source](diagrams/DIAGRAM-investigation-timeline.dot) ·
[notes](diagrams/DIAGRAM-investigation-timeline.md) ·
[lifecycle view](diagrams/DIAGRAM-investigation-workflow.dot))

Four behaviors are on by default when the task includes their resources:

| Behavior | What happens | Details |
| --- | --- | --- |
| Per-store fan-out | Several stores, repositories or channels: one read-only sub-agent inspects each in parallel; the main session alone relates, verifies and reports. | [Skill](skills/per-store-fan-out/SKILL.md) · [diagram](diagrams/DIAGRAM-per-store-fan-out.svg) · [notes](diagrams/DIAGRAM-per-store-fan-out.md) |
| Parallel Grafana queries | Every Grafana query runs through Grafana Assistant and direct `gcx` at once; Assistant conclusions are leads until verified. | [Skill](skills/parallel-grafana-investigation/SKILL.md) · [diagram](diagrams/DIAGRAM-parallel-alert-investigation.svg) · [notes](diagrams/DIAGRAM-parallel-alert-investigation.md) |
| AWS Ops Agent | AWS investigations prompt Ops Agent with the current question alongside direct AWS reads. The AWS branch owns the prompt when fan-out is active. An explicit opt-out skips it. | [Workflow](skills/investigation-delivery/references/aws-ops-agent.md) · [diagram](diagrams/DIAGRAM-per-store-fan-out.svg) |
| Rhyming issue search | With rhyming endpoints configured, one read-only sub-agent per endpoint looks for similar past issues. | [Skill](skills/rhyming-issue-search/SKILL.md) · [diagram](diagrams/DIAGRAM-rhyming-issue-search.svg) · [notes](diagrams/DIAGRAM-rhyming-issue-search.md) |

Sub-agents only read: they never mutate, acknowledge, message or publish. Long runs pause at a
ten-minute soft checkpoint to surface findings and gaps before continuing.

## Configure

### Discover local configuration

[.env.example](skills/profile-manager/templates/.env.example) shows synthetic resource
profiles. [.settings.example](skills/profile-manager/templates/.settings.example) shows
workflow defaults and a synthetic Document Storage URL. All entries are commented out.
Replace sample values before enabling them. Keep both local stores out of Git.

Ask for `show settings` to see effective values and their sources. Use `init settings`
or `init .env with examples` for a new store. After an upgrade, `update settings` and
`update .env examples` append missing comments while preserving existing entries.
See [Profile Manager commands](skills/profile-manager/references/split-settings.md#example-commands)
for CLI options and previews.

### Task settings

Optional lines in the task's Resources section adjust how a run behaves:

| Setting | Default | Effect |
| --- | --- | --- |
| `Publish: <page destination>` | none | Confluence or Grafana Page destination. Repeat for several destinations. See [Publish the report](#publish-the-report). |
| `Document storage: <destination>` | none | GitHub or Bitbucket repository or local directory URI for authorized snapshots. |
| `Hydrate and store on publish: disabled` | enabled | Skip TASK hydration and archive preparation when publishing. Required file links still need verification. |
| `Grafana Assistant: disabled` | enabled | Skips Grafana Assistant prompts, which can incur fees beyond ordinary Grafana usage; direct queries still run. |
| `Fan-out: disabled` | enabled | Investigates in one session instead of parallel sub-agents. Can be saved in a profile. |
| `Generate Markdown: disabled` | disabled | Skips the Markdown report artifact; PDF and HTML remain independent. |
| `Generate PDF: disabled` | disabled | Skips the PDF report artifact. |
| `Generate HTML: enabled` | enabled | Generates a portable HTML report and includes it in authorized publication. |
| `HTML theme: light, dark` | light, dark | Selects one or more `light`, `dark`, or `system` variants for the HTML download canvas and diagrams. |
| `Rhyming endpoints: <JSON>` | none | Past investigations, pages, channels, or repositories to search for similar incidents. |
| `Rhyming historical window days: <n>` | `7` | How far back that search looks. |

Every on/off setting takes `enabled` or `disabled`, in a task or in a profile.
Spelling is forgiving: `fan out: disabled`, `FAN_OUT=DISABLED`, and
`Fan-out: Disabled` all mean the same thing.

If you edit `.env` or a task by hand, or have settings from an earlier version,
the agent will tell you when it finds values in an old or unusual form. To tidy
them up, ask:

```text
lint profiles
lint task docs/tasks/TASK.md
```

It rewrites what has one correct answer and asks you about anything that does
not, such as an illegal value or the same setting given twice with different
values.
Tasks and profiles written with the earlier `Generate PDF: T` or `F` keep
working; they are read as `enabled` and `disabled`.

## What you get

| Path | Purpose |
| --- | --- |
| `docs/tasks/TASK.md` | The draft you edit. |
| `docs/tasks/TASK-{slug}.md` | The finalized task, named from its title. |
| `docs/reports/REPORT-{slug}.md` and `.pdf` | The investigation report. |
| `docs/reports/assets/{slug}/` | Diagrams and other report assets. |
| `logs/` | Investigation logs and supporting evidence. |
| `.env` | Local resource profiles and routing. Keep credentials in their own stores. |
| `.settings` | Optional shared workflow settings. |

All of it is local and ignored by Git, so findings about live systems are never committed
here. Publish It shares the page, and Doc Storage archives the selected files. An existing draft or a filename
collision is left for you to resolve, never overwritten.

## Publish the report

Use [Publish It](skills/publish-it/SKILL.md) to create or update a readable Confluence
or Grafana Page from a saved investigation. The page presents the frozen findings and
links to required files in a verified Doc Storage revision.

Save a Confluence destination in the profile used for your tasks:

```text
edit profile: Prod US, add publish: https://<company>.atlassian.net/wiki/spaces/PRD/pages/4547051801/Investigation
```

When the report is ready, ask:

```text
publish it --task docs/tasks/TASK-example.md
```

Confirm the selected page destinations and audiences before delivery. A Confluence parent
or Grafana folder selects a new page. An existing page URL selects an update. Explicit
destinations override the list on the TASK. A repository in an older `Publish:` entry is a
legacy file-store destination. It cannot select a page.

By default, `publish it` prepares one handoff for all selected pages. It checks the TASK
and store, hydrates the saved TASK, then archives and verifies the selected files through
[Doc Storage](skills/doc-storage/SKILL.md) before writing pages. Authorize the TASK edit
and archive transfer alongside publication or when prompted. Git merges still require
separate authority. If preparation fails, fix the missing input or access and retry.
Identical verified snapshots can be reused.

To skip both steps across the workspace, set this in `.settings`:

```dotenv
SETTINGS__DEFAULT__HYDRATE_AND_STORE_ON_PUBLISH='disabled'
```

Use `Hydrate and store on publish: disabled` in TASK Resources for one investigation.
Page-only delivery still requires verified links for cited files.

Incident, infrastructure and remediation timelines use the same
[vertical timeline style](skills/publish-it/references/timelines.md) in Grafana Pages,
HTML and PDF. Confluence keeps the sequence and evidence links
in native text when the viewer limits styling.

For a saved HTML report, see [HTML-only Confluence publication](skills/publish-it/references/confluence-html-only.md).

## Store working documents in a separate repository

Use [Doc Storage](skills/doc-storage/SKILL.md) to keep selected task and report snapshots
in a repository such as `delivery-docs`. Create or choose a repository you can write to,
then clone it beside this checkout. Substitute your GitHub organization in this example.

```bash
git clone https://github.com/OWNER/delivery-docs.git ../delivery-docs
profile=(python3 -B skills/profile-manager/scripts/profile_env.py --repository-root .)
"${profile[@]}" schema
"${profile[@]}" set --profile delivery-docs \
  --field 'DOCUMENT_STORAGE=https://github.com/OWNER/delivery-docs' --dry-run
"${profile[@]}" set --profile delivery-docs \
  --field 'DOCUMENT_STORAGE=https://github.com/OWNER/delivery-docs'
"${profile[@]}" show --profile delivery-docs
```

Then ask for a transfer using your saved artifact paths:

```text
Use doc-storage with profile delivery-docs to store docs/tasks/TASK-checkout.md
and docs/reports/REPORT-checkout.md with the report's linked assets
under the dated task name 2026-12-14-checkout.
```

Doc Storage opens a PR in `delivery-docs` under
`investigation-skills/2026-12-14-checkout/`. The selected `docs/tasks/`,
`docs/reports/`, logs, and assets retain their paths inside that folder. Other
source repositories use their own names. Reuse the dated task name for updates.
A separate merge instruction authorizes merging that PR.

For Bitbucket Cloud, set `DOCUMENT_STORAGE` to the repository URL or a branch URL such as
`https://bitbucket.org/example-org/observability-config/src/master/`. If Ignition cloned the
destination elsewhere, pass its absolute path with `--checkout`. Doc Storage verifies the
origin and reads back the selected branch over Git.

For a directory store, save a profile with
`DOCUMENT_STORAGE=file:///Volumes/TeamArchive/delivery-docs` and use it with the
same request. The directory must already exist. See the
[storage procedure](skills/doc-storage/references/storage.md) for verification and updates.
The profile selects a destination, and each transfer starts when you ask for it.

## Skills

| Skill | Responsibility |
| --- | --- |
| [Open/Edit/Close/Execute](skills/open-edit-close-execute/SKILL.md) | Open a task in the editor, wait for it to close, then execute it. |
| [Workflow Artifact Naming](skills/workflow-artifact-naming/SKILL.md) | Name and place tasks, reports, logs, and assets. |
| [Profile Manager](skills/profile-manager/SKILL.md) | Maintain local resource profiles and load them into a task. |
| [Per-Store Fan-Out](skills/per-store-fan-out/SKILL.md) | Inspect multiple stores, repositories, or channels in parallel. |
| [Parallel Grafana Investigation](skills/parallel-grafana-investigation/SKILL.md) | Answer Grafana queries with Assistant and direct `gcx` agents, then reconcile. |
| [Rhyming Issue Search](skills/rhyming-issue-search/SKILL.md) | Find related prior issues. |
| [Investigation Reasoning](skills/investigation-reasoning/SKILL.md) | Choose evidence questions, test competing explanations and select the next bounded check. |
| [Source Investigation](skills/source-investigation/SKILL.md) | Trace a problem to source code, root cause, and a proposed fix. |
| [Investigation Delivery](skills/investigation-delivery/SKILL.md) | Shared investigation timing, selected-output orchestration and verified handoff. |
| [Report Continuation](skills/report-continuation/SKILL.md) | Keep one canonical report updated and preserve task context for another user or agent to resume. |
| [Hydrate Task](skills/hydrate-task/SKILL.md) | Prepare a saved TASK for handoff using its verified report, evidence, and remaining work. |
| [Report Authoring](skills/report-authoring/SKILL.md) | Key-findings-first report layout, evidence index, citations, and stated limitations. |
| [Diagramming Style](skills/diagramming-style/SKILL.md) | Readable diagrams in light and dark themes. |
| [AWS Architecture Diagrams](skills/aws-architecture-diagrams/SKILL.md) | AWS architecture and data-flow diagrams. |
| [Token Usage](skills/token-usage/SKILL.md) | Report duration and token totals. |
| [Publish It](skills/publish-it/SKILL.md) | Publish saved task or report content to Confluence or Grafana Pages. |
| [Doc Storage](skills/doc-storage/SKILL.md) | Store selected working-document snapshots in a profile-selected GitHub or Bitbucket repository or directory. |
| [AWS MCP](skills/aws-mcp/SKILL.md) | AWS sign-in and read-only queries. |
| [Grafana CLI](skills/gcx-cli/SKILL.md) | `gcx` setup, sign-in, and read-only queries. |
| [Slack MCP](skills/slack-mcp/SKILL.md) | Slack access and diagnosis. |
| [Rovo Dev MCP](skills/rovo-dev-mcp/SKILL.md) | Bitbucket, Jira, and Confluence access. |
| [Skill Ownership](skills/skill-ownership/SKILL.md) | Audit this repository against the ownership principle, run its checks, and sync the carried copy. |
| [Release It](skills/release-it/SKILL.md) | Release this repository. |

[Figure 2](#how-it-works) shows where each skill sits in the lifecycle.

## Skill philosophy

Each capability is treated like a code module — "skill as code". It has exactly
one owner (its skill), a clear interface (the `description` the router matches),
and its own tests (an eval case in `skill_evals/cases/`). The root
[AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) are a router, not a manual:
they say which request goes to which skill and hold only the policy no skill
covers. So when you need the rule for something, follow the skill link above
rather than a summary here.

CI enforces the model. The [Skill Quality Gate](AGENTS.md#skill-quality-gate)
exercises every skill's structure, routing, and behavior, and drift checks fail
when workflow content accretes in the root files or the README and diagrams fall
out of step ([policy/root-contract.json](policy/root-contract.json)). New
workflow content therefore belongs in a skill with an eval case, never in the
routing files.

The principle and its checks come from the upstream
[skill-ownership](https://github.com/orenlion1/skill-ownership) repository.
This repository carries a versioned copy in
[skills/skill-ownership](skills/skill-ownership/SKILL.md) and records the release it
took in the Skill Sync lock [policy/skill-sync/skill-ownership.json](policy/skill-sync/skill-ownership.json);
the checks fail when the two disagree. Update it with
[Skill Sync](https://github.com/orenlion1/skill-sync)'s `update`; the carried skill's
`references/carrying.md` lists the commands.

## Post-incident reviews

Run `open incident review` in agent chat, enter the Slack channel and incident
details, then save and close the TASK. In full-cross-source mode, add
`Investigation input:` entries for saved investigation TASKs, Markdown or HTML
reports, or Bitbucket file and package URLs. The review reads those artifacts
as evidence and retains their source revision and cutoff.

For investigations, `publish it` uses the verified investigation TASK's
`Publish:` entries or a destination you supply. For a verified incident review
with neither, it reads `PROFILE__POST_INCIDENT_REVIEW__PUBLISH` through Profile
Manager and confirms the resolved list. Configure the two publication destinations
independently in your local profiles. [Review workflow](skills/post-incident-review/README.md) ·
[Publication routing and receiving-repo setup](skills/investigation-delivery/references/incident-review-integration.md)

## Distributable skills

AWS Architecture Diagrams and Post-Incident Review are the native packages in
this repository's [Skill Sync catalog](skill-sync-catalog.json). Import
`aws-architecture-diagrams` or `post-incident-review` from this upstream after
the release containing the package is available.
The access skills (`aws-mcp`, `gcx-cli`, `rovo-dev-mcp` and `slack-mcp`) have moved to
[Workflow Skills](https://github.com/orenlion1/workflow-skills); new imports and updates
for those packages use that upstream. Existing consumers pinned to this catalogue retain
their immutable older release; moving them to Workflow Skills requires a reviewed ownership
migration, since Skill Sync does not change a lock's publisher through `update`. Preserve any
remaining native packages and their existing provenance during that migration.

The seven workflow skills (`hydrate-task`, `open-edit-close-execute`, `profile-manager`,
`publish-it`, `release-it`, `token-usage` and `workflow-artifact-naming`) are maintained in
[Workflow Skills](https://github.com/orenlion1/workflow-skills). Investigation Skills carries
the released packages, including [Nexus Registry Auth](skills/nexus-registry-auth/SKILL.md),
under `skills/` from the release pinned in
`policy/skill-sync/workflow-skills.json`. This repository owns their integration with
investigation templates and execution.

Packages read their host inputs from the receiving repository rather than inventing them:
Profile Manager uses the host's template (`--template`, `profile-manager.json` or
`templates/TASK.md`), and Release It requires the host's release contract and verified remote.
Publish It bundles its reference validation; renderer dependencies apply only to the formats
requested. This repository's templated investigation continuation stays in
[Investigation Delivery's host integration](skills/investigation-delivery/references/host-integration.md);
the independent editor and naming packages accept caller-selected continuations instead.

## Shared workflow skill updates

Use these requests in agent chat from this checkout. The agent follows the
[Skill Sync refresh instructions](https://github.com/orenlion1/skill-sync/blob/47d5741a2868924f9ce14d03710fe84cf3d25723/skills/skill-sync/references/on-demand.md)
with a verified stable release of the Skill Sync CLI.

| Agent request | Result |
| --- | --- |
| `get latest` | Fetch and safely fast-forward the current Git checkout only. |
| `check upstream` | Report available releases and drift across all locked catalogs. Leave files unchanged. |
| `get latest upstream` | Preview, apply and validate compatible updates locally. Leave the changes uncommitted. |
| `get latest upstream; push and merge` | Refresh on a task branch, run the repository checks and deliver through a protected PR. |

`sync skills from upstream` is an alias for the local refresh. Drift or an unverifiable
publisher blocks the refresh before writes. If the selected packages are current, the
agent leaves the locks alone and skips PR creation. None of these requests starts a
release or schedules future updates.

The check covers every catalog in [policy/skill-sync](policy/skill-sync), including
[Workflow Skills](policy/skill-sync/workflow-skills.json) and
[Skill Ownership](policy/skill-sync/skill-ownership.json). Each lock records the selected
packages, released version, source commit, file checksums and declared local adaptations.
Updates preserve those adaptations, host templates and private settings. CI checks file
integrity offline. Use `check upstream` to compare with published releases.

## Contributing

`bash scripts/check.sh` uses the repository's `.venv/bin/python3` when available.
Otherwise it uses `python3` on `PATH`, as CI does. To set up the validation dependencies
from the repository root, create the environment once and install the pinned packages.

```sh
python3.14 -m venv .venv
.venv/bin/python3 -m pip install --require-hashes --only-binary=:all: -r .github/validation-requirements.txt
```

Run the checks from the repository root. The test script needs no manual activation.

```sh
bash scripts/check.sh                    # tests and the carried ownership checks
bash scripts/run-skill-quality-gate.sh   # also required after changing a skill or eval case
bash scripts/render-workflow-diagram.sh  # regenerate diagrams after editing a .dot source
bash scripts/check-disclosure.sh         # public policy locally; CI runs the private scan
```

- [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) are byte-identical; change policy in both.
- Submit only scoped changes through a protected squash pull request. Keep unrelated work
  and private investigation artifacts out of commits. Validate the reviewed diff, run the
  disclosure preflight before pushing, and resolve review feedback and failed checks.
- Verify required checks, approvals, resolved threads and mergeability on the current head.
  Recheck after a head or base change. Merge the reviewed head through branch protection,
  then fetch the default branch and verify the merge and the changed files.
- [SECURITY.md](SECURITY.md) covers what may be committed and the local pre-push hook.
- [VERSION](VERSION) holds the release version. Ask the agent to `run release-it`;
  [VERSIONING.md](VERSIONING.md) holds the contract.
- The opt-in Live Behavioral Evals workflow runs one skill or the whole catalog against a model,
  optionally limited with `case_ids`, for example
  `gh workflow run live-behavioral-evals.yml --ref main -f skill=profile-manager -f case_ids=12`.
  Unknown or duplicate IDs fail before any model call. On protected `main`, the workflow runs
  the quality gate first, then runs the same pinned harness through the metered,
  [isolated runner](SECURITY.md#live-behavioral-evaluations). Check the execution step for
  per-case scores. The local quality gate keeps its separate Docker requirements.

For an implementation request, follow the [repository scope policy](AGENTS.md#routing).
Carry forward live evaluation approval within its original scope. Run the approved cases
after merge on the verified default-branch revision. Check the run SHA and individual
results, and restore any temporarily changed workflow state even on failure. Report local
validation, hosted checks, merge and live results separately, including any blockers.
A dry run verifies the plan only.

## License

[MIT License](LICENSE). External tools retain their own licenses.
