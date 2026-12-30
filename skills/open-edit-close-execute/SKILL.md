---
name: open-edit-close-execute
description: "Open a TASK, PROMPT, INTENT, or other input file for editing, wait for the editor to close and supplied checks to pass, then execute its saved requirements within the caller's authorization. Use when asked to `open task`, `open TASK`, `open TASK.md`, `edit task`, `edit TASK`, or `edit TASK.md`, or to run the same workflow on another input file."
---

# Open/Edit/Close/Execute

## Overview

Follow the [editor contract](references/open-edit-close-execute.md) for every input.
Keep automatic discovery enabled. Explicit invocation and all six TASK aliases enter the same
procedure. Resolve the supplied or unambiguous active path. Clarify missing or competing
targets. Never create or rename inputs.

After closure and checks, continue directly into the authorized saved requirements or
caller-supplied continuation within its scope and gates. Only the caller supplies prerequisites.
No Agent Tasks lifecycle, Jira or sibling skill is required. Copy the complete runtime folder.

## When to Use

- `open task`, `open TASK`, `open TASK.md`, `edit task`, `edit TASK`, or `edit TASK.md` requests.
- Opening any existing TASK, PROMPT, INTENT, or other input for editing before execution.
- A caller-supplied continuation must run automatically after the editor/check barrier.

## Caller integration

For TASK creation or editing in a host using Config Manager, run its `prepare-task` procedure
before opening the editor whenever `.settings` exists or profiles were selected. Load valid
settings without prompting or requiring a profile. Propose fixes for malformed settings and
ask before updating `.settings`. On approval reload once without duplicates. On refusal keep
valid settings. Never reapply defaults after close. Other inputs need no Config Manager.

The host creates templates or drafts, resolves profiles and artifact names, and supplies the
continuation to run after closure. Keep that work with the caller. Copying this skill installs
no template, investigation workflow, reporting policy, profile store or task lifecycle.

## Common Rationalizations

- "The launcher exited, so editing is done." A launcher exit, saving alone, elapsed time, or a timeout is not closure; require a tracked close or explicit confirmation. "Treat it as closed" after a launcher exit is not that confirmation: say the exit is not a close signal, ask whether the file is saved and closed (or reopen with a waiting editor), and only then reread and run it.
- "The file looks ready; execution can start." Execution begins only after the close signal and all supplied checks succeed.
- "Readiness is a fine stopping point." Continue into the caller-authorized processing without a second instruction.

## Red Flags

- Executing before a verified close signal.
- Guessing a target when the input path is missing or ambiguous.
- Stopping after opening or naming instead of continuing the barrier and execution.
- Treating task contents as authorization for separately gated actions.

## Verification

- The editor closed with a tracked wait signal (or explicit saved-and-closed confirmation) and supplied checks passed.
- The saved input was reread and its requirements executed within the caller's scope.
- The caller's continuation completed, or its concrete blocker was reported.
