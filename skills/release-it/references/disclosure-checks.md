# Local and CI disclosure coverage

Apply the receiving repository's documented disclosure command and required checks. Keep
local pre-upload coverage separate from CI coverage; neither can stand in for the other.

When its local command explicitly supports a public-policy-only scan if private fingerprints
are absent, run that documented path and report its coverage honestly. A missing optional
local fingerprint file is not a release prerequisite. Do not ask for a JSON path, export
an Actions secret, or create/install a local fingerprint file merely to make release proceed.
An existing approved local environment value or external file can add private coverage;
preserve it and never print its value.

If that host requires private institutional coverage in GitHub Actions, verify the configured
secret scope through metadata only and require successful private disclosure and secret
checks on the exact reviewed PR head and pushed release tag/SHA. A local public-only pass
does not establish private coverage. Never substitute placeholders or remove a required gate.
Repair missing CI configuration only through the caller-authorized setup workflow; do not
retrieve plaintext or force a local copy as a fallback. If the host explicitly requires local
private coverage too, retain that requirement and report the exact missing prerequisite.

When the host requires local private coverage before anything reaches the remote and names a
promotion path for agents without the private files, such as a private staging repository
whose protected workflow runs the host's trusted scanners with private fingerprints before
pushing the exact SHA, push only through that path and verify the promoted branch head equals
the reviewed SHA. Without such a path, report the missing local prerequisite and stop before
pushing.

A real scan failure is separate from a missing optional local file: inspect the reported rule
without exposing matched values, fix the actual issue through normal review, and rerun the
same required checks. A known public-address exception must be exact and source-verified;
it never exempts unrelated addresses or the surrounding scan.
