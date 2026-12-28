# Resource validation and evidence handoff

Use after verifying identity and checking resource access through [AWS MCP](../SKILL.md) or
its read-only CLI fallback. Verify hypotheses with resource evidence.

## Validate material findings

1. Map each AWS-related claim or competing explanation to a discriminating resource read:
   deployment/configuration history, workload lifecycle, audit logs, metrics, or service logs.
   Search the authorized account, Regions, resource filters and incident window with MCP
   or the fallback below.
   A Grafana observation, repository configuration or successful STS call does not substitute
   for that resource evidence. If a relevant read cannot run, name its exact gap.
2. Discover identifiers and available operations before querying. Start with narrow metadata;
   expand only along the symptom's dependency path, within the existing scope. For EKS,
   discover the cluster's actual control-plane log groups and whether Kubernetes audit records
   are available. CloudTrail and Kubernetes audit logs describe different API surfaces;
   an empty CloudTrail search cannot exclude a Kubernetes change. Do not enable logging.
3. On an explicit account/profile correction, update the task's selected field through
   the host's selected profile mechanism when configured, preserving omitted fields, and read it back.
   Without one, use the caller's explicit resource configuration. Verify CLI identity and
   resource access for the corrected selection. Verify MCP identity before reusing MCP.
   Keep previous-account evidence identified.
   Never try other accounts merely because a search is empty or denied.
4. Retain selected responses, query text/parameters, exact time bounds and timezone, filters,
   pagination/caps, observation time and errors. Empty, truncated, denied and unavailable
   results are distinct. Report the tested hypothesis, result and remaining uncertainty.

## Read-only AWS CLI fallback

Use MCP first. If scoped setup or recovery leaves MCP unavailable, the live catalog lacks
the required read, or a transport failure persists after a bounded retry, use the official
AWS CLI for the affected read. Working MCP operations can continue independently. A host
reload need not delay an eligible CLI read.

Apply the fallback only within the caller's and host's authorized access methods. Honor
no-login instructions. Status-only and MCP-verification requests keep their original scope.

1. Verify CLI identity before the first fallback read and after any profile or session
   change. Use the same authorized account and principal, with explicit `--profile` and `--region` on each resource call. Resolve
   credential and endpoint overrides before querying. Stop on an unresolved identity or
   Region mismatch or when the resource is outside the task's scope.
2. Verify the equivalent operation in installed help or the official CLI reference. Run
   only reviewed reads with bounded filters, time windows, result fields, pagination and
   polling. Treat empty or partial MCP results as evidence within the query's actual bounds.
   Do not switch transports to bypass a service or organization access denial or a required
   read-only control. If both transports lack the read, record the remaining gap.
3. Record the MCP blocker separately from the CLI operation, verified account/principal,
   Region, observation time, filters, bounds, pagination and result. Attribute the evidence
   to the CLI. MCP access still requires its own successful resource read.

## Generate exploration code when needed

Use an available live MCP tool directly when sufficient. When bounded discovery or repeated
queries need code, generate and review a small reproducible driver using that connection's
actual schema. Review every operation and any script before executing it; enforce the
selected profile, explicit Region, expected account/role, query bounds and read-only controls.
Keep diagnostic reads in the MCP driver on MCP. When the CLI fallback applies, collect its
evidence separately under the fallback procedure.
Keep queries and selected results in caller-resolved evidence paths without credentials or
unnecessary payloads. Reuse a verified driver before making another one.

The bundled [bounded explorer](../scripts/aws_mcp_explore.py) accepts a saved
TASK, explicit profile/Region and expected account/role, a reviewed JSON command plan, and a
fresh evidence output. Inspect its help, plan validation and transport compatibility before
use. It uses AWS API MCP with read-only enforcement; follow the
[connection setup](mcp-connection-setup.md) for server selection and protection requirements.
The explorer runs every planned read, then exits nonzero if any failed; `failed_reads` in the
output lists their positions in `results`.
Each read returns at most 100 results. Set `--max-items`, `--max-results` or `--limit` in the
planned command for another cap, up to 1,000. `truncated_reads` lists the reads that stopped
early; report those as incomplete, then narrow the filters or raise the cap. The cap counts
results, not scanned data, so keep a narrow time window on log reads.
Keep the driver's read-only protections enabled when an operation is unavailable.

## Interpret the audited operation

Preserve event time, API surface/verb, kind, namespace, resource name, changed field/value,
actor, user agent and response status when present. Distinguish request payload from a
successful response and from later observed workload behavior. Interpret absent fields as
unknown; an audit request is not a complete resource snapshot.

For example, a successful Kubernetes PATCH to a StatefulSet's
`spec.template.metadata.annotations`, setting `kubectl.kubernetes.io/restartedAt` to a
timestamp, has a payload **consistent with a rollout restart**. Say so, then correlate the
pod delete/create and process-start records when available. A `kubectl` user agent does not
capture the exact CLI command or prove who initiated it beyond the recorded principal.
AWS CloudWatch can hold Kubernetes audit evidence; its storage location does not turn the
operation into an AWS infrastructure patch. Do not infer an image upgrade from a restart:
pre-restart image tag/digest, replacement requested tag, replacement running digest, and
deployed source revision are separate facts requiring their own evidence.
Even a successful restart sequence does not establish the incident's cause or which state
the restart cleared; those remain separate execution-evidence questions.

## Hand off and verify

Return the source record and retrievable query/result references with normalized event times,
resource identity, field changes, evidence identifiers and explicitly bounded interpretation.
Report Authoring (when supplied by the host) owns collection attribution and required
event coverage in reports; Diagramming Style (when supplied by the host) owns rendering.
Name these receiving owners in investigation plans as well as completed results; a list of
query steps without the report/graph handoff is incomplete. Do not leave material AWS
findings only in a tool transcript. Check that the handoff can
support the report's claims without a new search or an unstated account/timezone assumption.

An empty audit result does not cancel that handoff. Pass its exact negative scope to the
receiving owners alongside any relevant source-change evidence, keeping source merge time
separate from unverified apply time. Let those owners retain accurate source-event context
in the report and graphs; never relabel the merge as an observed Service PATCH.
