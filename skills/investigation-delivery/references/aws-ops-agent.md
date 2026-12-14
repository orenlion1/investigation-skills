# AWS Ops Agent incident investigation

Prompt AWS Ops Agent (formerly AWS DevOps Agent) by default during evidence collection for
each authorized investigation with in-scope AWS resources. Use the current investigation
question and honor an explicit opt-out. Standalone telemetry, MCP setup, and connectivity
requests stay with [AWS MCP](../../aws-mcp/SKILL.md). Report-only delivery uses saved evidence.
Continue direct AWS reads and the configured Grafana workflow.

When [Per-Store Fan-Out](../../per-store-fan-out/SKILL.md) is active, the ordinary AWS owner
executes the prompt and direct AWS reads within its existing brief. In a single-store run
or with fan-out disabled, the orchestrator executes the prompt inline.

1. Resolve the authorized AWS account, profile, Region, resource identifiers and exact incident
   window. Use the AWS MCP skill for identity, sign-in and direct AWS evidence. For Ops Agent,
   resolve the requested Agent Space in that account and Region through the AWS tool catalog
   or `aws devops-agent list-agent-spaces --profile PROFILE --region REGION`.
   Verify an unambiguous space before submission. If none can be verified, record the blocker
   and continue direct AWS evidence collection. If a user
   supplies a role name rather than an AWS CLI profile name, inspect the configured profiles
   and verify the account, role and Region through STS before using a matching alias. A role
   or account change needs user authorization. Honor the host's Region policy for every call.
2. Submit one prompt through the existing Ops Agent connector when it supports an investigation
   invocation and task read-back. Otherwise use the
   [AWS Ops Agent A2A investigation API](https://docs.aws.amazon.com/devopsagent/latest/userguide/connecting-to-devops-agent-remote-servers-integrating-with-the-devops-agent-a2a-server.html).
   Send `POST /a2a/message:send` with `tenant: "investigation"` and a text part in
   `message.parts`. The `chat` tenant is for conversational requests and can return a workflow
   choice without investigating. Use the verified regional host and `A2A-Version: 1.0`.
   For SigV4, sign as service `aidevops` using the selected profile and supply
   `X-Agent-Space-Id`. Keep signing credentials, tokens and headers out of receipts and logs.
3. Include the exact service and environment, known symptoms and identifiers, frozen UTC window,
   verified observations, and competing explanations to test. Ask for retrievable references,
   metric dimensions, query bounds, and concrete gaps. Instruct the agent to read only and
   remain within the authorized accounts, Regions and resources. An investigation prompt
   authorizes its analysis task only. It grants no production changes, messages, deployment,
   instrumentation, or remediation.
4. Save the submission time and returned task and execution IDs. Poll
   `GET /a2a/tasks/{task-id}?tenant=investigation` using the same scope and identity.
   Accept the documented start envelope and the direct task object returned by GetTask.
   Continue through the shared soft checkpoint in the [delivery contract](delivery-contract.md).
   On a timeout or ambiguous response, reconcile the existing invocation before a retry.
   A denied request stays blocked under the selected identity. A user-authorized role change
   requires fresh verification before resubmitting. A completed status without an available
   findings artifact leaves the outcome incomplete.
5. Retain the authorized scope, prompt receipt, terminal state, selected findings artifact and
   sanitized access gaps. Every material agent statement is a lead until the orchestrator
   checks direct evidence. Distinguish a verified service condition, the original trigger,
   and the effect of mitigation. For example, working management-port readiness and a broken
   TLS request path can explain why a pod continued receiving traffic while leaving the
   signing workload's trigger unresolved. Record contradictions and missing evidence in
   the canonical report under [Report Continuation](../../report-continuation/SKILL.md).
