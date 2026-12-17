# Post-incident review integration

This is the Investigation Skills host adapter. The portable
[Post-Incident Review](../../post-incident-review/SKILL.md) skill ships its own
questionnaire, editor helper, inspection helper, and evidence contracts.

## Artifact routing

Route the PIR-specific open/init/edit commands to Post-Incident Review. For
generic edit and publish commands, identify the exact TASK and report through
their saved ownership and artifact links. An investigation cited by a PIR
remains an evidence input. If the active artifact is unclear, resolve it
before doing any work that depends on its kind.

Use this repository root for relative investigation input references. An absolute
path outside it requires an authorized source root. For Bitbucket, use the
host's [Rovo Dev MCP](../../rovo-dev-mcp/SKILL.md) read procedures and the
[artifact input contract](../../post-incident-review/references/investigation-inputs.md).
Read only the supplied package or files and material references needed for the PIR.

## Resolve distinct destinations

- **Investigation.** Use the existing [Publish It destination contract](../../publish-it/SKILL.md#destinations).
  Configure endpoint A on the investigation's resource profile and load it into
  its TASK. This route continues to use the investigation TASK's saved Publish
  entries and explicit request overrides.
- **Post-incident review.** Apply the [incident publication handoff](../../post-incident-review/references/publication-handoff.md).
  For a new publication with neither an explicit nor a saved PIR destination,
  use endpoint B from `PROFILE__POST_INCIDENT_REVIEW__PUBLISH`. Resolve the
  ordered list via [Profile Manager](../../profile-manager/SKILL.md):

  ```bash
  (
    set -o pipefail
    python3 -B skills/profile-manager/scripts/profile_env.py --repository-root . \
      render --profile post-incident-review | awk '/^- Publish: /'
  )
  ```

  An empty or invalid result blocks this route pending an explicit destination or
  profile repair. Confirm the actual list and audience, then hand only those
  destinations to Publish It. Treat saved PIR entries inherited from an
  investigation as ambiguous unless their PIR scope is established. A
  revision targets its verified existing page ID and current revision.

## Carrying the skill

Select `post-incident-review` from the Investigation Skills Skill Sync catalog
at a verified release. Keep version selection and checks in the receiving
repository. The package has no mandatory sibling or host files. Receivers
supply their authorized evidence access and output tools as needed and may
route through their existing editor and publisher. A host may configure its own
PIR publication profile. The package itself carries no credential, env store,
destination, or host adapter.

If a receiving repository already owns a local skill with that name, reconcile
its changes before adopting the canonical package. Preview the release and
commit and verify the lock after adoption. Keep host-specific paths, profiles,
and routing outside the carried package.
