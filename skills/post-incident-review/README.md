# Post-Incident Review

Use [Post-Incident Review](SKILL.md) to turn incident evidence into an editable
Markdown review and a verified PDF. In agent chat, use:

```text
open incident review
```

`open post-incident review`, `init incident review`, and `init post-incident review`
are aliases. In the TASK, enter the incident name, Slack channel, and evidence
links. Save and close it to continue. To edit or rerun an existing review:

```text
edit incident task docs/task/TASK-example-incident.md
run post incident review with docs/task/TASK-example-incident.md
```

A full cross-source review can use saved investigation findings. Add one entry
per input under `## Investigation inputs`:

```markdown
- Investigation input: docs/tasks/TASK-example-investigation.md
- Investigation input: docs/reports/REPORT-example-investigation-dark.html
- Investigation input: <HTTPS Bitbucket file URL for workspace/repository/src/revision/path>
```

See [investigation inputs](references/investigation-inputs.md) for path resolution,
Bitbucket access, provenance, and how findings and figures are reconciled.

The [questionnaire contract](references/incident-questionnaire.md) defines
canonical TASK, Markdown, and PDF locations and refresh behavior. Slack is
required for channel-backed reviews. Cross-source runs use authorized evidence
connectors and a local PDF toolchain. Python 3.10+ is used for saved investigation
input inspection. The bundled Bash editor helper supports a blocking editor.

The [publication handoff](references/publication-handoff.md) operates on verified
saved reports. Receiving repos may supply an editor workflow, authentication,
and a dedicated publication profile. The skill ships through Skill Sync with
its own template, references, and helpers.
