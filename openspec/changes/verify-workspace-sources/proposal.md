## Why

Release managers need to verify the exact workspace candidate and detect incompatibilities on core main even when the candidate is older.
Step 3h of CAUSEWAY-4087 requires evidence from workspace CI before retiring the experimental core workflow.

## What Changes

- Add committed core and combined viewer verification to the host launcher using the workspace image lock.
- Run both scopes against workspace pins and current core main in independent manual and scheduled CI jobs.
- Preserve revisions, tool versions, test results and failure logs.

## Capabilities

### Modified Capabilities

- `release-workspace` gains container verification alongside the existing host commands.

## Impact

This change affects apache/causeway-workspace only.
It consumes the existing causeway-build v1 interface.
A follow-up in apache/causeway depends on successful workspace CI and will retire the old launcher and experimental workflow while preserving primary CI and native development.
