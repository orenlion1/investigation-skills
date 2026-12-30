# Choose publication destinations

Use the first applicable source for the whole list. Never combine destinations across
sources or silently replace an invalid selection with a lower-priority one.

1. Follow the user's current page selection, including any limits on audience or scope.
2. Otherwise use the saved TASK's explicit `Publish:` entries in order. Keep a previously
   loaded list even if the workspace defaults have since changed.
3. If no page list was supplied, use Config Manager's effective `PUBLISH`. Its
   `SETTINGS__DEFAULT__PUBLISH` in `.settings` takes precedence over named groups and
   selected profile fallbacks. There is no built-in page destination.

For a host with a Config Manager template declaring `Publish`, use its read-only helper
from the host root. Pass the saved TASK when present. For a report alone, omit `--task`.

```sh
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . destinations --task docs/tasks/TASK.md
```

Without a profile this needs no `.env`. Repeat `--profile NAME` only for explicitly selected
profiles. Read the returned `destinations` array and `source`. An empty list means no
configured target. Surface validation errors before writing. If a host lacks a template
or the field, use only explicit instructions or saved TASK entries. Never source the files
as shell code, infer a profile or expose unrelated settings.

- List the selected destinations and audiences. Confirm any saved or configured list before
  writing unless the user already confirmed it. A setting alone grants no authority.
- A Confluence parent selects a new child. An existing page selects an update. A Grafana
  folder or catalog selects a new Page. A verified Page ID or URL selects an update.
- Report legacy repository or directory entries separately. Continue independently with
  authorized pages. If no page remains, ask for one. Resolve ambiguity before writing.
- `DOCUMENT_STORAGE` selects a separate archive. `RHYMING_ENDPOINTS` and
  `RHYMING_HISTORICAL_WINDOW_DAYS` configure historical search. None supplies a page
  destination, even when a search endpoint points at a Confluence page. Publication never
  starts a search or authorizes an archive transfer.
