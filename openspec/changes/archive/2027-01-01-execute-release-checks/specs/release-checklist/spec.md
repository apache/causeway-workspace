## ADDED Requirements

### Requirement: Verified execution

The CLI SHALL resolve `release run <step-id>` from the pinned checklist and execute only eligible source inspection, core verification and combined viewer verification after displaying the planned operation and receiving confirmation.

#### Scenario: Verify selected inputs

- **WHEN** a manager runs an eligible check
- **THEN** the CLI inspects the selected source objects or invokes the existing verification launcher with the recorded inputs
- **AND** it records success only after checking the result and required evidence against those inputs
- **AND** the record identifies the operation, actor, time, procedure revision, relevant pins and evidence without credentials or raw logs

#### Scenario: Reject a false success

- **WHEN** a check fails, the reported inputs differ or required test evidence is missing even with a zero exit code
- **THEN** the failure is visible, earlier valid checks remain available and dependent steps stay blocked
- **AND** manual completion cannot substitute for an automated check and checkout builds cannot satisfy staged ZIP verification

### Requirement: Input changes and immutable candidates

The CLI SHALL expose stale steps and their dependants on committed input changes, preserve historical evidence and protect frozen candidates.

#### Scenario: Recheck before freezing

- **WHEN** the core gitlink changes after both checks pass
- **THEN** both builds appear stale in human and JSON views and consensus remains complete
- **AND** an explicit refresh retains unaffected work and enables fresh checks against the new inputs

#### Scenario: Replace a frozen candidate

- **WHEN** inputs change after a candidate tag or vote call
- **THEN** the CLI refuses to retarget that candidate and explains how to continue against the original selection or create a new attempt after cleanup
- **AND** the new candidate retains shared preparation and the previous records and tags remain intact

### Requirement: Approval and recovery

The CLI SHALL require explicit approval for each manual external write and preserve unresolved intent across interruptions without performing external writes.

#### Scenario: Protect publication

- **WHEN** a publication step lacks a confirmed successful vote, prerequisite or step-specific approval
- **THEN** completion is refused and no publication occurs
- **AND** a failed vote exposes only the cleanup path for that outcome

#### Scenario: Reconcile an interruption

- **WHEN** an operator resumes an interrupted check or an approved action whose external effect is uncertain
- **THEN** inspection reports the unresolved action and recovery instructions
- **AND** the operator must confirm the existing result or reconcile the attempt before retrying without automatically repeating the action
