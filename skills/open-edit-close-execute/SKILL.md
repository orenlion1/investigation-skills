---
name: open-edit-close-execute
description: "Open a TASK, PROMPT, INTENT, or other input file for editing, wait for the editor to close and supplied checks to pass, then execute its saved requirements within the caller's authorization. Use when asked to `open task`, `open TASK.md`, `edit task`, or `edit TASK.md`, or to run the same workflow on another input file."
metadata:
  version: "0.2.36"
---

# Open/Edit/Close/Execute

## Overview

Use the [canonical editor and execution contract](references/open-edit-close-execute.md) to open
an existing input, wait for editing to finish, and automatically process the saved requirements.
Ordinary `agent-skills` discovery and host skill invocation remain supported; explicit invocation
and all six TASK aliases enter this same contract. Keep automatic discovery enabled.

Take the supplied input path or the unambiguous active input from the caller's context. Clarify a
missing or competing target before opening anything. Every input label uses the same procedure.
The aliases name an operation, not a literal slash-separated path. This skill does not create or
rename the input.

After the editor/check barrier succeeds, continue directly into the caller-authorized processing
of the saved requirements. A caller can supply its own continuation, such as the remaining initialization procedure;
that continuation retains its scope and gates. No Agent Tasks lifecycle, Jira, or sibling skill is
required. Prerequisites exist only when supplied by the caller. Copy this complete runtime folder
so both local references remain available.

## When to Use

- `open task`, `open TASK`, `open TASK.md`, `edit task`, `edit TASK`, or `edit TASK.md` requests.
- Opening any existing TASK, PROMPT, INTENT, or other input for editing before execution.
- A caller-supplied continuation must run automatically after the editor/check barrier.

## Caller integration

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
