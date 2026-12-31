## Why

A fresh clone of apache/causeway-workspace lacks the reviewed workflow already used in core and the viewer.
Step 4a of [CAUSEWAY-4088](https://issues.apache.org/jira/browse/CAUSEWAY-4088) brings that workflow here with local verification instructions.

## What Changes

- Vendor the pilot files and notices at a recorded commit.
- Add local guidance so contributors can check the AsciiDoc placeholder and documentation without assuming a build or release command exists.
- Check discovery and independent updates alongside the other step 4a consumer.

## Capabilities

### New Capabilities

- `workspace-agent-skills` covers local discovery, verification and controlled updates.

### Modified Capabilities

None.

## Impact

Existing files and contributor commands stay unchanged.
OpenSpec is optional and its CLI is needed only for OpenSpec operations.
