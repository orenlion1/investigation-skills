---
name: hydrate-task
description: "Make an existing saved TASK resumable after a handoff or cleared conversation. Use when asked to hydrate task or save verified status, next steps, and evidence links in a TASK for another agent."
---

# Hydrate Task

## Overview

Hydrate the existing TASK in place so the next agent can decide what to do from the saved files. Use
[Report Continuation](../report-continuation/SKILL.md) and its
[resumption contract](../report-continuation/references/resumable-context.md) for report identity,
the report checkpoint, and transfer readiness. The TASK is the execution entry point. It links to
the report for the underlying evidence and history.

## When to Use

- Hydrating a saved TASK before handing it to another agent or clearing the conversation.
- Replacing a continuation entry that depends on context the recipient cannot access.

## Recover the saved context

1. Resolve the requested or verified active TASK using [Workflow Artifact Naming](../workflow-artifact-naming/SKILL.md).
   Read its current requirements and resources, its linked canonical report, and the available
   checkpoint, evidence, and verification receipts. Resolve disagreements by checking artifact
   lineage and scope. Ask about a genuine identity conflict before editing.
2. Use available investigation turns to recover explicit decisions and unfinished work. If the
   chat is gone, use the saved sources and state which conclusions or decisions are still
   unverified. Compare local and hosted revisions using the available receipts. Record when a
   retrievable hosted copy predates the verified local changes. Preserve observation windows,
   accounting cutoffs, and effective settings. Reconcile already approved requirement or
   acceptance changes through Report Continuation, keeping original wording and recorded
   outcomes. Route any requested resource or profile changes through
   [Profile Manager](../profile-manager/SKILL.md).

## Write the continuation entry

Update the TASK's existing resume section, or add one if it has none. Keep it short enough to
use as a starting point:

- Link to the current report and checkpoint, supporting evidence, and the exact artifacts the
  next agent will read or update. Use package-relative links or source-derived hosted
  references. Treat a temporary or inaccessible file as a transfer gap unless an approved
  copy exists and has been verified.
- Record the last verified status and its evidence boundary. Distinguish completed work,
  pending work, and blocked work. Point to the report for history and detailed evidence.
- Give the next feasible action, scoped inputs, prerequisites, and what evidence would allow
  the next agent to update the status. Record which checks need revalidation and where to
  save the result. Name missing dependencies and their effect, including work that remains
  feasible without them. Keep credentials and session material out of the entry.

An instruction to hydrate the TASK authorizes its local edit. Route a requested report checkpoint update through
Report Continuation. Follow the existing owner for any active editor barrier. Live
investigation, report regeneration, and publication follow their own workflows when requested
and authorized.

## Common Rationalizations

- “The hosted copy is sufficient.” Check that its verified revision contains the findings the next
  step depends on. Record provenance gaps when the available snapshot is older.

## Red Flags

- A verification dependency exists only in chat, a temporary directory, or an inaccessible account.
- A resume section treats an inferred result or historical approval as current evidence or authority.

## Verification

Reopen the saved TASK and follow its links and section anchors. Using only the saved task,
report, and declared dependencies, determine the scope, last verified status, next action,
and evidence needed to finish it. Check that the scope, settings, and historical evidence
match the source. Report transfer readiness using the resumption contract and name any
concrete gap the next agent will encounter.
