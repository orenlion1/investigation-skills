#!/usr/bin/env python3
"""Read explicitly selected Codex/Claude transcripts; emit task-bound metadata only.

Adapted from Agent Tasks local-usage semantics at commit
f274648836361bfa05a62f86d88a0191a708632f: skills/agent-task/scripts/collect_local_usage.py
and references/analysis-processing.md. No sibling checkout or service is required.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
          "output_tokens", "reasoning_output_tokens", "total_tokens")
MAX_SOURCE = 64 * 1024 * 1024
MAX_SOURCES = 100
IDENTIFIER = re.compile(r"[A-Za-z0-9_.-]{1,128}\Z")


class EvidenceError(ValueError):
    """Only fixed application codes may cross the public diagnostic boundary."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def require(condition, reason):
    if not condition:
        raise EvidenceError(reason)


def identity(value):
    require(isinstance(value, str) and IDENTIFIER.fullmatch(value), "invalid_identity")
    return value


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.utcoffset() is not None, "timezone_required")
    return parsed.astimezone(timezone.utc)


def digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True).encode()).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate_json_key")
        result[key] = value
    return result


def usage(values):
    require(isinstance(values, dict), "invalid_usage")
    result = {key: values.get(key) for key in FIELDS}
    require(all(value is None or type(value) is int and value >= 0
                for value in result.values()), "invalid_usage_count")
    for part, whole in (("cached_input_tokens", "input_tokens"),
                        ("reasoning_output_tokens", "output_tokens")):
        require(result[part] is None or result[whole] is None or
                result[part] <= result[whole], "invalid_usage_partition")
    if all(result[key] is not None for key in ("input_tokens", "output_tokens", "total_tokens")):
        require(result["total_tokens"] == result["input_tokens"] + result["output_tokens"],
                "invalid_usage_total")
    return result


def parent_id(metadata):
    parent = metadata.get("parent_thread_id")
    source = metadata.get("source", {})
    if isinstance(source, dict):
        child = source.get("subagent", {})
        spawn = child.get("thread_spawn", {}) if isinstance(child, dict) else {}
        nested = spawn.get("parent_thread_id") if isinstance(spawn, dict) else None
        require(not (parent and nested and parent != nested), "conflicting_parent")
        parent = parent or nested
    return identity(parent) if parent else None


def claude_usage(values):
    """Anthropic input excludes cache reads/writes; normalize to inclusive input."""
    require(isinstance(values, dict), "invalid_usage")
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    for key in keys:
        require(values.get(key) is None or type(values[key]) is int and values[key] >= 0,
                "invalid_usage_count")
    inclusive = (sum(values[key] for key in keys[:3])
                 if all(values.get(key) is not None for key in keys[:3]) else None)
    output = values.get("output_tokens")
    return usage({"input_tokens": inclusive, "output_tokens": output,
                  "cached_input_tokens": values.get("cache_read_input_tokens"),
                  "cache_write_input_tokens": values.get("cache_creation_input_tokens"),
                  "total_tokens": inclusive + output if inclusive is not None and output is not None else None})


def read_claude(selected, records, gaps, raw):
    thread = identity(selected["thread_id"])
    own = [row for row in records.values() if row.get("sessionId")]
    require(own, "missing_session_identity")
    agent = selected.get("agent_id")
    native_session = identity(own[0]["sessionId"])
    require(all(row["sessionId"] == native_session for row in own), "source_identity_mismatch")
    if agent:
        require(identity(agent) == thread and any(row.get("agentId") == agent for row in own)
                and all(row.get("agentId", agent) == agent for row in own), "source_identity_mismatch")
    else:
        require(native_session == thread and not any(row.get("isSidechain") for row in own),
                "source_identity_mismatch")
    source = {"host": "claude", "thread_id": thread, "parent": None, "records": records,
              "sha256": hashlib.sha256(raw).hexdigest(), "gaps": gaps,
              "turns": {}, "active": {}, "native": [], "snapshots": [], "compactions": set()}
    ancestry, active = {}, None
    responses, unmetered = {}, []
    for number, record in records.items():
        message = record.get("message") or {}
        content = message.get("content", []) if isinstance(message, dict) else []
        tool_result = isinstance(content, list) and any(item.get("type") == "tool_result"
                                                      for item in content if isinstance(item, dict))
        parent = record.get("parentUuid")
        if record.get("type") == "user" and not tool_result and not record.get("isMeta") and not record.get("isCompactSummary"):
            active = identity(record.get("uuid"))
            source["turns"][active] = {"root_turn_id": active, "parent_turn_id": None}
        elif parent in ancestry:
            active = ancestry[parent]
        elif record.get("type") == "assistant":
            # Missing native ancestry is not permission to charge the latest user.
            active = None
        if record.get("uuid"):
            uid = identity(record["uuid"])
            require(uid not in ancestry or ancestry[uid] == active, "conflicting_turn_identity")
            ancestry[uid] = active
        source["active"][number] = active
        if record.get("type") == "assistant" and isinstance(message, dict) and message.get("usage") is None:
            unmetered.append({"response_id": message.get("id"), "turn_id": active,
                              "observed_at": record["timestamp"], "source_line": number,
                              "record_sha256": digest(record)})
        if record.get("type") == "assistant" and isinstance(message, dict) and message.get("usage") is not None:
            response_id = identity(message.get("id"))
            values = claude_usage(message["usage"])
            if response_id in responses:
                require(responses[response_id]["usage"] == values and responses[response_id]["turn_id"] == active,
                        "conflicting_response_usage")
                continue
            model = message.get("model")
            require(model is None or isinstance(model, str) and re.fullmatch(r"[A-Za-z0-9._:/-]{1,160}", model),
                    "invalid_identity")
            row = {"thread_id": thread, "session_id": thread, "turn_id": active,
                   "root_turn_id": active, "response_id": response_id, "observed_at": record["timestamp"],
                   "usage": values, "turn_cumulative_usage": None, "source_line": number,
                   "record_sha256": digest(record), "source_kind": "claude_response", "model": model}
            responses[response_id] = row
            source["native"].append(row)
    source["unmetered"] = unmetered
    return source


def request_content(source, record):
    if source["host"] == "claude":
        require(record.get("type") == "user" and not record.get("isMeta")
                and not record.get("isCompactSummary") and not any(
                    part.get("type") == "tool_result" for part in record.get("message", {}).get("content", [])
                    if isinstance(part, dict)), "user_request_required")
        return record.get("message", {}).get("content", [])
    payload = record.get("payload", {})
    require(record.get("type") == "response_item" and payload.get("role") == "user",
            "user_request_required")
    return payload.get("content", [])


def read_source(selected):
    path = Path(selected["path"])
    require(path.is_absolute() and path.is_file() and not path.is_symlink()
            and not any(parent.is_symlink() for parent in path.parents), "unsafe_source")
    require(path.stat().st_size <= MAX_SOURCE, "source_size_limit")
    with path.open("rb") as stream:
        raw = stream.read(MAX_SOURCE + 1)
    require(len(raw) <= MAX_SOURCE, "source_size_limit")
    records, gaps = {}, []
    lines = raw.splitlines(keepends=True)
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line, object_pairs_hook=unique_object)
        except (json.JSONDecodeError, UnicodeError):
            if number == len(lines) and not line.endswith(b"\n"):
                gaps.append({"reason": "truncated_final_record", "source_line": number,
                             "after": records.get(number - 1, {}).get("timestamp")})
                break
            raise EvidenceError("malformed_source") from None
        require(isinstance(record, dict), "malformed_source")
        records[number] = record
    first = records.get(1, {})
    if first.get("type") != "session_meta":
        require(selected.get("host", "claude") == "claude", "source_host_mismatch")
        return read_claude(selected, records, gaps, raw)
    require(selected.get("host", "codex") == "codex", "source_host_mismatch")
    meta = first["payload"]
    thread = identity(selected["thread_id"])
    require(meta.get("id") == thread, "source_identity_mismatch")
    source = {"host": "codex", "thread_id": thread, "parent": parent_id(meta), "records": records,
              "sha256": hashlib.sha256(raw).hexdigest(), "gaps": gaps,
              "turns": {}, "active": {}, "native": [], "snapshots": [], "compactions": set()}
    active, models = None, {}
    for number, record in records.items():
        payload = record.get("payload", {})
        payload = payload if isinstance(payload, dict) else {}
        kind = record.get("type")
        if kind == "event_msg" and payload.get("type") == "task_started":
            active = identity(payload.get("turn_id"))
            attribution = payload.get("turn_attribution", {}) or {}
            boundary = {"root_turn_id": payload.get("root_turn_id", attribution.get("root_turn_id", active)),
                        "parent_turn_id": attribution.get("parent_turn_id", payload.get("parent_turn_id"))}
            require(active not in source["turns"] or source["turns"][active] == boundary,
                    "conflicting_turn_identity")
            source["turns"][active] = boundary
        elif kind == "turn_context":
            active = identity(payload.get("turn_id"))
            model = payload.get("model")
            if isinstance(model, str) and re.fullmatch(r"[A-Za-z0-9._:/-]{1,160}", model):
                models[active] = model
        source["active"][number] = active
        if kind == "token_usage_record" and payload.get("thread_id") == thread:
            source["native"].append({"thread_id": thread,
                "session_id": identity(payload.get("session_id")),
                "turn_id": identity(payload.get("turn_id")),
                "root_turn_id": identity(payload.get("root_turn_id")),
                "response_id": identity(payload.get("response_id")),
                "observed_at": record["timestamp"], "usage": usage(payload.get("usage")),
                "turn_cumulative_usage": usage(payload["turn_token_usage"]) if payload.get("turn_token_usage") is not None else None,
                "source_line": number, "record_sha256": digest(record),
                "source_kind": "native_response", "model": models.get(payload.get("turn_id"))})
        elif kind == "event_msg" and payload.get("type") == "token_count":
            info = payload.get("info")
            if isinstance(info, dict) and isinstance(info.get("total_token_usage"), dict):
                source["snapshots"].append({"turn_id": active, "observed_at": record["timestamp"],
                    "usage": usage(info["total_token_usage"]), "source_line": number,
                    "record_sha256": digest(record), "model": models.get(active)})
        elif kind == "compacted" and payload.get("compaction_response_id"):
            source["compactions"].add(payload["compaction_response_id"])
    return source


def proved_record(sources, proof):
    source = sources[proof["thread_id"]]
    number = proof["source_line"]
    require(type(number) is int and number > 0, "invalid_proof_line")
    record = source["records"][number]
    require(digest(record) == proof["sha256"], "record_proof_mismatch")
    return source, record, source["active"][number]


def prove_task_resolution(sources, binding, artifact, end, continuations, proof_lines):
    """Bind shorthand to observed successful finalization, never assistant prose."""
    thread, turn = binding['thread_id'], binding['turn_id']
    proof = binding.get('task_resolution')
    require(isinstance(proof, dict), 'task_resolution_required')
    require(proof['thread_id'] == thread, 'task_resolution_wrong_thread')
    _, record, active = proved_record(sources, proof)
    payload = record.get('payload', {})
    item = payload.get('item', {})
    if sources[thread]['host'] == 'claude':
        # Native Bash tool results report failure through is_error/interrupted.
        result = record.get('toolUseResult', {})
        parts = record.get('message', {}).get('content', [])
        results = [part for part in parts if part.get('type') == 'tool_result'] if isinstance(parts, list) else []
        require(record.get('type') == 'user' and len(results) == 1
                and not results[0].get('is_error', False) and result.get('interrupted') is False,
                'successful_task_resolution_required')
        call = results[0].get('tool_use_id')
        require(any(part.get('type') == 'tool_use' and part.get('id') == call and part.get('name') == 'Bash'
                    for line, prior in sources[thread]['records'].items()
                    if line < proof['source_line'] and sources[thread]['active'][line] == active
                    for part in (prior.get('message', {}).get('content', [])
                                 if isinstance(prior.get('message', {}).get('content'), list) else [])),
                'successful_task_resolution_required')
        payload = {'turn_id': active, 'type': 'item_completed'}
        item = {'type': 'CommandExecution', 'status': 'completed', 'exit_code': 0,
                'cwd': record.get('cwd', ''), 'aggregated_output': result.get('stdout', '')}
    require(payload.get('turn_id') == active, 'task_resolution_wrong_turn')
    resolved = (thread, active)
    while resolved != (thread, turn) and resolved in continuations:
        resolved = continuations[resolved]
    require(resolved == (thread, turn), 'task_resolution_wrong_turn')
    require(proof['source_line'] > proof_lines[(thread, active)],
            'task_resolution_before_turn_request')
    require((record.get('type') == 'event_msg' or sources[thread]['host'] == 'claude') and payload.get('type') == 'item_completed'
            and item.get('type') == 'CommandExecution' and item.get('status') == 'completed'
            and type(item.get('exit_code')) is int and item['exit_code'] == 0,
            'successful_task_resolution_required')
    request = sources[thread]['records'][binding['proof']['source_line']]
    require(proof['source_line'] > binding['proof']['source_line']
            and timestamp(request['timestamp']) <= timestamp(record['timestamp']) <= end,
            'task_resolution_outside_request')
    cwd = item.get('cwd', '')
    if cwd.startswith('file:'):
        parsed = urlsplit(cwd)
        require(parsed.scheme == 'file' and parsed.netloc in ('', 'localhost')
                and not parsed.query and not parsed.fragment, 'invalid_resolution_cwd')
        cwd = unquote(parsed.path)
    require(Path(cwd).is_absolute() and '..' not in Path(cwd).parts, 'invalid_resolution_cwd')
    output = item.get('aggregated_output', '')
    require(isinstance(output, str), 'invalid_task_resolution_output')
    paths = re.findall(r'^Finalized: (.+)$', output, re.M)
    expected = str(Path(cwd) / artifact)
    # Older editor callers emitted only the verified absolute TASK path.
    # Accept that sole-line command result without inventing a past marker.
    historical = not paths and output.splitlines() == [expected]
    require(paths == [expected] or historical, 'task_resolution_ambiguous_or_wrong_task')


def bind_turns(sources, bindings, artifact, end):
    admitted, proof_lines, continuations, resolutions = {}, {}, {}, []
    require(isinstance(bindings, list) and bindings, "bindings_required")
    for binding in bindings:
        thread, turn = identity(binding["thread_id"]), identity(binding["turn_id"])
        require(binding["proof"].get("thread_id", thread) == thread, "request_proof_wrong_thread")
        source, record, active = proved_record(sources, {**binding["proof"], "thread_id": thread})
        require(source["parent"] is None and active == turn, "root_turn_proof_mismatch")
        content = request_content(source, record)
        text = content if isinstance(content, str) else "\n".join(
            item.get("text", "") for item in content if item.get("type") in ("text", "input_text"))
        require(not re.search(r"#\s*AGENTS\.md|<INSTRUCTIONS>|<environment_context>|<system>|<developer>",
                              text, re.I), "injected_policy_not_task_proof")
        require(timestamp(record["timestamp"]) <= end, "request_after_cutoff")
        previous = binding.get("continuation_of")
        if previous is None:
            explicit = re.fullmatch(r"(?:run|edit task)\s+" + re.escape(artifact), text.strip())
            if not explicit:
                first_line = text.strip().splitlines()[0] if text.strip() else ''
                editor = re.fullmatch(r'(?:open|edit)\s+task(?:\.md)?', first_line, re.I)
                require(editor or re.fullmatch(r'run\s+task(?:\.md)?', text.strip(), re.I),
                        'explicit_task_command_required')
                named_tasks = re.findall(r'(?:docs/tasks/)?TASK-[A-Za-z0-9_-]+\.md', text)
                require(all(Path(item).name == Path(artifact).name for item in named_tasks),
                        'request_names_other_task')
                resolutions.append(binding)
        else:
            require((thread, previous) in admitted and previous != turn, "continuation_not_bound")
            require(binding["proof"]["source_line"] > proof_lines[(thread, previous)],
                    "continuation_precedes_request")
            prior = source["records"][proof_lines[(thread, previous)]]
            require(timestamp(prior["timestamp"]) <= timestamp(record["timestamp"]),
                    "continuation_timestamp_precedes_request")
            continuations[(thread, turn)] = (thread, previous)
            other_tasks = re.findall(r"(?:docs/tasks/)?TASK-[A-Za-z0-9_-]+\.md", text)
            require(all(Path(item).name == Path(artifact).name for item in other_tasks),
                    "continuation_names_other_task")
        require((thread, turn) not in admitted, "duplicate_binding")
        admitted[(thread, turn)] = (thread, turn)
        proof_lines[(thread, turn)] = binding["proof"]["source_line"]
    # A later editor-finalization turn is accepted only after every intervening
    # canonical user binding has been checked. Independent roots cannot resolve it.
    for binding in resolutions:
        prove_task_resolution(sources, binding, artifact, end, continuations, proof_lines)
    changed = True
    while changed:
        changed = False
        for thread, source in sources.items():
            for turn, boundary in source["turns"].items():
                parent = admitted.get((source["parent"], boundary["parent_turn_id"]))
                if (source["parent"] and parent and (boundary.get("verified_parent_link")
                        or boundary["root_turn_id"] == parent[1]) and (thread, turn) not in admitted):
                    admitted[(thread, turn)] = parent
                    changed = True
    return admitted


def summary(rows):
    return {"record_count": len(rows), "tokens": {
        field: sum(row["usage"][field] for row in rows)
        if rows and all(row["usage"][field] is not None for row in rows) else None for field in FIELDS},
        "available_record_counts": {field: sum(row["usage"][field] is not None for row in rows)
                                    for field in FIELDS}}


def counter_gaps(rows, baselines=()):
    """Counters reconcile response rows; they never add usage to the population."""
    previous = {(row['thread_id'], row['turn_id']): row['turn_cumulative_usage']
                for row in baselines}
    gaps = []
    for row in rows:
        current = row.get("turn_cumulative_usage")
        if current is None:
            continue
        key = row["thread_id"], row["turn_id"]
        prior = previous.get(key, dict.fromkeys(FIELDS, 0))
        mismatch = any(current[field] is not None and prior[field] is not None
                       and row["usage"][field] is not None
                       and current[field] - prior[field] != row["usage"][field] for field in FIELDS)
        if mismatch:
            gaps.append({"thread_id": key[0], "turn_id": key[1], "source_line": row["source_line"],
                         "reason": "native_counter_does_not_reconcile_to_observed_responses"})
        previous[key] = current
    return gaps


def missing_sources(manifest, sources, admitted, start, end):
    """Discover standard Codex spawn call/results without copying tool payloads."""
    expected = manifest.get("expected_threads", [])
    require(isinstance(expected, list) and len(expected) <= MAX_SOURCES, "invalid_expected_threads")
    expected = {identity(thread) for thread in expected}
    gaps = []
    for thread, source in sources.items():
        calls = {}
        for number, record in source["records"].items():
            turn = source["active"][number]
            if ((thread, turn) not in admitted or not record.get("timestamp")
                    or not start <= timestamp(record["timestamp"]) <= end):
                continue
            if source["host"] == "claude":
                child = record.get("toolUseResult", {})
                if isinstance(child, dict) and child.get("agentId"):
                    expected.add(identity(child["agentId"]))
            payload = record.get("payload", {})
            if record.get("type") != "response_item" or not isinstance(payload, dict):
                continue
            if payload.get("type") == "function_call" and payload.get("name") in (
                    "spawn_agent", "collaboration.spawn_agent"):
                calls[payload.get("call_id")] = turn
            elif payload.get("type") == "function_call_output" and payload.get("call_id") in calls:
                require(calls.pop(payload["call_id"]) == turn, "spawn_result_wrong_turn")
                try:
                    output = json.loads(payload.get("output", ""), object_pairs_hook=unique_object)
                except (ValueError, TypeError):
                    output = None
                child = output.get("agent_id") if isinstance(output, dict) else None
                if child is None:
                    gaps.append({"thread_id": thread, "turn_id": turn,
                                 "source_line": number, "reason": "spawn_result_identity_unavailable"})
                    continue
                child = identity(child)
                expected.add(child)
                if child in sources:
                    require(sources[child]["parent"] == thread, "spawn_child_parent_mismatch")
        gaps.extend({"thread_id": thread, "turn_id": turn, "reason": "spawn_result_missing"}
                    for turn in calls.values())
    gaps.extend({"thread_id": thread, "reason": "expected_source_missing"}
                for thread in sorted(expected - sources.keys()))
    return gaps


def prove_endpoint(sources, admitted, proof, expected, artifact, key):
    if proof.get("kind") == "checkpoint":
        require(key == "end", "checkpoint_only_supports_cutoff")
        path = Path(proof["path"])
        require(path.is_absolute() and path.is_file() and not path.is_symlink()
                and not any(parent.is_symlink() for parent in path.parents), "unsafe_checkpoint")
        require(path.stat().st_size <= 4096, "checkpoint_size_limit")
        with path.open("rb") as stream:
            raw = stream.read(4097)
        require(len(raw) <= 4096, "checkpoint_size_limit")
        require(hashlib.sha256(raw).hexdigest() == proof["sha256"], "checkpoint_hash_mismatch")
        checkpoint = json.loads(raw, object_pairs_hook=unique_object)
        require(checkpoint["schema"] == "investigation-accounting-cutoff/v1"
                and checkpoint["purpose"] == "report-generation-cutoff", "invalid_checkpoint")
        require(checkpoint["task_artifact"] == artifact, "checkpoint_wrong_task")
        thread, turn = identity(checkpoint["thread_id"]), identity(checkpoint["turn_id"])
        require((thread, turn) in admitted and sources[thread]["parent"] is None,
                "checkpoint_turn_not_bound")
        require(timestamp(checkpoint["observed_at"]) == expected, "window_end_timestamp_mismatch")
        require(expected <= datetime.now(timezone.utc), "checkpoint_in_future")
        return {"kind": "checkpoint", "sha256": proof["sha256"],
                "thread_id": thread, "turn_id": turn, "observed_at": checkpoint["observed_at"]}
    require(proof.get("kind", "native") == "native", "invalid_endpoint_kind")
    source, record, turn = proved_record(sources, proof)
    require((source["thread_id"], turn) in admitted, "window_endpoint_not_proven")
    require(timestamp(record["timestamp"]) == expected,
            "window_start_timestamp_mismatch" if key == "start" else "window_end_timestamp_mismatch")
    return {"kind": "native", "thread_id": source["thread_id"], "turn_id": turn,
            "source_line": proof["source_line"], "sha256": proof["sha256"]}


def link_claude_children(sources, selected):
    for item in selected:
        source = sources[item["thread_id"]]
        if source["host"] != "claude" or not item.get("agent_id"):
            continue
        proof = item.get("parent_link")
        require(isinstance(proof, dict), "child_parent_proof_required")
        parent, record, parent_turn = proved_record(sources, proof)
        require(parent["host"] == "claude" and parent is not source
                and record.get("toolUseResult", {}).get("agentId") == source["thread_id"],
                "child_parent_mismatch")
        parts = record.get("message", {}).get("content", [])
        results = [part for part in parts if part.get("type") == "tool_result"] if isinstance(parts, list) else []
        require(len(results) == 1 and not results[0].get("is_error", False), "child_parent_mismatch")
        call_id = results[0].get("tool_use_id")
        calls = [part for line, prior in parent["records"].items() if line < proof["source_line"]
                 and parent["active"][line] == parent_turn
                 for part in (prior.get("message", {}).get("content", [])
                              if isinstance(prior.get("message", {}).get("content"), list) else [])
                 if part.get("type") == "tool_use" and part.get("id") == call_id
                 and part.get("name") in ("Task", "Agent")]
        require(calls and all(call.get("input") == calls[0].get("input") for call in calls),
                "child_dispatch_required")
        child, prompt, child_turn = proved_record(sources, {**proof["child_prompt"],
                                                           "thread_id": source["thread_id"]})
        dispatches = [prior for line, prior in parent["records"].items() if line < proof["source_line"]
                      and parent["active"][line] == parent_turn
                      and any(part.get("type") == "tool_use" and part.get("id") == call_id
                              for part in (prior.get("message", {}).get("content", [])
                                  if isinstance(prior.get("message", {}).get("content"), list) else []))]
        require(dispatches and timestamp(dispatches[0]["timestamp"]) <= timestamp(prompt["timestamp"])
                <= timestamp(record["timestamp"]), "child_dispatch_time_mismatch")
        require(prompt.get("type") == "user" and prompt.get("message", {}).get("content")
                == calls[0].get("input", {}).get("prompt") and child_turn in source["turns"],
                "child_prompt_mismatch")
        source["parent"] = parent["thread_id"]
        # Admit this dispatched run only, never a reused child's later user turns.
        source["turns"][child_turn].update(parent_turn_id=parent_turn, verified_parent_link=True)


def collect(manifest):
    require(manifest.get("schema") == "investigation-token-usage-bindings/v1", "invalid_manifest_schema")
    artifact = manifest["task_artifact"]
    require(isinstance(artifact, str) and re.fullmatch(r"docs/tasks/TASK-[a-z0-9-]+\.md", artifact),
            "invalid_task_artifact")
    selected = manifest["sources"]
    require(isinstance(selected, list) and 0 < len(selected) <= MAX_SOURCES, "source_count_limit")
    sources = {}
    for item in selected:
        source = read_source(item)
        require(source["thread_id"] not in sources, "duplicate_source_thread")
        sources[source["thread_id"]] = source
    link_claude_children(sources, selected)
    window = manifest["window"]
    start, end = timestamp(window["from"]), timestamp(window["to"])
    require(start <= end, "invalid_window")
    admitted = bind_turns(sources, manifest["bindings"], artifact, end)
    endpoints = {key: prove_endpoint(sources, admitted, window[key], expected, artifact, key)
                 for key, expected in (("start", start), ("end", end))}
    rows, excluded, seen = [], 0, {}
    gaps = missing_sources(manifest, sources, admitted, start, end)
    for thread, source in sources.items():
        gaps.extend({"thread_id": thread, **gap} for gap in source["gaps"]
                    if gap.get("after") is None or timestamp(gap["after"]) <= end)
        if source["host"] == "claude":
            metered = {(row["response_id"], row["turn_id"]) for row in source["native"]
                       if start <= timestamp(row["observed_at"]) <= end}
            gaps.extend({"thread_id": thread, "turn_id": row["turn_id"],
                         "source_line": row["source_line"], "record_sha256": row["record_sha256"],
                         "reason": "claude_response_usage_unavailable"}
                        for row in source["unmetered"] if (thread, row["turn_id"]) in admitted
                        and (row["response_id"], row["turn_id"]) not in metered
                        and start <= timestamp(row["observed_at"]) <= end)
            gaps.extend({"thread_id": thread, "turn_id": source["active"][line],
                         "source_line": line, "reason": "compaction_usage_unavailable"}
                        for line, record in source["records"].items()
                        if record.get("type") == "system" and record.get("subtype") == "compact_boundary"
                        and (thread, source["active"][line]) in admitted
                        and start <= timestamp(record["timestamp"]) <= end)
        native_turns = {row["turn_id"] for row in source["native"]}
        candidates = list(source["native"])
        previous = None
        for snapshot in source["snapshots"]:
            turn = snapshot["turn_id"]
            if turn not in native_turns and (thread, turn) in admitted:
                reason = None
                if previous is None or previous["turn_id"] != turn:
                    reason = "legacy_same_turn_baseline_missing"
                elif any(snapshot["usage"][field] is not None and previous["usage"][field] is not None
                         and snapshot["usage"][field] < previous["usage"][field] for field in FIELDS):
                    reason = "legacy_counter_reset"
                elif timestamp(previous["observed_at"]) < start:
                    reason = "legacy_delta_crosses_window_start"
                else:
                    delta = {field: snapshot["usage"][field] - previous["usage"][field]
                             if snapshot["usage"][field] is not None and previous["usage"][field] is not None
                             else None for field in FIELDS}
                    if any(value for value in delta.values()):
                        root_thread, root_turn = admitted[(thread, turn)]
                        candidates.append({**snapshot, "thread_id": thread, "session_id": root_thread,
                            "root_turn_id": root_turn, "response_id": "legacy-" + snapshot["record_sha256"],
                            "source_kind": "legacy_counter_delta", "usage": usage(delta)})
                if reason and start <= timestamp(snapshot["observed_at"]) <= end:
                    gaps.append({"thread_id": thread, "turn_id": turn, "reason": reason,
                                 "source_line": snapshot["source_line"]})
            previous = snapshot
        for row in candidates:
            root = admitted.get((thread, row["turn_id"]))
            if not root or not start <= timestamp(row["observed_at"]) <= end:
                excluded += 1
                continue
            if source["host"] == "claude" and source["parent"]:
                row = {**row, "session_id": root[0], "root_turn_id": root[1]}
            require((row["session_id"], row["root_turn_id"]) == root, "native_lineage_mismatch")
            key = (thread, row["response_id"])
            comparable = {field: row.get(field) for field in ("session_id", "turn_id", "root_turn_id", "usage", "observed_at", "turn_cumulative_usage")}
            require(key not in seen or seen[key] == comparable, "conflicting_response_usage")
            if key in seen:
                continue
            seen[key] = comparable
            rows.append({**row, "population": "root" if thread == root[0] else "child",
                         "is_compaction": row["response_id"] in source["compactions"]})
    rows.sort(key=lambda row: (timestamp(row["observed_at"]), row["thread_id"], row["source_line"]))
    # A scoped request can start inside an existing native turn. Earlier counters
    # reconcile its first response but never contribute tokens to this window.
    baselines = {}
    for thread, source in sources.items():
        for row in source['native']:
            root = admitted.get((thread, row['turn_id']))
            if (root and timestamp(row['observed_at']) < start
                    and row.get('turn_cumulative_usage') is not None
                    and (row['session_id'], row['root_turn_id']) == root):
                key = thread, row['turn_id']
                if key not in baselines or timestamp(row['observed_at']) > timestamp(baselines[key]['observed_at']):
                    baselines[key] = row
    gaps.extend(counter_gaps(rows, baselines.values()))
    observed_turns = {(row["thread_id"], row["turn_id"]) for row in rows}
    gaps.extend({"thread_id": thread, "turn_id": turn, "reason": "admitted_turn_has_no_observed_usage"}
                for thread, turn in admitted if (thread, turn) not in observed_turns)
    return {"schema": "investigation-token-usage/v1", "task_artifact": artifact,
        "window": {"from": window["from"], "to": window["to"], "elapsed_seconds": (end - start).total_seconds(),
                   "evidence": endpoints,
                   "semantics": "observed wall-clock interval; includes waits and gaps"},
        "usage": summary(rows), "root_usage": summary([row for row in rows if row["population"] == "root"]),
        "child_usage": summary([row for row in rows if row["population"] == "child"]),
        "compaction_usage": summary([row for row in rows if row["is_compaction"]]),
        "model_usage": [{"model": model, **summary([row for row in rows if row["model"] == model])}
                        for model in sorted({row["model"] for row in rows}, key=lambda item: item or "")],
        "sessions": [{"thread_id": thread, "host": source["host"], "source_sha256": source["sha256"],
                      **summary([row for row in rows if row["thread_id"] == thread])}
                     for thread, source in sources.items()],
        "coverage": {"scope": "explicitly selected sources and proved turns within the window",
                     "status": "partial" if gaps or not rows else "observed",
                     "admitted_turns": len(admitted), "excluded_records": excluded, "gaps": gaps,
                     "records_with_observed_model": sum(row["model"] is not None for row in rows),
                     "native_counter_baselines": [{key: row[key] for key in
                         ('thread_id', 'turn_id', 'source_line', 'record_sha256', 'observed_at')}
                         for row in baselines.values()],
                     "child_discovery": "selected sources; standard spawn call/results and explicit expected_threads inventory",
                     "source_inventory_complete": False,
                     "legacy_delta_count": sum(row["source_kind"] == "legacy_counter_delta" for row in rows)},
        "responses": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--host", default="evidence", help="auto for live host detection; evidence for offline accounting")
    args = parser.parse_args(argv)
    if args.host != "evidence":
        from context_usage import detect
        import os
        host = detect(os.environ) if args.host == "auto" else args.host
        if host not in ("codex", "claude"):
            print(json.dumps({"status": "skipped", "reason": "unsupported_or_ambiguous_host"}))
            return 0
    try:
        path = Path(args.manifest)
        require(path.stat().st_size <= 2 * 1024 * 1024, "manifest_size_limit")
        result = collect(json.loads(path.read_text(), object_pairs_hook=unique_object))
    except EvidenceError as error:
        print(json.dumps({"schema": "investigation-token-usage-error/v1",
                          "status": "failed", "code": error.code}), file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print(json.dumps({"schema": "investigation-token-usage-error/v1",
                          "status": "failed", "code": "invalid_local_evidence"}), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
