# Synthetic demo task preparation

`request.txt` is the sample request from `skills/demo.txt`, copied verbatim.
It is an offline test input, not a request to access the example providers.
`profile.json` is an approved synthetic profile; never refresh it from a workstation `.env`.

The explicit Slack channel replaces the different profile channel. Three weeks means
21 days in the task requirements and the scenario's historical-window override; the
stored profile retains its original channel and 14-day default. The exact alert URL,
resource ordering and output settings are checked in `expected-resources.md`.

The deterministic integration test invokes the real Profile Manager helper in a
temporary Git repository. It covers dry-run behavior, effective Resources, unchanged
profile bytes, ignored storage and missing-profile failure without task mutation.
It does not interpret natural language or prove editor behavior.

Profile Manager behavioral case 20 checks an agent preparing the draft from this
request. Open/Edit/Close/Execute cases 2 and 3 simulate the editor barrier and a missing
profile with an existing unsaved draft. They grade the agent's response, not a GUI.
Run those model evaluations through the opt-in Live Behavioral Evals workflow;
normal CI validates their plans without model calls. These fixtures do not validate
provider connectivity, investigation accuracy or publication.
