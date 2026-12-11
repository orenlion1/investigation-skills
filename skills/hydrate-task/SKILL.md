---
name: hydrate-task
description: "Make a saved TASK resumable after a handoff or cleared conversation. Use when asked to hydrate task or record verified progress, evidence, blockers, and next steps in a saved TASK for another agent."
---

# Hydrate Task

## Overview

Update one existing TASK so another agent can continue from the saved requirements and evidence. Hydration authorizes the handoff edit to that TASK. Resolve separate authority before running work, launching an editor, changing linked artifacts, or publishing.

## When to Use

- The user asks to hydrate a saved TASK or prepare it for another agent.
- A handoff or cleared conversation would otherwise lose verified progress, decisions, or next steps.

## Resolve the task

1. Use the exact path or version the user names. Otherwise use a uniquely verified active TASK from current context or the host's task resolver. If multiple tasks plausibly match or no saved task can be located, ask for its path. Leave task creation to the host workflow.
2. Read the saved TASK and the relevant report, logs, evidence, and receipts it links. Use the host's artifact, report, and continuation rules when supplied. In a standalone installation, follow the saved links and establish that each artifact belongs to the same task. A similarly named file or an older hosted copy does not establish ownership or freshness.
3. Use available conversation context to recover explicit decisions and unfinished work. Identify any decision or result that remains unverified from saved records. Preserve the task identity, requirements, original acceptance criteria, effective settings, required outputs, observation window, and any evidence or accounting cutoff. If a later change was explicitly approved, record its source and how it updates the prior requirement. Keep unrelated content and edits intact.

## Capture the handoff

Update the existing resume section when one is present. Otherwise, add a single `Resume` section that records the applicable items:

- **Start here.** Name the exact task and its canonical report or other checkpoint, with a resolvable link or an explicit location and revision.
- **Progress and decisions.** Describe what the evidence establishes, what remains provisional, and what remains open. Link each key conclusion or correction to the record that supports it. State the freshness and scope of publication or delivery receipts where they matter.
- **Next action.** Give the next useful step, the input it needs, which checks must be run or repeated, the result that would advance the work, and where to save it. Record which work has current authority and which still requires a decision or permission. Prior approvals and saved destinations are context for a later session.
- **Transfer gaps.** Identify missing, stale, temporary, or inaccessible inputs and state exactly which step each gap affects. Give the stable reference or access route when verified, and record any independent work that can still proceed. Leave credentials and secrets in their authorized stores.

Prefer links relative to the TASK for material in the same checkout. For material elsewhere, use a stable link or name the repository or storage location, path, and revision or cutoff. Confirm a reference that works here will be usable by the intended recipient, or disclose the access dependency.

## Common Rationalizations

- **“The hosted copy has the same title.”** Check the task identity and revision against its current local records before relying on it.
- **“The last agent had permission to publish.”** Record the historical receipt and retain the current publication gate.
- **“The rest is obvious from the chat.”** Put the exact next action and the source of its inputs in the saved TASK.

## Red Flags

- A summary replaces the original requirements or changes a selected output without a recorded user decision.
- An incomplete check is labeled complete, or an older receipt is presented as proof of the current revision.
- A handoff points to a temporary directory or inaccessible resource without describing its availability.

## Verification

Reread the saved TASK and its links as if the conversation were gone. Verify that a new agent can identify the exact task and checkpoint, distinguish completed from pending work, check the supporting evidence, and take the next currently authorized step or identify what blocks it. Compare the revised TASK with its prior version to verify the original inputs and unrelated edits survived. Report the saved task path and any remaining dependency that makes the handoff partial.
