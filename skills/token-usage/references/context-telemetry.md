# Host adapters and context telemetry

This is part of [Token Usage](../SKILL.md). Context occupancy is a sampled state; token
consumption is a sum of unique responses. Never add context snapshots, percentages, a parent's
cumulative counters and child responses, or compaction tokens to totals that already include them.

## Detection and unsupported hosts

`context_usage.py detect` checks native runtime markers: `CODEX_THREAD_ID` for Codex and
`CLAUDECODE=1` for Claude Code. Both or neither means unsupported/ambiguous. A marker is a routing
hint, not evidence of task membership. Do not detect from installed binaries, model names,
working directories, transcript paths or provider API credentials. Explicit `--host codex` or
`--host claude` is for verified native integrations/replay, not an assumption to bypass ambiguity.

The context helper skips unknown hosts before reading stdin or creating evidence. Live token
collection uses `collect_token_usage.py --host auto --manifest "$TOKEN_USAGE_MANIFEST"`; it
likewise skips before reading the manifest for unsupported hosts. Direct offline collection
retains the default `--host evidence`, detecting each selected file's native format rather than
assuming the runtime that executes Python created it. Unknown evidence formats fail validation.
No automatic transcript directory scan, settings replacement, hook installation, or background
watcher is required. A host without a telemetry feed continues the investigation with unavailable
metrics; never invent access to the app's internal context meter.

## Token collector parity

Both providers use the same manifest schema, hashed original request and endpoint proofs,
explicit continuations, exact cutoff/checkpoint rules, sanitized errors, task scope, expected
child inventory, deduplication, report renderer and unavailable/partial accounting rules.

- Codex retains native turn/root ancestry and per-response usage; legacy cumulative snapshots
  remain a fallback requiring same-turn baselines.
- Claude Code JSONL uses `sessionId`, user `uuid` turns, `parentUuid` ancestry, and assistant
  `message.id`, `message.model`, and `message.usage`. Tool-result user records, meta records and
  compaction summaries never start task turns. Canonical request proofs point to the native
  user record, not a transformed copy. Duplicate response IDs count once; conflicting usage
  fails rather than guessing which stream fragment is final. Use completed native transcripts.
- Anthropic input tokens exclude cache reads and cache creation. Inclusive normalized input is
  `input_tokens + cache_read_input_tokens + cache_creation_input_tokens`; total is that input
  plus output. Cache reads and writes remain input subsets. Missing components make the
  corresponding total unavailable. Reasoning tokens stay unavailable unless explicitly reported;
  do not derive them from thinking text. Cumulative SDK result/modelUsage/cost fields never add
  to per-response usage.
- Claude shorthand resolution proves a native Bash tool call and its successful tool-result:
  no `is_error`, `interrupted: false`, `cwd`, and the sole `Finalized:` stdout line. Raw native
  records remain the hash source; the adapter never writes synthetic transcript records.
- A Claude compaction boundary without separately recorded response usage produces a
  `compaction_usage_unavailable` coverage gap. A boundary counts an event, not tokens, saved
  time, lost information or a compression ratio. Do not assert identical telemetry availability.

Claude root sources use `thread_id` equal to `sessionId` and optional `host: claude`. For an
explicitly selected sidechain source, use `thread_id` and `agent_id` equal to its native `agentId`.
Add `parent_link` with a hashed parent tool-result proof whose native `toolUseResult.agentId`
identifies that child. The result must match an earlier `Task`/`Agent` tool call in the same
parent turn. Add `child_prompt`, a hashed source-line proof of the child's native user record,
whose message content must equal the dispatch's `input.prompt`. Only that run is admitted;
later user turns in a reused child are excluded. Missing native links fail closed, never inferred
from a filename. Inventory missing children with `expected_threads`; returned native agent IDs
also expose missing sources. Source inventory completeness remains unproven.

```json
{
  "path": "/absolute/selected-child.jsonl",
  "host": "claude", "thread_id": "native-agent-id", "agent_id": "native-agent-id",
  "parent_link": {
    "thread_id": "parent-session-id", "source_line": 20, "sha256": "parent-record-hash",
    "child_prompt": {"source_line": 1, "sha256": "child-user-record-hash"}
  }
}
```

## Capture native context observations

At investigation start, retain the verified TASK and native session identity. At existing
checkpoints, pass an available native record to the capture helper on stdin. Resolve each new
private evidence destination from the caller under its host naming policy; existing files are never
replaced. Capture preserves a native record timestamp when supplied and records a separate present capture
time; timestamp-free live feeds use capture time. Never relabel a replayed historical record as
a current observation or fabricate a historical timestamp.

```sh
python3 -B skills/token-usage/scripts/context_usage.py capture --host auto \
  --task-artifact "$TASK_ARTIFACT" --session-id "$NATIVE_SESSION_ID" \
  --output "$CONTEXT_OBSERVATION" < "$SELECTED_NATIVE_RECORD"
```

The helper exclusively creates owner-only JSON, retaining only telemetry, task/session identity,
the observation/capture timestamps and a hash of the native record. Its stdout receipt has the saved
file's SHA-256, observation, and suggested progress text. Raw prompts, tool results and native
payloads never enter saved observations. Existing saved observations are immutable evidence;
retain their receipts, just as accounting cutoffs require observed evidence.

Accepted adapters:

| Host | Native observation | Interpretation |
| --- | --- | --- |
| Codex | `event_msg/token_count`, `info.last_token_usage.total_tokens`, `info.model_context_window` | Last context estimate, never `total_token_usage` |
| Codex | `thread/tokenUsage/updated` with `tokenUsage.last.totalTokens` and `modelContextWindow` | Context estimate for the matching `threadId` |
| Codex | `item/started` / `item/completed`, `contextCompaction` | Match session; deduplicate completed item IDs |
| Codex | Native `compacted` record | Completed boundary; deduplicate response ID or native-record hash |
| Claude | Statusline JSON `session_id`, `context_window` | Use native used/remaining percentages; inclusive current input tokens |
| Claude | Native `system/compact_boundary`, `sessionId`, `uuid` | Completed event; deduplicate UUIDs |

Claude context `current_usage: null` or all-zero counters after compaction means unavailable,
not 100% free. Unknown context capacity means unavailable percentage; never assume a model's
advertised maximum equals the usable window. Provider percentages may be rounded estimates.
Rate-limit percentages are unrelated. A compaction-start event never counts as completed.
Without completed-event evidence the count is unavailable, not zero.

## Progress and report

Post timestamped, per-session observations at normal investigation updates when occupancy
changes materially (about 10 percentage points), free space first reaches 20% or less, or a
compaction is observed. These are notification guidelines, not claimed automatic compaction
thresholds. Avoid repetitive telemetry-only polling. Never claim compaction is imminent from
free percentage alone. If a native client event feed or Claude statusline bridge is absent,
report unavailable and continue; do not change the user's existing settings to obtain it.

Create a private `investigation-context-bindings/v1` manifest with `task_artifact`, `from`, `to`
matching the frozen token accounting interval, and `sources`, each containing an absolute
observation `path` and the raw-file `sha256` from its successful capture receipt. Select only
observations bound to the verified investigation sessions; shared cwd/time alone is insufficient.
Do not put private paths in report artifacts.

```sh
python3 -B skills/token-usage/scripts/context_usage.py summarize --manifest "$CONTEXT_MANIFEST"
python3 -B skills/token-usage/scripts/render_token_usage.py \
  --accounting "$ACCOUNTING_EVIDENCE" --context-manifest "$CONTEXT_MANIFEST" --format json
```

The shared renderer verifies matching task, cutoff interval and recorded sessions/hosts. It
adds a compact context table before the final session/model token table. Report per-session
peak usage, minimum free percentage and unique observed completed compactions; the compaction
subtotal covers only recorded events. Latest snapshots and timestamps stay in supporting
evidence and live updates. Never sum window capacities or percentages across agents. Missing
samples, child sessions or event capture cannot establish a complete compaction count.

## Native documentation

- [Codex App Server](https://learn.chatgpt.com/docs/app-server): token notifications and
  `contextCompaction` item lifecycle.
- Claude statusline <https://code.claude.com/docs/en/statusline#context-window-fields>: native
  context percentages and current input counters.
- Claude usage <https://code.claude.com/docs/en/agent-sdk/cost-tracking>: per-response identity
  and usage deduplication.
