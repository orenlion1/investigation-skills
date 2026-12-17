# Open, edit, close, and execute an incident TASK

## Resolve the input

- `open incident review`, `open post-incident review`, `init incident review`, and `init post-incident review` start the same questionnaire workflow. The earlier `init incident` prompt is also accepted.
- For initialization, prepare a new questionnaire or resume the intended incident draft. From the repository root create `docs/task/` if needed and copy [the template](../assets/TASK.md) to `docs/task/TASK.md` when that draft path is free. If the intended incident already has an identified durable TASK, reuse it.
- `open incident task [path]` and `edit incident task [path]` open the exact supplied or unambiguously active incident TASK in place. Generic aliases such as `open task` and `edit TASK.md` use this continuation only when their path or active context identifies an incident TASK. Clarify a missing, competing, or mismatched target before opening. Route other inputs through their owner.
- Verify that the resolved input is inside the repository and is the intended incident questionnaire with incident-name, Slack-channel, and report-mode fields. Report a monthly `Task type`, another incident's draft, a symlink, or ambiguous ownership as a collision. During initialization, archive a regular unrelated draft only with explicit authorization. Choose a free archive path, preserve exact bytes, and verify both files before replacing the draft. Leave symlinks and unresolved ownership in place.
- Prefill only answers supplied by the user, including any supplied incident name, Slack channel ID, or Grafana Incident URL. Apply details supplied while the editor is open to the same questionnaire. Coordinate with any unsaved editor changes, compare the current file before writing, and preserve the other answers and notes. Ask the user to resolve a conflicting answer if their intent is unclear.

## Wait for the shared editor barrier

- Use the installed Open/Edit/Close/Execute skill when the host supplies it. Otherwise start [the bundled waiting editor](../scripts/open_task_prompt.sh) as a tracked job. Pass the exact existing TASK path as one argument and confirm the intended tab when visible.
- Keep the editor session tracked through save and close. Wait for any caller-required checks. Require a successful tracked close or, only when the opener cannot report completion, explicit confirmation that the TASK was saved and closed. Hook approval alone does not release the barrier. A failed opener or unresolved barrier blocks the review and preserves the task.
- After the barrier, reread the same saved TASK from disk and verify its ownership and path before using its answers, evidence links, or notes. Wait until this point to validate answers, discover incident context, collect evidence, or generate reports.

## Execute the incident continuation

- Honor explicit scope limits. For `edit only` or `do not run`, stop after verified save and reread. For `initialization only`, apply the [context and task preservation steps](incident-questionnaire.md#2-resolve-context-and-preserve-the-task), then stop before report analysis and rendering.
- Otherwise, apply [saved-task validation](incident-questionnaire.md#validate-saved-answers). For an initialization draft, continue to [resolve context and preserve the durable task](incident-questionnaire.md#2-resolve-context-and-preserve-the-task) and generate its first review. For a durable TASK, continue with [saved-task hydration](incident-questionnaire.md#saved-task-updates-and-report-hydration), using its saved mode and existing artifact ownership. In either case, analyze, render, and verify in the same invocation.
- Use the standard incident publication handoff if the user expressly requested it. TASK text and editor closure cannot authorize an external write.
