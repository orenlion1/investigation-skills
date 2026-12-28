# Split profile and workflow settings

Config Manager can read a legacy mixed `.env` or a profile store with explicit links to
named groups in `.settings`. The TASK template still defines the accepted fields. Its
resource and authorization semantics are independent of file placement.

| Store | Fields |
| --- | --- |
| `.env` | Access selectors and investigation targets such as AWS account and Region, Grafana contexts, repositories, Slack channels, alerts and dashboard references |
| `.settings` | Output and execution settings, document storage and publication destinations, rhyming endpoints and their historical window |

Both stores are local, ignored and untracked. The helper reads assignments as data and
writes owner-only files. Use `ignore --settings --dry-run` then `ignore --settings` to
cover the default path before its first write. When using a separate `--env` path, pass
`--settings-file PATH` to select an independent settings file and arrange Git ignore
coverage for that path. Real credentials still belong to their integration's credential store.

`.settings` works without `.env`. `settings-list`, `settings-init`, `settings-update` and
`settings-show` without `--profile` never read the profile store. A consumer that needs one
workspace value, such as Doc Storage, reads it from `settings-show`.

A known setting that the host's template does not offer has no effect there. Commands ignore it,
name it in `unsupported_settings` and keep its line when they write the file, so one file can be
shared by repositories with different templates. `settings-remove` deletes the whole group. An
unknown setting name is still an error.

## Example commands

Use the helper with the receiving repository root and TASK template. Preview writes with
`--dry-run`. Ensure the stores are ignored first. Keep the shipped
[.env.example](../templates/.env.example) and [.settings.example](../templates/.settings.example)
inside the skill. Both contain only comments. Generated examples include only supported
fields from the selected host template.

| User request | Helper command | Behavior |
| --- | --- | --- |
| `set up the missing .env and .settings` | `setup --dry-run`, then `setup` | Report the gap, then ignore and create only the missing files. |
| `show settings` | `settings-show` | Show each supported setting, description, built-in default, effective value and source. Repeat `--profile NAME` for a live selection. Without profiles show workspace defaults. |
| `init settings` | `settings-init` | Create a private, commented `.settings` if missing. |
| `update settings` | `settings-update` | Append missing commented workspace examples to an existing file. |
| `show .env` | `schema`, `list`, then `show --profile NAME` for a requested profile | Show available fields, profile names or the selected profile. Never dump raw files. |
| `init .env with examples` | `init --examples` | Create a private, commented `.env` if missing. Plain `init` still creates an empty store. |
| `update .env examples` | `update-env` | Append missing commented entries for the synthetic EXAMPLE profile. |

An explicit value change uses `settings-set` or `set`. Updates above leave existing
values, examples, comments and unknown lines intact. They never refresh a previous
default in place. Use `settings-show` to check current defaults. A null destination
means none is configured. The historical window applies only with endpoints.

The synthetic Document Storage URL is illustrative. Replace it with an approved store
before uncommenting it. Publication and historical search destinations are omitted
from the starter file. Creating examples never authorizes a transfer, query or publication.

## Apply settings across the workspace

Use the reserved `default` group for fields that should apply to every profile without
profile links. For example, `settings-set --group default --field FAN_OUT=disabled`
writes `SETTINGS__DEFAULT__FAN_OUT='disabled'`. Each field in this group takes precedence
over a saved profile, inherited value, or named group for the same field. TASK values and
command overrides still take precedence. Fields omitted from the workspace group keep their
existing profile behavior. Set shared delivery or historical destinations here only when
every profile should use the same scope.

`show` reports these values with the source `settings:default`. Edits to the group preview
the affected profiles. Profile and compose writes leave these fields in the workspace store,
and migrations skip their shadowed profile entries. Removing a field or the group restores
the normal profile resolution for that field.

## Select and edit a group

Run these commands with the same helper and `--repository-root` as other profile commands:

```text
settings-list
settings-set --group investigation-defaults --field FAN_OUT=disabled [--replace] [--dry-run]
set --profile example --settings investigation-defaults [--field FIELD=value] [--dry-run]
settings-remove --group investigation-defaults [--dry-run]
```

Group assignments use `SETTINGS__INVESTIGATION_DEFAULTS__FAN_OUT='disabled'`.
A profile link uses `PROFILE__EXAMPLE__0SETTINGS='investigation-defaults'`.
No link is inferred from the profile name. `set --settings ''` clears the link.
An empty value in `settings-set` removes that field; use `settings-remove` to delete an
unbound group. Preview group edits to see the affected direct and inherited profiles.
Group changes are validated against those profiles. A composed profile in split mode
owns a separate snapshot group. Update it by composing again.

`schema` reports preferred storage for each field. `show` reports the effective values,
with their sources in split mode. Explicit TASK values and command overrides retain
their precedence. A selected inherited field can come from the parent group's values.
A legacy profile value can coexist with its group's value if they agree. Conflicts and
missing links are errors. Configuration does not grant authorization to query or publish.

## Migrate existing profiles

Run `migrate-settings` to preview field names and group bindings, optionally limiting
the preview with `--profile NAME`. Use `migrate-settings --apply` for the same selection
after review. The migration moves explicit workflow fields, leaves inheritance links in
place, reuses identical groups and checks effective values and TASK Resources before
writing. Unmanaged profile assignments and comments retain their bytes.

Groups are written before the atomic profile-store replacement. If interrupted after
the first write, rerun the preview and apply with the same selection to reuse the
already-written groups. Repeating a completed migration has no effect. Use the split
reader in all consumers before migrating the shared local store.
