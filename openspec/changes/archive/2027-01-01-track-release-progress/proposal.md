## Why

A release manager returning to a candidate after a vote needs to know which work is complete, which evidence belongs to this attempt and what another committer can safely do next.
Step 3i-a of [CAUSEWAY-4087](https://issues.apache.org/jira/browse/CAUSEWAY-4087) makes that information recoverable from a workspace release branch.

## What Changes

- Define the authoritative checklist in versioned YAML under `procedures/release/`, covering all five release chapters of the Committers’ Guide and both vote outcomes.
- Add `./build.sh release start`, `status`, `next`, `explain`, `done` and `candidate next`.
  Confirm the release context once and resolve instructions from that context and the reviewed workspace inputs.
  Provide read-only JSON views for the future release skill.
- Store non-sensitive YAML records under `releases/<version>/` with release-wide preparation and separate candidate histories.
  Commit progress locally on the workspace release branch, leaving pushes explicit.
- Preserve unsuccessful candidates and immutable workspace tags while starting a fresh attempt after cleanup.

## Capabilities

### New Capabilities

- `release-checklist` covers procedure definitions, guided manual completion, local history, handover and candidate transitions.

### Modified Capabilities

None.
Existing workspace commands keep their current selection, commit and verification behaviour.

## Impact

The workspace gains a host Python CLI and a YAML parser dependency for release commands only.
The Committers’ Guide remains the explanatory reference and current release procedures remain usable during transition.
This change records manual work, including results from separately run tools.
Step 3i-b adds execution, automated evidence checks, invalidation and approval enforcement.
Step 3j adds conversational assistance.
No change to the image, core build, CI or publication services is required.
