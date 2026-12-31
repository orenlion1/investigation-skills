# Resource profile store and schema contract

The profile store is `.env` at the repository root: local, untracked, owner-only.
Use [split settings](split-settings.md) for workspace defaults and named groups in `.settings`.
This contract covers how it is parsed and written, how the schema is derived from the task
template, and what each command accepts. Rules stated once apply to every field of that kind.
A tested end-to-end run is in [profile-composition-example.md](profile-composition-example.md).

## Store format

Every managed entry is `PROFILE__{PROFILE_NAME}__{FIELD}='value'`.

- `PROFILE_NAME` is the lowercase kebab-case profile name (`example`, `other-team`) in upper
  case with hyphens as underscores, so it never contains the double-underscore separator.
- `FIELD` is a template-derived field key, upper case with single underscores.
- Values are written single-quoted and read as data; never source `.env` as shell code.
- A `PROFILE__` key that does not split into exactly three non-empty parts is an error, not
  a key to ignore: the store fails closed.

Reading and writing:

- Blank lines, `#` comments and assignments outside `PROFILE__` are preserved in place,
  byte-for-byte; their values are never parsed or printed.
- A managed value may be single-quoted, double-quoted, or a bare token without whitespace,
  `#`, quotes or backslashes; anything else is rejected. An `export ` prefix is read, never
  written.
- Writes are atomic (temporary file replaced into place) and leave the store `0600`, tightening
  a looser existing mode; `set`, `remove` and `init` report the mode. `.gitignore` and tasks
  keep the mode they have.
- A store that is a symlink, not a regular file, or over 256 KiB is refused.
- A new profile is appended after a `# profile: {name}` marker. Rewriting keeps its position;
  removing it removes the marker.
- No read command rewrites the store.

## Value rules

A value is non-empty, has no surrounding whitespace, is at most 512 characters, and contains
no control characters or single quotes (the store quotes with them). Rejected before any
write, with errors that never echo the value:

- placeholder-shaped values (`<Parent page>`): a placeholder is not a resource;
- credential-shaped values (AWS access key IDs, Slack tokens, GitHub and Grafana service
  tokens, PEM private key headers, JWTs), with a pointer to the owning credential store. This
  is a guardrail, not a secret scanner; the store is never a safe place for credentials.

Stored values, including manual edits, are validated by every command that reads them,
before it returns resources or changes a task.

## Schema derivation

The schema comes from the template's single `## Resources` section, which ends at the next
level-2 heading. Each `- ` line must match:

```
- {Label}: `<{placeholder}>`[; {Sublabel} `<{placeholder}>`]...
```

- A trailing ` (example: ...)` or ` (examples: ...)` is stripped first, so examples never
  become schema or values.
- The field key is the label without parentheticals, non-alphanumeric runs collapsed to
  underscores, upper-cased: `Repo (Bitbucket/Github)` is `REPO`, `Slack channel` is
  `SLACK_CHANNEL`.
- A `; Sublabel` segment is a dependent field `{PRIMARY}_{SUBLABEL}` (`ALERT`, `ALERT_UID`)
  that cannot be stored or rendered without its primary.
- Errors: duplicate keys, a first segment without exactly one backticked placeholder, no
  resource bullet, and zero or several `## Resources` headings.
- A field the template does not declare is rejected; a custom template without a field never
  acquires it or its default.

Rendering groups bullets in this order: actual account/resource identifiers and destinations,
positive-integer day windows, then enable/disable and theme settings. Template order is stable
within each group; list entries keep their supplied order and dependent fields stay with their
primary bullet. Labels are verbatim and values backticked. An unset primary is omitted.

## Grafana contexts

The template declares independent scalar resource fields `GRAFANA_CONTEXT` and
`GRAFANA_IRM_CONTEXT`, labeled `Grafana context` and `Grafana IRM context`. Both use the
standard value rules and precedence, have no default, and do not inherit from each other.
Set either without `--replace` to preserve omitted fields. Render/load keep separate bullets;
explicit TASK values and command overrides apply independently. Old profiles remain valid.
The IRM field selects the context for every `gcx irm` command; missing IRM context blocks
only IRM operations, never silently falling back to `GRAFANA_CONTEXT` or current-context.

## Commands

All take `--repository-root`, optionally `--env` (default `.env`; must name a file inside the
repository root) and `--template` (default `templates/TASK.md`). Commands print one JSON object; `render` prints Markdown. Writing
commands take `--dry-run`, which reports the same result without writing. Errors print one
sanitized line to standard error and exit `2`.

| Command | Writes | Purpose |
| --- | --- | --- |
| `schema` | no | Derived fields, labels, sublabels, dependencies, types, limits and defaults. |
| `list` | no | Profile names and the store's existence, ignore and tracking status. |
| `show --profile NAME` | no | Stored fields, unknown keys, missing fields and `effective_*` setting values. |
| `render --profile NAME` | no | The rendered `## Resources` section. |
| `destinations [--profile NAME] [--task PATH]` | no | Ordered `destinations` from `PUBLISH` and their `source`, or an empty list and `unset`. |
| `endpoints [--profile NAME] [--task PATH]` | no | Validated historical-search endpoints and effective window in days. |
| `lint` | no | Hand-edited or legacy settings in the store, and in a task with `--task PATH`. |
| `lint --fix` | `.env`, task | Rewrite fixable findings canonically; the rest are left. |
| `ignore` | `.gitignore` | Ensure Git ignores the store, then verify it. |
| `init` | `.env` | Create an empty owner-only store. |
| `setup` | `.gitignore`, `.env`, `.settings` | Create whichever default store is missing, ignored first. `--dry-run` only checks. |
| `set --profile NAME --field FIELD=value` | `.env` | Merge fields; `--replace` discards unmentioned fields; an empty value clears one. |
| `compose --profile A --profile B --into NAME` | `.env` | Persist a combined snapshot; `--replace` replaces an existing target. |
| `remove --profile NAME` | `.env` | Delete one profile's keys and marker. |
| `remove-env` | `.env` | Delete the store; `--force` when it holds unmanaged keys. |
| `prepare-task --task PATH [--profile NAME]` | task, approved repairs only in `.settings` | [Automatic TASK loading](split-settings.md#automatic-task-loading) before opening the editor. |
| `load --profile NAME --task PATH` | task | Load effective Resources; `--replace` permits rewriting a populated section. |

Write guards:

- `set` and `init` refuse unless Git ignores the store; `remove`, `remove-env` and `ignore`
  refuse a store Git tracks.
- `set` validates the merged profile, confirms it renders at least one actual resource, then
  re-reads the store and compares. `remove` re-reads and fails if the profile remains.
- `load` requires an existing non-symlink task with exactly one `## Resources` heading,
  refuses a profile that renders no bullet, keeps already-supplied values unless `--replace`,
  and re-reads the written section. It never closes an editor or starts an investigation;
  loading a finalized task stays subject to the editor contract.
- `remove-env` reports the profiles and unmanaged key names it would delete and confirms the
  file is gone.
- Repeating a command with the same inputs yields the same bytes.

Scope: the helper manages the store and a task's Resources section. It does not authenticate,
query or contact any resource, resolve artifact names, create or rename a task, read or write
process environment variables, or export anything to a child process. Storing a value proves
neither access nor permission, and authorizes nothing.

## Field names and assignments

Wherever a command takes a field assignment (`set`, `load` and `compose` `--field`):

- **Names** match regardless of case, spaces, hyphens and underscores, against the field key
  or its template label: `FAN_OUT`, `fan_out`, `fan out`, `Fan-out` and `fanout` are one
  field. A name matching no field, or more than one, fails before any write.
- **Delimiters.** `FIELD=value` and `field: value` are both accepted; whichever delimiter
  comes first decides, so `REPO=ssh://git@example.com/org/repo.git` and
  `publish: https://example.atlassian.net/wiki/spaces/OPS` parse as written. The colon form
  trims whitespace around the value. An empty value clears the field.
- **Task bullets** match their template label the same way: `- fan out: disabled` is the
  Fan-out setting.

The store and rendered Resources always use the canonical key, label and value.

```sh
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . set --profile team --field 'fan out: disabled'
```

## Precedence

Highest first: the user's current instructions; explicit `--field` overrides; values already
saved in the task; workspace settings; routes; profile fields; built-in defaults. A template placeholder counts as absent.

- `load` keeps every explicit task field, even with `--replace`, and preserves bullets whose
  label is not in the template. `--replace` only permits rewriting a section that already
  holds actual values. Later loads treat saved task values as user configuration: change them
  in the editor or with a newer `--field`. Task values never modify the store.
- Loading replaces recognized bullets, expands list values and adds missing fields, then
  ranks recognized bullets as resources first, day windows second and toggles/themes last.
  Existing relative order within each group is stable; new fields follow existing fields in
  their group. Introductory guidance, comments, blank lines and unknown bullets retain their
  positions among the recognized bullet slots. A section without recognized bullets receives
  the ranked resource list after its existing prose. Ordering does not change value precedence.
- Known scalar duplicates, malformed bullets and invalid values in a task fail before writes.
  Repeated bullets of a list field form one validated list.
- Invalid stored values fail before an override can mask them.
- When preparing an investigation's effective resources, reflect the chosen values in the
  shared resolved input before delegation, honoring all scope and authentication gates.

## List fields

`REPO`, `SLACK_CHANNEL` and `PUBLISH` each hold a scalar or a JSON array of 1–16 unique
non-empty strings, at most 512 characters per entry and 8192 UTF-8 bytes per field, stored as
one string (`PROFILE__APP_ALPHA__REPO='["org/service-a","org/shared-library"]'`). `schema`
exposes the limits.

- Rejected before writes: malformed or empty arrays, duplicates, non-strings, placeholders,
  credentials, controls, backticks, angle brackets, backslashes, and URL user information.
- `set` replaces or clears the whole field; it never appends. `show` keeps the stored format.
  `render` and `load` emit one bullet per entry, in order. Scalars need no migration.
- An explicit `--field` or saved task list replaces an inherited list rather than appending.

| Field | Entry | Specifics |
| --- | --- | --- |
| `REPO` | Repository name or URL | URL queries and fragments are refused. `ssh://git@host/path` and `git@host:owner/repo.git` are accepted. Use explicit GitHub or Bitbucket URLs for mixed providers; a short name needs verified provider context. Resolution belongs to source investigation. |
| `SLACK_CHANNEL` | Channel name or ID | Names, IDs, aliases, workspaces and access are resolved later through Slack MCP. |
| `PUBLISH` | Confluence parent or existing page, or Grafana Pages catalog, folder or existing page | Publish It verifies the page destination and audience. Repository URLs in legacy settings are not page destinations. Use `DOCUMENT_STORAGE` for an archive; a separate Doc Storage request authorizes file transfer. |

## Live selection

For `destinations` and `endpoints`, omit `--profile` to read the default group without opening
`.env`. Add `--task PATH` to apply the saved TASK's explicit Resources above that group.
A task list replaces the entire configured list. A missing requested profile or invalid input
stops resolution. Neither command publishes, queries, writes or grants permission.

Repeat `--profile` in one `show`, `render`, `destinations`, `endpoints` or `load` command to read the
current sources together. Each name must exist and appear once. JSON results identify
a single selection with `profile` and multiple selections with `profiles`, except that
`destinations` reports only the list and its source. Neither store
changes. To save a named snapshot instead, use [compose](#profile-composition).

List fields use the ordered union below. Other fields must agree unless resolved explicitly.
On load, `--field` wins over explicit TASK values, followed by workspace defaults,
pair-specific routes and the profiles. A conflicting field stops the command before writing.

### Route Slack and historical search for a pair

When a destination depends on both profiles, attach only the differing fields to the
application. For example, preview the edit and then repeat without `--dry-run`.

```sh
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . \
  set --profile app-alpha --route-for prod-us --field 'SLACK_CHANNEL=#demo-ops' --dry-run
```

Only `SLACK_CHANNEL` and `RHYMING_ENDPOINTS` support this option. Supply the complete
channel list or validated endpoint array. Each replaces its field for this pair only.
An empty assignment clears that route. For example, the store key
`PROFILE__APP_ALPHA__0SLACK_CHANNEL_FOR_PROD_US` is metadata and never a TASK field.
Remove routes before deleting their environment. Single-profile reads ignore routes.
When both profiles are selected, the application contributes its lists first, in either
argument order. Conflicting route owners or extra profiles with an active route fail.
The same routing rules apply to snapshots. Review `show` and `endpoints` for the pair
before retiring an older combined profile.

## Profile composition

`compose --profile prod-us --profile app-alpha --into prod-us-app-alpha` reads the sources in
order and persists a new named snapshot. It needs at least two unique sources and a distinct
target; names are kebab-case (“Prod US” is a display name). No source is modified and no task
is loaded; run `load` with the combined profile afterward. Composition performs no
authentication or investigation.

- **List fields** merge as a first-seen ordered union with exact-string deduplication, then
  the limits are revalidated. A one-entry result is stored as a scalar.
- **Other fields** must match across sources. A difference fails without a write and names
  only the field. This includes endpoint JSON strings and stored setting defaults, because
  the store cannot tell an implicit default from an explicit value. Align or clear the
  conflicting value, or supply that field with `--field`; composition never picks a winner.
- **`--field` overrides** must be non-empty, unique, schema-declared and valid. They resolve a
  conflict only for that field, replace an inherited list union, and change only the target.
- Missing defaults are filled after merging. Unknown source fields fail. Dependencies are
  validated and the result must hold an actual resource.
- An existing target needs `--replace`, which replaces its whole field set. Unrelated bytes,
  including CRLF line endings, are unchanged; a store-size overflow fails before mutation;
  the write is followed by a read-back of all profiles.
- A snapshot does not track its sources; recompose after changing them. Shell export
  is out of scope. A snapshot can use the resolved values of a linked profile.

## Environment inheritance

```sh
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . set \
  --profile app-alpha --field REPO=alpha \
  --inherit prod-us:AWS_ACCOUNT,AWS_REGION --dry-run
```

Each link selects one standalone source profile and names the schema keys to inherit. The
source must store every selected key. The app profile owns its repository list, so `REPO`
cannot be selected. Select the primary key along with any dependent key the app needs.
`show`, `render`, `endpoints`, `compose` and `load` read the source's current values. An
app's own value replaces the inherited value for the whole field. Explicit TASK values and
command overrides retain their existing precedence. Unselected fields stay outside the link.
`show` reports effective fields and the link as `inherits`.

The link is store metadata (`PROFILE__NAME__0INHERIT`), never a Resources bullet. Setting
`--inherit ''` clears the link. `set --replace` resets the link unless supplied again.
When migrating an existing profile, use `--replace` with the link and the fields the app
still owns, or clear the duplicate fields explicitly. Default persistence skips inherited
keys. Changing or removing a source through the helper must leave dependent profiles valid.

## Settings contract

Template bullets are either **resources** (what to investigate, where to publish) or
**settings** (how a run behaves). Every on/off setting is a toggle under one contract:

| Field | Task bullet | Default | Legacy values | `show` reports | `disabled` means |
| --- | --- | --- | --- | --- | --- |
| `GENERATE_MARKDOWN` | `Generate Markdown` | `disabled` | none | `effective_generate_markdown` | No Markdown report artifact |
| `GENERATE_HTML` | `Generate HTML` | `enabled` | none | `effective_generate_html` | No standalone HTML artifact |
| `GENERATE_PDF` | `Generate PDF` | `disabled` | `T` = `enabled`, `F` = `disabled` | `effective_generate_pdf` | No PDF artifact |
| `GRAFANA_ASSISTANT` | `Grafana Assistant` | `enabled` | none | `effective_grafana_assistant` | No Assistant prompts |
| `HYDRATE_ON_PUBLISH` | `Hydrate on publish` | `enabled` | none | `effective_hydrate_on_publish` | Skip the TASK update before publishing |
| `DOC_STORAGE_ARCHIVE` | `Doc storage archive` | `enabled` | none | `effective_doc_storage_archive` | Skip the archive before publishing |
| `HYDRATE_AND_STORE_ON_PUBLISH` (retired) | `Hydrate and store on publish` | `enabled` | none | `effective_hydrate_and_store_on_publish` | Skip both steps |
| `FAN_OUT` | `Fan-out` | `enabled` | none | `effective_fan_out` | Inline investigation |

- **Values.** `enabled` or `disabled`. Input is case-insensitive and ignores surrounding
  whitespace, legacy values included, and is translated to the setting constant, so the
  stored and rendered value is always lowercase. Any other word or number fails before a
  write.
- **One source.** The helper defines the values once (`ENABLED`, `DISABLED`) and translates
  input in one function; its code and tests use those constants.
- **Schema.** `type: enum`, `enum: [enabled, disabled]`, `default`, `resource: false`, and
  `legacy_values` where they exist.
- **Task form.** A bullet may quote the value or write it bare (`- Generate PDF: disabled`);
  loading renders the quoted form. Duplicate or invalid task settings fail before writes.
- **Persistence.** New or updated non-empty profiles persist a missing default, unless the
  field is cleared with an empty `set` value, which restores the default. A profile without
  the field resolves the default on read.
- **Legacy values** resolve to their canonical value wherever they are read. The next update
  of that profile, any load into a task, and [`lint --fix`](#lint) write the canonical value.
- **Not a resource.** A setting alone never satisfies the actual-resource requirement,
  triggers the supplied-resource overwrite guard, or authorizes an investigation, a query or
  a publication.
- **Composition** treats differing stored settings as a conflict like any other field.

A new on/off setting joins by adding its template bullet and its entry in the helper's
toggle table; it does not define its own values.

```sh
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . set --profile team --field GENERATE_PDF=disabled
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . show --profile team
```

### Replace the retired publish setting

`HYDRATE_AND_STORE_ON_PUBLISH` held one value for two steps. A template that still offers it
works as before. To move a host, replace its template bullet with `Hydrate on publish`,
`Doc storage archive` or both, and do that before editing its settings. A template that offers
the retired setting beside either replacement fails.

After the move, a retired value left in `.settings`, `.env` or a TASK applies to each offered
replacement. An explicit replacement wins. `lint` reports a retired `.env` entry. The next write
to that settings group or profile stores the replacements and drops the retired line.

`DOC_STORAGE_ARCHIVE` decides whether publishing archives files. `DOCUMENT_STORAGE` names where
they go. Neither grants permission for a transfer.

### Report formats

Read the authoritative declared defaults with `python3 -B skills/config-manager/scripts/profile_env.py --repository-root . schema`; its field metadata contains `default`. For a selected profile, `show --profile NAME` returns the `effective_*` settings. Resolve current user instructions and saved task values under this contract's [precedence](#precedence) rules, validating the task separately with the helper when needed. Consumers read these results instead of copying format defaults into their own instructions.

`GENERATE_MARKDOWN`, `GENERATE_PDF` and `GENERATE_HTML` select independent outputs.
Each can be the only enabled format. Defaults select HTML alone, with Markdown and PDF disabled. Disabling Markdown never suppresses HTML or PDF. Resolve settings before dependencies;
only selected formats require renderers and format-specific checks. All outputs retain the same
findings, evidence, graphs and accounting cutoff. The
delivery contract (when supplied by the host)
owns source identity, generation and validation; Publish It (when supplied by the host)
owns publication packaging. Settings do not authorize publication.

### HTML theme

`HTML_THEME` comes from the `HTML theme` template bullet. It is a non-resource theme selection:
`light`, `dark` or `system`, default `light, dark`, with no legacy aliases. Accept a single
theme, comma-separated themes (`HTML theme: light, dark`), or a JSON array
(`HTML_THEME=["light","dark"]`). One to three unique themes are allowed. Input is
case-insensitive, trimmed and stored/rendered as lowercase comma-separated text in selection
order, in one TASK bullet. Empty entries, unknown themes, duplicates (including case variants),
non-string array entries and values over 512 characters fail before writing.
Schema reports `type: enum-or-array`, the legal `enum`, `max_items: 3` and `resource: false`.
Existing scalars remain valid. Composition requires matching stored theme selections, including
order; it never unions themes. An explicit TASK or command selection replaces the inherited
selection whole. `show` reports `effective_html_theme`. Its default, persistence, clearing,
composition, task precedence, bare/quoted task values and lint rules follow the other settings.
A custom template without the bullet gains neither the field nor its default.

For the standalone HTML, `system` follows the browser preference. Fixed `light` or `dark` keeps the canvas
and theme-aware diagram selection in that mode, even when the viewer uses the opposite theme.
Confluence native figures follow Publish It's separate theme procedure.
The setting does not enable HTML generation or authorize publication. Resolve it before
rendering; generate a separate HTML variant and receipt for every selected theme. The host's selected renderer owns the
renderer behavior (when supplied by the host).

### Generate PDF

Select and validate PDF under the report format contract above. Preserve older PDFs as historical
when disabled; never attach one as a current companion.

### Grafana Assistant

Grafana Assistant incurs additional cost. `disabled` means zero prompts, including indirect
prompts from bundled guidance: Grafana work uses only gcx and relevant gcx agent skills.
Profile commands never prompt Assistant or query Grafana.

### Fan-out

`disabled` runs the investigation inline instead of fanning out;
Per-Store Fan-Out (when supplied by the host) owns what that means for a run. The
setting creates no scope or authority.

## Lint

`lint` finds settings that were hand-edited or written before the settings contract, in the
store and in a task's Resources; `--fix` rewrites what has one correct answer. Findings carry
a rule, location, line, field and, where one exists, the canonical spelling, never a stored
value.

| Rule | Where | Meaning | `--fix` |
| --- | --- | --- | --- |
| `legacy-value` | store, task | A pre-contract value such as `T` or `F` | Rewritten to `enabled` or `disabled` |
| `value-spelling` | store, task | A legal value in another spelling (`DISABLED`, a bare task value) | Rewritten to the constant |
| `key-spelling` | store | A key in another case or spelling (`PROFILE__team__fan_out`) | Rewritten |
| `label-spelling` | task | A bullet label in another spelling (`fan out`) | Rewritten to the template label |
| `formatting` | store | A correct entry not written as `KEY='value'` | Rewritten |
| `duplicate` | store, task | A setting repeated with the same value | Extra line removed |
| `conflicting-duplicate` | store, task | A setting repeated with different values | Left for the user |
| `invalid-value` | store, task | An illegal value, such as `off` for a toggle | Left for the user |
| `unknown-field` | store | A key that matches no template field | Left for the user |
| `invalid-key` | store | A managed key that is not `PROFILE__NAME__FIELD` | Left for the user |
| `invalid-resources` | task | The Resources section fails validation as a whole | Left for the user |

- `--profile NAME` limits store findings to one profile; `--task PATH` also lints that task;
  `--fix --dry-run` previews.
- Fixes rewrite only the affected lines. Unrelated store lines, other task sections and
  findings that need a decision stay exactly as written; the store keeps its mode.
- Exit status: `0` nothing unresolved, `1` findings remain, `2` error.

Notices report findings without performing a lint. Offer the corresponding lint when it
was not requested. An existing request to lint or fix that store already authorizes the
safe preview and unambiguous repairs; no exact phrase or second confirmation is needed.
A plan-only request still permits no execution. Invalid task values need a separate user
choice and never block independently authorized store lint. Report rules and fields without
private stored values; a user-supplied invalid literal may be quoted to explain rejection.

- **`lint_notice`** is added to every other command's result (standard error for `render`)
  when the store holds findings. The command still completes and the store is not changed.
- **`task_notice`** is added to a lint run without `--task`: it scans `TASK*.md` in
  `--task-dir` (default `docs/tasks`) read-only and lists each task with findings. A task is
  only ever linted by its own named run.

```sh
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . lint --fix
python3 -B skills/config-manager/scripts/profile_env.py --repository-root . lint --task docs/tasks/TASK.md --fix
```

## Rhyming endpoints

`RHYMING_ENDPOINTS` is optional: one JSON array on one line, 1–16 objects, at most 8192 UTF-8
bytes. Unset means no historical-search endpoints; `[]` is rejected as ambiguous. Each object
has exactly `id`, `kind`, `target` and the conditional key below. JSON keys and IDs are
unique; IDs are lowercase kebab-case; every value keeps the 512-character limit. Unknown keys
or kinds are errors. `schema` exposes type, kinds, limits, required and conditional keys.

| kind | target | Conditional key |
| --- | --- | --- |
| grafana-irm-incidents | Explicit prior-incident service scope or search phrase | context: must match effective Grafana IRM context at execution |
| grafana-investigations | Explicit prior-investigation scope or search phrase | context: configured gcx context |
| grafana-assistant-conversations | Explicit historical conversation scope or phrase | context: configured gcx context |
| grafana-assistant-search | Explicit historical resource scope or search phrase for an Assistant matching request | context: configured gcx context |
| confluence | HTTPS Atlassian Cloud page URL under /wiki/ | None |
| slack | Channel ID beginning C or G, or explicit #channel name | None |
| repository | HTTPS GitHub or Bitbucket owner/repository URL. Bitbucket also accepts a directory URL of the form `/owner/repository/src/ref/directory/`. | provider: github or bitbucket, matching the host |

```json
[{"id":"history","kind":"grafana-investigations","target":"service-a","context":"ops"},{"id":"code","kind":"repository","target":"https://github.com/example/service-a","provider":"github"}]
```

- Set it with a properly shell-quoted JSON value; prefer a structured process argument when
  automating and never interpolate profile values into executable shell text.
- Object values cannot contain credential patterns, placeholders, control characters,
  backticks, single quotes, dollar signs, angle brackets or backslashes. Contexts use
  alphanumerics, dot, underscore and hyphen; Grafana targets also allow spaces, colon and
  slash.
- URLs reject userinfo, ports, IP literals, queries, fragments, encoded controls and path
  traversal. Only the two repository hosts and Atlassian Cloud wiki URLs are supported; other
  hosts need an explicit schema extension, never a silent provider change.
- For a scoped Bitbucket target, the ref is one URL path segment and the directory may be
  nested. Store the complete URL as the target. The historical-search workflow limits reads
  to that directory at the configured ref.
- `endpoints` additionally requires ignored, untracked storage, rejects unknown fields, and
  returns `{ "profile": "NAME", "endpoints": [...], "historical_window_days": 7 }`. No
  authentication, query or delegation occurs there.
- `grafana-irm-incidents` reads existing IRM incidents only. Its target supplies local matching
  terms, not a raw API query. At execution the endpoint context must agree with the effective
  `GRAFANA_IRM_CONTEXT` after TASK/user overrides; missing or conflicting context makes that
  endpoint unavailable. Profile storage validates structure; it never authenticates or asserts
  runtime applicability. Old profiles and endpoint lists stay unchanged.
- `grafana-assistant-search` permits a scoped billable Assistant prompt through
  Rhyming Issue Search (when supplied by the host);
  `grafana-assistant-conversations` reads existing history only. Profile commands never
  launch a prompt. Honor `Grafana Assistant: disabled` during execution.
- Search needs gcx-cli for the Grafana kinds, rovo-dev-mcp for Confluence and Bitbucket,
  slack-mcp for Slack, GitHub tooling for GitHub, and native agent delegation. Profile
  management itself needs only Python and Git; an unavailable integration is handled later
  by the host's explicitly selected historical-search integration.

### Adding rhyming endpoints

When a user asks to add an endpoint to a profile or task, or supplies specific rhyming
endpoints when loading profiles into a task, build the complete list before passing
`--field RHYMING_ENDPOINTS=<json>` to the helper. Read each applicable profile through
`endpoints --profile NAME` and read the task's saved list when present. Preserve the task's
existing order, then append missing entries in the requested profile order and finally the
user's additions. For an addition to a profile, start with that profile's effective list.
When the default group owns the endpoints, update it only for a workspace-wide request.
Read `endpoints` first and write the complete array with `settings-set --group default`.

Keep one copy of each identical endpoint. If two different definitions use the same ID,
surface the conflict before writing. Validate the resulting array with the helper's dry run,
then read back the saved list. Change only the requested task, profile or settings group.
A user instruction to replace, remove, or restrict endpoints changes the list as specified.

## Rhyming historical window

`RHYMING_HISTORICAL_WINDOW_DAYS` is an ASCII positive integer without units, signs, leading
zeroes or whitespace. `schema` reports type `positive-integer-days`, default `7` and
`render_requires: RHYMING_ENDPOINTS`.

- **Persistence.** Keep the shared window in `SETTINGS__DEFAULT__RHYMING_HISTORICAL_WINDOW_DAYS`.
  With a split store, `set` does not inject seven days into `.env`. Existing profile windows
  remain fallbacks. In a legacy mixed store only, `set` writes the missing default when it
  creates a non-empty profile, even before endpoints exist, and when it updates a profile that has endpoints. An explicit value
  wins and is preserved. `--replace` applies the same rule to the new field set. An empty
  assignment clears the key for that command, after which reads use seven days and a later
  endpoint-profile update may persist the default again. Setting `7` persists it. An empty
  replacement or removal never creates a default-only profile.
- **Rendering.** `render` and `load` include it only with validated endpoints, resolving the
  default for profiles that lack it. Alone it is not an actual resource.
- **`endpoints`** returns integer `historical_window_days`, or `null` without endpoints.

## Receiving repository configuration

A copied Config Manager requires the host's own Resources template. Selection order is
explicit `--template`, then `config-manager.json`, then `templates/TASK.md` under the
explicit repository root. No upstream template is bundled or copied.

`config-manager.json` is optional, including after import. The catalog has no unconditional
host-file path for this package because the host selects the template location. During setup,
reuse the host's existing template and run `schema` to verify its Resources fields. With
`templates/TASK.md`, no configuration file is needed. For another location, pass `--template`
or, within authorized host setup, create the configuration below pointing to that actual file.
Preserve an existing configuration; never replace it to make an import pass. If the host has no
Resources template, report that missing input and obtain its intended fields before creating
one. Do not copy the investigation template or invent resources, defaults or publication rules.

```json
{"schema":"config-manager-host/v1","template":"templates/INPUT.md"}
```

This skill was named `profile-manager` before the rename. A repository's existing
`profile-manager.json` with schema `profile-manager-host/v1` still works. To migrate, rename the
file to `config-manager.json` and set the schema above; keeping both files fails.

Relative template paths resolve against the receiving root. Templates selected by a
configuration file or the default must stay within that root, including through parent
directory symlinks. Use an explicit `--template` to select an external file. The template
itself must be a regular file and cannot be a symlink. Malformed, duplicate or unknown
configuration keys fail before any store or task write, even with a command-line override. Adoption and updates never edit this config file.
After setup, run `python3 -B skills/config-manager/scripts/profile_env.py --repository-root . schema`
(with `--template` before `schema` when selected explicitly) and confirm the reported template
and fields. This read-only check creates no profile store and activates no publication workflow.

### Close the setup gap

Skill Sync copies skill folders only. `.env` and `.settings` are private to each checkout, so a
repository that has just received the skills has neither. Never copy them from the source
repository. Once `schema` succeeds, an adoption or setup request covers these steps:

1. **Check.** Run `setup --dry-run`. It writes nothing and reports `missing` stores, `unignored`
   stores, `profile_count` and `ready`. A missing template fails here; resolve it as above.
2. **Close.** Report the gap, then run `setup`. It adds the ignore rules first, then creates each
   missing file with mode `0600` and only comments: example values and management commands. Existing stores keep their bytes, and a
   repeat run changes nothing. A tracked store stops the command before any write.
3. **Confirm.** Repeat `setup --dry-run` and expect `ready: true`. This means the files exist and
   are ignored, not that resources are configured. With `profile_count` 0, ask for the actual
   values and add a profile with `set` before `load`.

`setup` covers only the default paths. For a custom `--env` or `--settings-file`, arrange ignore
coverage and use `init` or `settings-init`. A plan-only request stops after step 1.
