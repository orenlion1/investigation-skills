# Bitbucket access and recovery

## Diagnose the credential before changing the organization

A valid Rovo Dev login and a successful MCP `resources` call do not establish Bitbucket access.
For v2 reads, verify `read:bitbucket:agent-interface` and `read_bitbucket`, then discover and execute
the requested repository operation. Legacy scopes such as `read:repository:bitbucket` do not replace
the v2 grant. The OAuth consent controls which operations the server exposes.
[Atlassian scopes](https://developer.atlassian.com/cloud/rovo-mcp/guides/supported-tools/),
[OAuth authorization](https://developer.atlassian.com/cloud/rovo-mcp/guides/configuring-oauth-2-1/)

Inspect only credential provenance, authentication scheme, scope names, and expiry. In particular,
a Basic header in the matching Rovo MCP configuration can shadow a newly refreshed Keychain token.
Never display tokens, authorization headers, full configuration, environment files, returned
authorization codes, callback URLs, or browser tab titles containing a callback. A client-issued
authorization-start link intended for the user is distinct from those secrets; surface it using
the [handoff below](#authorization-link-handoff). Filter subprocess output before it reaches tool
logs; do not forward raw client output.

`acli rovodev oauth status` and `acli rovodev doctor` diagnose the Rovo Dev client. Its OAuth token
can have legacy Bitbucket scopes while lacking `read:bitbucket:agent-interface`; repeatedly
running `acli rovodev oauth login` does not add the missing MCP grant.

If discovery exposes only `system` operations or `getContentFormatGuide`, check the selected
credential and product scope first. This symptom suggests missing authorization; it does not prove
an absent repository, an unlinked workspace, or an MCP outage. `?tools=all` can check the full
paginated catalog, but it cannot grant missing permissions.

## Establish scoped MCP OAuth

Use the current provider discovered from the v2 endpoint's `WWW-Authenticate` resource metadata.
The public metadata is at
`https://mcp.atlassian.com/.well-known/oauth-protected-resource/v2/mcp`.
Let the OAuth client follow its advertised authorization server and registration endpoints. Do
not reuse a legacy client registration or invent `audience` parameters.

If a native MCP login fails with `invalid_request`, try the documented `mcp-remote` client with
a fresh, dedicated cache. A native-client failure is not proof of an account permission problem.
The following flow was verified with the released npm package `mcp-remote@0.15.1`; reuse a compatible
installed version or the pin, and do not repeatedly install or erase unrelated credential caches.
[Atlassian client setup](https://atlassian.github.io/atlassian-mcp-server/),
[mcp-remote options](https://github.com/punkpeye/mcp-remote)

Set `ROVO_BITBUCKET_OAUTH_CACHE` to a dedicated user-owned directory. Preserve an existing metadata
file if it contains a different requested scope; resolve that choice before replacing it.

```bash
ROVO_BITBUCKET_OAUTH_CACHE="$HOME/.mcp-auth/rovo-bitbucket-v2"
umask 077
mkdir -p "$ROVO_BITBUCKET_OAUTH_CACHE"
```

Create `client-metadata.json` in that directory only if absent, with:

```json
{
  "scope": "read:me read:account offline_access read:bitbucket:agent-interface"
}
```

Then authenticate or refresh through the OAuth client. Reuse a working grant or successful
automatic refresh without prompting. When interactive sign-in is required, keep the client
running and follow the handoff below. Omit `--silent` from this standalone recovery command so
the client can emit its authorization link; capture and filter output before displaying it.

```bash
MCP_REMOTE_CONFIG_DIR="$ROVO_BITBUCKET_OAUTH_CACHE" \
  npx --yes --package=mcp-remote@0.15.1 mcp-remote-client \
  https://mcp.atlassian.com/v2/mcp \
  --transport http-only \
  --static-oauth-client-metadata "@$ROVO_BITBUCKET_OAUTH_CACHE/client-metadata.json" \
  --auth-timeout 300
```

Keep the directory private (`0700`) and credential files private (`0600`). Verify cached scope
and expiry without printing credentials. `mcp-remote` owns refresh; the helper reads the current
cache and does not perform its own OAuth grant. Do not copy a short-lived token into MCP config,
shell history, a managed source file, or a command argument.

Use `--oauth-cache "$ROVO_BITBUCKET_OAUTH_CACHE"` on each bundled-helper command; its
[selection rules](../SKILL.md#quick-start) apply. The credential must include a parseable future
`expires_at`; a file modification time is not evidence of token freshness.

For Jira and Confluence, use the [separate grant contract](../SKILL.md#separate-mcp-grants).
Create a distinct `rovo-jira-confluence-v2` cache and its own metadata; preserve the Bitbucket
cache. For one known Jira issue plus a page search and read, the metadata is:

```json
{
  "scope": "read:me read:account offline_access read:jira:agent-interface read:confluence:agent-interface search:confluence:agent-interface"
}
```

Run the same OAuth client with that cache's metadata path and `MCP_REMOTE_CONFIG_DIR`, then select
it explicitly with `--oauth-cache` and the operation's `--oauth-scope`. Supported scopes are the
Bitbucket read scope and Jira/Confluence read or search scopes listed in the skill. The flag checks
the cached grant; it does not request new consent or expand permissions. Without this flag, cache
validation still requires the Bitbucket read scope.

Resource and tool-catalog probes can succeed with a credential whose product calls return 403.
Check the product call's fixed error category and obtain its own scoped grant when needed. A
legacy-scoped Rovo Dev token and configured Basic token can both lack these v2 grants; switching
between them or repeatedly refreshing CLI login does not establish product authorization.

## Refresh or request consent

For an authorized Jira or Confluence probe, the helper's `No unexpired OAuth credential with …`
diagnostic covers expiry, absence, and lack of the required scope. Treat it as a recovery
signal. Honor status-only and no-login requests before starting recovery.

1. Resolve the scope for each blocked operation from its schema and the [separate-grant
   workflow](../SKILL.md#separate-mcp-grants). Identify the already configured OAuth client and
   cache for those operations. Read only the non-secret `scope` in the selected client metadata.
   Requested scopes in that metadata do not establish which scopes the credential actually has.
2. If the selected client's metadata covers the required scope, run its supported standalone
   [scoped OAuth command](#establish-scoped-mcp-oauth) with the same cache and metadata. Let
   that client refresh the grant before reporting the read as blocked. If one configured grant
   covers both the Jira and Confluence reads, run recovery once with that grant and revalidate
   both products separately.
3. If the client refreshes and the scoped grant passes revalidation, repeat resources, full
   tool discovery, and the original bounded read for each product. Continue without a browser
   prompt. Preserve query scope and report empty results separately from verified object reads.
4. If the owning client requires sign-in or the required scope is confirmed missing, start its
   supported consent flow for the minimum required read scopes within the caller's authority.
   Preserve existing grants and their metadata. Open the exact client-issued authorization link
   immediately and send it to the user through the [handoff](#authorization-link-handoff).
   A transport failure or a generic access denial does not itself establish a need for more
   scopes. Report the specific blocker if the flow cannot start, is declined, or fails.

## Authorization-link handoff

When the selected OAuth client requires user interaction:

1. Use the supported flow for the selected connection and product grant. Honor an explicit
   status-only or no-login request and any applicable prerequisite login barrier. Keep one active
   client and its callback listener running; do not start competing flows to obtain another link.
2. Capture the authorization-start URL emitted by that client and verify it belongs to the
   provider discovered from the official endpoint's metadata. Extract only that intended link
   and sanitized status/error text before forwarding output. Never forward arbitrary URLs from
   logs, returned authorization codes, access/refresh tokens, or callback URLs. Do not derive a
   link from credential caches or browser callback state.
3. Open the link in the user's default browser with the platform's opener — `open "<url>"` on
   macOS, `xdg-open "<url>"` on Linux, `start "" "<url>"` on Windows — quoting the URL exactly
   as issued, and immediately present it as a clickable link in chat, even when opening reports
   success; the printed link is the fallback whenever a browser cannot be opened (headless
   session, missing opener, or a nonzero exit). For example, use **Sign in to Bitbucket MCP** as
   the link label, name the selected connection, and explain that its repository read will resume
   after sign-in. Do not claim the window appeared without evidence or wait silently for timeout.
   Preserve the client-issued URL, including its state and PKCE parameters; do not construct or
   edit it. Keep transient authorization links out of repository files, reports, and saved logs.
4. Let the user complete sign-in and consent; do not collect credentials or callback values in
   chat. Keep the callback process alive while waiting. If it exits, expires, or is cancelled,
   say that the link is no longer usable. Do not reuse it or repeatedly restart a failed flow.
   A warranted retry must use a fresh link from a fresh supported flow.
5. If the client exposes no authorization URL or cannot run here, state that limitation and
   identify its actual Connect/Reconnect control or give its supported local command with the
   resolved connection/cache paths. Do not invent a URL or switch to a manual callback-entry
   mode merely to obtain one. A hosted connector reconnects through its host; local MCP OAuth
   does not renew that hosted grant.

After completion, [revalidate](../SKILL.md#authentication-and-connectivity) the same credential
source and product grant. Diagnose missing scopes and permission failures separately; a generic
403 does not justify repeated sign-in prompts.

## Persist the working client

Add a distinct `atlassian-bitbucket` stdio server using `npx`, the pinned package, the v2 URL,
`--transport http-only`, the metadata file argument, and `--silent`. Set its
`MCP_REMOTE_CONFIG_DIR` environment entry to the absolute cache directory. Store paths and client
options in configuration; leave credentials in the OAuth cache.
The persistent transport may remain silent. If it needs interactive reauthorization, use the
standalone recovery flow above so the user receives its sign-in link.

For Codex, the CLI can add the server after the standalone connection has passed:

```bash
codex mcp add atlassian-bitbucket \
  --env "MCP_REMOTE_CONFIG_DIR=$ROVO_BITBUCKET_OAUTH_CACHE" -- \
  npx --yes mcp-remote@0.15.1 https://mcp.atlassian.com/v2/mcp \
  --transport http-only \
  --static-oauth-client-metadata "@$ROVO_BITBUCKET_OAUTH_CACHE/client-metadata.json" \
  --silent
```

Rovo Dev uses the corresponding `command`, `args`, and `env` entry in `~/.rovodev/mcp.json`.
Check existing names and preserve unrelated settings. When host configuration management owns
an HTTP entry such as `atlassian-native`, preserve it and add a separate runtime server for
stdio rather than repurposing the managed entry. Do not run whole-repository hydration merely
to add a runtime server.

Read back the configuration and test a fresh connection using those exact settings. Verify
resources, discovery, and one requested repository read after reconnecting. Report if the host
must reload its MCP connections before the new server becomes available in its tool list.

## Organization checks after scoped OAuth

If properly scoped OAuth still lacks access, inspect the organization's Atlassian MCP server
permissions under **Connectors → Atlassian MCP server → Permissions** and its Bitbucket read
permission. Check existing workspace linkage and the user's repository access. Do not enable
write permissions for a read task.
[MCP permission controls](https://support.atlassian.com/security-and-access-policies/docs/configure-atlassian-mcp-server-permissions/)

Workspace linking requires the appropriate workspace and organization administrators. It is a
separate ownership change: Atlassian documents that admins cannot currently unlink or transfer
the workspace afterward. Do not choose or link an inferred organization as an auth repair.
[Workspace linkage](https://support.atlassian.com/bitbucket-cloud/kb/linking-your-bitbucket-cloud-workspace-to-an-atlassian-organization/)

## Bitbucket write access and merge recovery

Use this reference when an explicitly authorized push-and-merge workflow cannot
create or merge a PR through the selected MCP connection. Connectivity alone does
not authorize Git changes, PR writes, merge, approval, or branch deletion.

### Diagnose the missing operation

A successful repository read and `access: read-only` do not prove a provider-wide
write limitation. In the observed failure, the selected stdio client explicitly
requested only `read:bitbucket:agent-interface`. PR creation and merge were absent
from both discovery and the full paginated catalog. A separate read/write grant
exposed both operations and reported `access: read-write`.

Inspect the selected client's transport, metadata path, requested scopes and
credential expiry without displaying credential values or full configuration.
Finish catalog pagination and rediscover the exact operation with narrower terms
when needed. The helper's `list-tools` follows cursors; the documented
`https://mcp.atlassian.com/v2/mcp?tools=all` endpoint exposes the flat catalog.

Check the current [Atlassian tool and permission catalog](https://developer.atlassian.com/cloud/rovo-mcp/guides/supported-tools/).
PR creation and merge require `write:bitbucket:agent-interface` and the
`write_bitbucket` permission group, in addition to repository access. A missing
write scope is different from a denied operation or an organization permission
restriction. Do not invent an operation schema, broaden organization permissions,
or repeatedly refresh the read-only grant to obtain writes.

### Recover without replacing working grants

When the selected grant is deliberately read-only, explain the missing scope and
obtain approval for a separate Bitbucket write grant before changing credential
sources. Preserve the existing read and Jira/Confluence caches and client settings.
Use a separate user-owned cache such as `$HOME/.mcp-auth/rovo-bitbucket-write-v2`.
Create its `client-metadata.json` only when absent; preserve conflicting metadata
for resolution. The metadata for this workflow is:

```json
{
  "scope": "read:me read:account offline_access read:bitbucket:agent-interface write:bitbucket:agent-interface"
}
```

Run the [scoped OAuth flow and authorization-link handoff](bitbucket-access.md#establish-scoped-mcp-oauth)
with this cache and metadata path. Its `MCP_REMOTE_CONFIG_DIR` must point to this
same directory. Keep cache directories `0700` and credential files `0600`.
Reuse a compatible installed OAuth client or the documented pin. Capture and
filter client output before it reaches logs; emit only the provider-validated,
client-issued authorization-start URL and sanitized status. Open that exact URL
and immediately show it to the user while keeping the callback listener alive.
Do not wait silently, print callback URLs/tokens, or infer completion from an
opener's success or the client's exit status.

After consent, use this same cache explicitly for all helper calls. The helper's
default scope check requires the read scope, which is included in this combined
grant; that check alone does not prove write access. Repeat resources, the full
catalog, discovery and a bounded repository/branch read. Require observed
read/write access and the discovered create/merge schemas before writes.
A local grant does not repair or reload a different hosted connection. Use the
helper against the verified cache during the current workflow; if persisting a
client, use a distinct name and aligned cache/metadata paths, preserve existing
entries, and report any host reload needed.

If writes remain absent, report whether consent, scope, an organization permission,
repository authorization or client reload is unresolved. A generic 403 does not
identify which. Stop dependent writes and obtain approval before another access
method. In the observed failed detour, browser attachment required a desktop app
update and an HTTPS credential lookup timed out; neither repaired MCP access.
Do not start those detours before diagnosis and applicable scoped recovery.

### Persist and select `atlassian-bitbucket-write`

The separate Codex client for authorized Bitbucket writes is
`atlassian-bitbucket-write`. It uses the same official v2 endpoint as the read
client, with its own cache and metadata:

| Setting | Value |
| --- | --- |
| Read client to preserve | `atlassian-bitbucket` |
| Write client | `atlassian-bitbucket-write` |
| `MCP_REMOTE_CONFIG_DIR` | `$HOME/.mcp-auth/rovo-bitbucket-write-v2` |
| Metadata file | `$HOME/.mcp-auth/rovo-bitbucket-write-v2/client-metadata.json` |
| Product scopes | `read:bitbucket:agent-interface write:bitbucket:agent-interface` |

For a future authorized PR or merge, inspect this client's safe configuration and
try its resources/catalog/object probes before starting another consent flow.
Reuse a working grant or automatic refresh; do not request consent again merely
because a new merge was requested. Continue using `atlassian-bitbucket` for
read-only tasks. The write client's existence does not authorize any mutation.

After the separate grant passes revalidation, persist it only if this client name
is absent. If present, verify its endpoint, metadata path and cache alignment;
preserve a conflicting entry and resolve it rather than overwrite it.

```bash
ROVO_BITBUCKET_WRITE_OAUTH_CACHE="$HOME/.mcp-auth/rovo-bitbucket-write-v2"
codex mcp add atlassian-bitbucket-write \
  --env "MCP_REMOTE_CONFIG_DIR=$ROVO_BITBUCKET_WRITE_OAUTH_CACHE" -- \
  npx --yes mcp-remote@0.15.1 https://mcp.atlassian.com/v2/mcp \
  --transport http-only \
  --static-oauth-client-metadata "@$ROVO_BITBUCKET_WRITE_OAUTH_CACHE/client-metadata.json" \
  --silent
```

Read back only safe configuration fields and verify the original read client and
unrelated servers are unchanged. Store no tokens in the client entry. Test a fresh
connection using those exact settings. The current host may need to reload MCP
connections before exposing `atlassian-bitbucket-write` tools; do not confuse the
still-loaded read client with the new client. While reload is pending, the bundled
helper can use the explicitly selected, verified write cache for resources,
`list-tools`, `discover` and discovered `call-tool` operations:

```bash
node skills/rovo-dev-mcp/scripts/rovo-bitbucket-mcp.mjs resources \
  --oauth-cache "$ROVO_BITBUCKET_WRITE_OAUTH_CACHE"
node skills/rovo-dev-mcp/scripts/rovo-bitbucket-mcp.mjs list-tools \
  --oauth-cache "$ROVO_BITBUCKET_WRITE_OAUTH_CACHE" \
  --url 'https://mcp.atlassian.com/v2/mcp?tools=all'
```

Use the installed helper path if this skill is located elsewhere. This is the
same explicitly approved MCP grant and endpoint, not a browser/REST credential
fallback. Never send write operations through a client merely because its name
contains `write`; prove its current capabilities and repository access first.

### Create and merge through the verified grant

Use the owning delivery workflow's reviewed branch and validation results. Read
back the source branch and destination; check for an existing matching PR to avoid
duplicates. Discover the live schemas and use the matching execution risk tier.
For the observed catalog, `createBitbucketRepoPullRequest` used `executeWrite` and
`mergeBitbucketRepoPullRequest` used `executeDestructive`. Keep `cloudId` at the top
level, and workspace, repository and operation parameters in `inputs`.
The bundled `call-tool` transport refuses both without `--allow-write`; add it only for
the confirmed operation. It accepts structured JSON arguments; construct them
with an argument array rather than shell interpolation, especially for PR prose.

Read back the created PR and confirm its exact source and destination. Query
`getBitbucketRepoPullRequestMergeability`, comments and tasks, and available
pipeline and code-insights results for the reviewed commit. Use `blocking: true`
to identify blockers: a pending nonblocking on-merge check is not a pre-merge gate.
An UNKNOWN check is not a pass. Empty pipeline/report lists mean no results were
reported; disclose that instead of claiming hosted CI passed. Keep local tests
and behavioral dry-run plans distinct from hosted checks and model execution.

Immediately before merging, recheck the remote source SHA, destination SHA and
mergeability against the reviewed revisions. The discovered merge schema may lack
an atomic expected-head parameter; do not invent one or claim the operation is
atomic. Respect any caller requirement for an atomic guard. Otherwise revalidate
immediately before the authorized merge and verify the result afterward. Preserve
the source branch unless its deletion was authorized. If a merge errors or times
out, read PR/branch state before retrying so a successful merge is not repeated.

Read back the PR's MERGED state and destination commit through the same grant.
Fetch the destination with Git and verify the merged commit's parent(s) and tree
against the reviewed source and chosen strategy. Fast-forward the caller's checkout
only when safe, preserving local edits and unrelated worktrees. Report the PR URL,
merge commit, local/remote parity, and any missing verification separately.
