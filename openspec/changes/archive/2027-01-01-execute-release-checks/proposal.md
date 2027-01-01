## Why

Step 3i-a records manual progress but cannot prove which builds succeeded or warn when a candidate changes.
Step 3i-b of [CAUSEWAY-4087](https://issues.apache.org/jira/browse/CAUSEWAY-4087) makes those results reproducible and guides recovery after interruptions.

## What Changes

- Add `./build.sh release run <step-id>` for source inspection, core verification and combined viewer verification.
  Show resolved inputs and use the existing pinned image interface.
- Record verified outcomes and input identities, expose stale dependencies and preserve earlier evidence when refreshing a candidate.
- Protect frozen candidates and require explicit approval before manual external operations.
  Keep staged ZIP verification, signing, deployment, voting, Jira, site changes and publication in human hands.

## Capabilities

### Modified Capabilities

- `release-checklist` adds checked execution, evidence, approval and recovery transitions to the existing local record model.

## Impact

Only apache/causeway-workspace changes.
The existing verification launcher, image and primary CI contracts remain in place.
No new deployment credentials, service clients or agent are required.
