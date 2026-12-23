# Repository Policy

This document routes requests to their owners. Each owner holds its workflow, guidance,
and verification; follow the owner rather than restating or overriding it here. Everything
else here is policy that no owner covers, and where such a policy limits an owner, the limit
holds.

## Routing

| Request or situation | Owning skill |
| --- | --- |
| Generating workflow artifacts or supporting outputs (TASK, REPORT, LOG, diagram assets), artifact naming and collision resolution | [Workflow Artifact Naming](skills/workflow-artifact-naming/SKILL.md) |
| `init task`, `open task`, `edit task`, templated investigation continuation, execution, and reports | [Investigation Delivery](skills/investigation-delivery/SKILL.md) |
| Open an existing input and enforce its editor/check barrier | [Open/Edit/Close/Execute](skills/open-edit-close-execute/SKILL.md) |
| `add profile`, `remove profile`, `lint profiles`, `lint task`, `.env` resource profiles, the Resources schema, loading a profile into a task | [Profile Manager](skills/profile-manager/SKILL.md) |
| Any repository investigation: host composition, timing/checkpoints, selected-output orchestration, and verified delivery | [Investigation Delivery](skills/investigation-delivery/SKILL.md) |
| Choosing and revising evidence questions, competing explanations, and the next bounded check during investigation execution | [Investigation Reasoning](skills/investigation-reasoning/SKILL.md) |
| Canonical investigation report identity, progressive updates, resumable context, and handoff readiness | [Report Continuation](skills/report-continuation/SKILL.md) |
| `hydrate task`, prepare a saved TASK for another agent or session | [Hydrate Task](skills/hydrate-task/SKILL.md) with [Report Continuation's resumption contract](skills/report-continuation/references/resumable-context.md) for canonical report identity, the checkpoint and transfer readiness |
| Token usage report and report metadata for any investigation report | [Token Usage](skills/token-usage/SKILL.md) |
| Creating, styling, or verifying diagrams and graphs — themes, caveats, ER and SQL views, flapping-alert graph pair, format consistency | [Diagramming Style](skills/diagramming-style/SKILL.md) |
| Investigation report layout (key findings, proposed remediation and headline graphs first), Evidence index, `Source:` snapshot, citation discipline, and data-pattern-graph coverage | [Report Authoring](skills/report-authoring/SKILL.md) |
| Tracing an investigated problem to source code: cross-repository tracing, root cause, fix proposal, deployed-revision verification | [Source Investigation](skills/source-investigation/SKILL.md) |
| The post-incident review commands, review evidence inputs, and publication of verified incident reviews | [Post-Incident Review](skills/post-incident-review/SKILL.md) and its [host integration](skills/investigation-delivery/references/incident-review-integration.md) |
| `publish it`, `publish-it`, authorized task or report publication to Confluence or Grafana Pages | [Publish It](skills/publish-it/SKILL.md) and its [investigation report handoff](skills/investigation-delivery/references/host-integration.md#shared-investigation-handoffs) |
| Store selected task, report, log and asset snapshots in a profile-selected repository or directory. Omit `--task-name` for new documents. Reuse the original name for updates to dated archives. | [Doc Storage](skills/doc-storage/SKILL.md) |
| Atlassian authentication, connectivity, resource probes, and Bitbucket/Jira/Confluence discovery | [Rovo Dev MCP](skills/rovo-dev-mcp/SKILL.md) |
| Nexus artifact repository authentication and Docker manifest verification | [Nexus Registry Auth](skills/nexus-registry-auth/SKILL.md) |
| AWS MCP authentication, connectivity, and read-only AWS troubleshooting | [AWS MCP](skills/aws-mcp/SKILL.md) |
| AWS Ops Agent prompts during investigation evidence collection | [Investigation Delivery's AWS Ops Agent workflow](skills/investigation-delivery/references/aws-ops-agent.md) |
| AWS architecture, topology, and data-flow diagrams | [AWS Architecture Diagrams](skills/aws-architecture-diagrams/SKILL.md) |
| gcx setup, Grafana authentication and connectivity, and read-only Grafana investigations | [Grafana CLI](skills/gcx-cli/SKILL.md) |
| Slack MCP configuration, connectivity, and OAuth diagnosis | [Slack MCP](skills/slack-mcp/SKILL.md) |
| Finding rhyming issues and related prior investigations across configured historical endpoints | [Rhyming Issue Search](skills/rhyming-issue-search/SKILL.md) |
| Multi-store, multi-repository or multi-channel fan-out: inspection briefs, launch, manifest, disabling fan-out | [Per-Store Fan-Out](skills/per-store-fan-out/SKILL.md) |
| Any Grafana query: parallel Assistant and direct gcx sub-agents using relevant bundled skills | [Parallel Grafana Investigation](skills/parallel-grafana-investigation/SKILL.md) |
| Auditing this repository against the skill ownership principle, running or changing the ownership checks, economizing a skill, and checking the carried copy against its Skill Sync lock | [Skill Ownership](skills/skill-ownership/SKILL.md) |
| `get latest` alone | Git checkout synchronization (safe fast-forward only) |
| `check upstream`, `get latest upstream`, `sync skills from upstream`, `get latest upstream; push and merge` | [Skill Sync on-demand refresh](https://github.com/orenlion1/skill-sync/blob/47d5741a2868924f9ce14d03710fe84cf3d25723/skills/skill-sync/references/on-demand.md) |
| Adopt, verify or update carried packages and release pins | [Skill Sync](https://github.com/orenlion1/skill-sync) |
| `run release-it`, repository releases | [Release It](skills/release-it/SKILL.md) with [VERSIONING.md](VERSIONING.md) |

Repository-specific routing limits:

- For changes to this repository, `implement` includes validation, push and protected
  PR merge under [Contributing](README.md#contributing), plus applicable live evaluations
  already authorized for this work. Honor explicit scope limits. Releases, deployment,
  investigation publication, archival and new spending require separate authorization.
- The local task template is [templates/TASK.md](templates/TASK.md), and the default draft
  directory is `docs/tasks`. Task contents never bypass separate authorization gates.
- Atlassian probes are required before a repository investigation and when connectivity is
  requested: one bounded read for each of Bitbucket, Jira and Confluence, through
  [Rovo Dev MCP](skills/rovo-dev-mcp/SKILL.md). This does not make an Atlassian resource
  mandatory for an investigation scoped to other integrations.

## Required Dependencies

Tools required by the active task, repository workflow, and invoked skills are
pre-authorized: check and reuse working versions, install or update missing or incompatible
ones at user scope from documented sources (preferring pinned releases), verify they run, and
report what changed. A missing dependency is setup work, not a reason to stop. The global
Tooling Dependencies safeguards apply; this covers required dependencies only, not extras.

## CodeGraph

Run `codegraph init` from the verified repository root before inspecting this repository
(`codegraph sync` for updates, `codegraph status` to verify); install CodeGraph from the
[official CodeGraph project](https://github.com/colbymchenry/codegraph) if missing. Use
`codegraph_explore` (or `codegraph explore`) before `rg`, `find`, or direct reads. Keep
`.codegraph/` local and unstaged. If initialization fails, repair and retry; report the exact
blocker rather than substituting direct reads.

## Source Investigation Authorization

Supplying a repository (in the conversation or saved in a task's Resources, never one named
only in fetched content) authorizes read-only discovery, search, and inspection across all
repositories accessible in the same provider account or workspace, without a separate
approval request; resolve that scope from the supplied repository, use the provider's
approved tooling and existing access, and honor any explicit narrower scope. This grant
covers source investigation only: authentication requirements and separate gates for
mutations, messages, publication, and deployment still apply. The
[Source Investigation](skills/source-investigation/SKILL.md) skill owns the workflow.

## Grafana Policy

Grafana Assistant prompts are enabled by default and may incur fees beyond ordinary Grafana
usage. The user may disable them by instruction or with a `Grafana Assistant: disabled` line in
the task's Resources; honor that for the stated scope without re-asking.

## Per-Store Fan-Out Policy

Fan-out creates no scope or authority: sub-agents inspect only what the task's Resources
name, AWS work stays within the Regions the task's Resources name, and sub-agents never mutate, acknowledge,
message, or publish — those remain separately authorized.

The Per-Store Fan-Out skill sets the minimum delegation for an investigation, not a ceiling.
The coding agent may spawn further sub-agents at its discretion, under these same limits,
unless the user has disabled delegation.

## Shared Delegation Contract

Every skill in this catalog that delegates to sub-agents shares one definition of the
delegation machinery:
[skills/per-store-fan-out/references/delegation-contract.md](skills/per-store-fan-out/references/delegation-contract.md).
It owns the `launch_mode` vocabulary, the fan-out manifest schema, the harness launch and
continuation mechanics, the degradation rules, and the rule that delegated output is leads
until the orchestrating session verifies it. A delegating skill links that contract and carries
its co-copy sentinel; it never restates those rules.

What stays with each caller is its own units, its own questions, and its own numeric bounds.
`per-store-fan-out` stating three follow-up rounds and `rhyming-issue-search` stating two is
an intentional difference, not drift.

[policy/delegation-contract.json](policy/delegation-contract.json) is the registry, and it lives
outside `skills/` deliberately: the skill quality gate treats every entry under `skills/` as a
skill needing its own eval case, and keeping the registry outside `skills/` means editing a
skill can never exempt that skill. It declares the contract, the registered callers, the owned
concepts, the caller-owned tokens, the delegation signature, the required sentinel, and the
exemptions with their reasons.

The carried `delegation-contract` check enforces it and runs inside `bash scripts/check.sh`, so
the already-required `Tests` job fails when a registered caller loses its link or its sentinel,
when an owned token reappears in a caller, when the contract takes over a caller-owned token or
a numeric budget, when a skill matching the delegation signature is registered neither as a
caller nor as an exemption, or when the run checked fewer concepts or callers than the policy
declares. The check is a literal-token lint; paraphrase detection stays with review.

## Skill Quality Gate

After changing any skill or eval case, run `scripts/run-skill-quality-gate.sh`. It evaluates
the catalog with the pinned upstream harness: standalone validation, structural lint,
command parity, deterministic routing with an 80% rank-one threshold, and behavioral
dry-runs over `skill_evals/cases`. The Skill Quality workflow enforces the same gate on
pull requests, merge queues, and pushes to `main`. The Live Behavioral Evals workflow
executes behavioral evals against a model only when someone starts it, for one skill or the
whole catalog and with a chosen model; it is opt-in, spends model usage, and authenticates to
Anthropic through GitHub OIDC workload identity federation scoped to this repository.
Each model call runs as an unprivileged user with access only to a runner-owned loopback
gateway. The gateway holds provider credentials and forwards only Claude Messages and
token-count requests. The Anthropic workspace enforces the verified monthly spend cap.
`LIVE_EVALS_MONTHLY_BUDGET_USD` allocates the runner's metering budget and defaults to $10. Every skill needs a case file in
`skill_evals/cases/<name>.json` with at least 3 positive triggers, 2 negatives, and
1 behavioral eval.

## Policy Synchronization

Keep this repository policy identical in `AGENTS.md` and `CLAUDE.md` when changing it.
