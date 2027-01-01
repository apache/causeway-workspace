# release-checklist Specification

## Purpose

Help release managers track manual work, hand over a release branch and preserve the evidence for each candidate across vote outcomes.

## Requirements

### Requirement: Complete release procedure

The workspace SHALL define a versioned YAML checklist under `procedures/release/` covering prerequisites, preparation, candidate creation, verification, voting and both post-vote paths in the Committers’ Guide.

#### Scenario: Review the guide mapping

- **WHEN** a maintainer checks coverage against the five mapped guide chapters at the pinned core revision
- **THEN** every actionable section maps to a stable step ID and missing or obsolete mappings are reported
- **AND** checkout verification and staged source verification have separate completion records

#### Scenario: Reject an invalid procedure

- **WHEN** a definition contains duplicate IDs, unresolved dependencies, a cycle or executable shell content in place of a named operation
- **THEN** validation identifies the faulty definition and prevents progress writes

### Requirement: Confirmed release context

The workspace SHALL offer `./build.sh release start` through host Python and persist confirmed context and reviewed candidate inputs in YAML on a dedicated release branch.

#### Scenario: Start a milestone release

- **WHEN** the manager confirms 4.0.0-M3, 4.0.0-SNAPSHOT, RC1, an umbrella Jira key and their identity
- **THEN** the initial local commit records the procedure revision, shared context and RC1 input revisions including the image digest under `releases/4.0.0-M3/`
- **AND** subsequent instructions derive concrete branch names, tags and required arguments from the confirmed values

#### Scenario: Avoid accidental replacement

- **WHEN** the manager cancels, supplies invalid context or attempts to initialise an existing release
- **THEN** existing records and Git history are unchanged and an existing release can be inspected without re-entering its context

#### Scenario: Preserve ordinary workspace operations

- **WHEN** the host lacks the release YAML dependency
- **THEN** release commands explain how to install it and existing workspace operations retain their previous prerequisites

### Requirement: Read-only guidance and handover

The CLI SHALL expose `release status`, `release next` and `release explain <step-id>` with equivalent human-readable and versioned `--json` views.

#### Scenario: Resume in a second clone

- **WHEN** another committer checks out an explicitly pushed release branch without submodules, Docker, credentials or an agent
- **THEN** inspection reconstructs the active candidate, applicable steps, manual evidence and blockers from Git
- **AND** next identifies the first eligible step in procedure order or explains why none remains
- **AND** explain shows resolved inputs, prerequisites, instructions, approval guidance, expected evidence, recovery and the guide reference

#### Scenario: Inspect safely

- **WHEN** any inspection command runs in either output mode
- **THEN** it neither executes a step nor changes files, index, refs or external systems
- **AND** unavailable procedure history or an unknown step produces a diagnostic instead of a guessed result

### Requirement: Manual completion and scoped commits

The CLI SHALL record only explicitly confirmed manual outcomes through `release done [STEP]` or `release skip [STEP]` and automatically commit each successful transition locally.

#### Scenario: Checkpoint a manual step

- **WHEN** an operator completes an eligible step and provides the required permitted evidence
- **THEN** the record identifies the step, scope, operator, UTC time, manual mode, outcome and evidence
- **AND** the commit includes only the generated release records and preserves unrelated staged and unstaged work
- **AND** no push, tag change or publication occurs

#### Scenario: Protect the record

- **WHEN** prerequisites are unmet, the branch is wrong, managed files conflict, or required evidence is absent or contains credentials or raw logs
- **THEN** the CLI refuses completion without changing committed state or exposing sensitive values

#### Scenario: Retry after a failed commit

- **WHEN** committing a transition fails or an already completed step is submitted again
- **THEN** the CLI identifies the last committed state and a safe next action without duplicating progress or losing unrelated edits

#### Scenario: Skip a manual step

- **WHEN** a manager selects a ready manual step marked skippable by the pinned procedure, supplies a non-blank, single-line free-text reason and confirms the skip
- **THEN** the record identifies the skipped outcome and reason and dependent steps may proceed
- **AND** omitting the step selects the current step shown by `release next`

#### Scenario: Protect a mandatory step

- **WHEN** a manager attempts to skip an automated check, an external action or a manual step without skip permission
- **THEN** the CLI refuses the skip without changing progress

### Requirement: Independent candidate histories

The CLI SHALL preserve release-wide preparation and separate candidate-specific evidence, following only the path selected by an explicitly recorded vote outcome.

#### Scenario: Replace an unsuccessful candidate

- **WHEN** RC1 fails and the operator requests `release candidate next`
- **THEN** rollover waits for recorded cleanup and publication remains unavailable for RC1
- **AND** after cleanup a single local commit creates RC2 with applicable shared preparation retained and fresh verification, signing, staging and voting pending
- **AND** RC1 evidence and workspace tags remain intact

#### Scenario: Complete a successful candidate

- **WHEN** the manager records a successful vote with its required evidence
- **THEN** the checklist presents publication and follow-up steps, excludes failure cleanup and refuses candidate rollover
- **AND** later records leave the candidate tag unchanged

### Requirement: Verified execution

The CLI SHALL resolve `release run <step-id>` from the pinned checklist and execute only eligible software diagnostics, source inspection, core verification and combined viewer verification after displaying the planned operation and receiving confirmation.

#### Scenario: Verify selected inputs

- **WHEN** a manager runs an eligible check
- **THEN** the CLI checks software prerequisites, inspects the selected source objects or invokes the existing verification launcher with the recorded inputs
- **AND** it records success only after checking the result and required evidence against those inputs
- **AND** the record identifies the operation, actor, time, procedure revision, relevant pins and evidence without credentials or raw logs

#### Scenario: Reject a false success

- **WHEN** a check fails, the reported inputs differ or required test evidence is missing even with a zero exit code
- **THEN** the failure is visible, earlier valid checks remain available and dependent steps stay blocked
- **AND** manual completion cannot substitute for an automated check and checkout builds cannot satisfy staged ZIP verification

#### Scenario: Run the software check

- **WHEN** the manager confirms `./build.sh release run preparation.software` for a candidate using schema 3 or later
- **THEN** the runner records intent and uses the standalone probes for the selected candidate inputs
- **AND** success requires matching pins before and after execution and validated host, checkout and complete build and release tool results
- **AND** the manager can inspect the evidence without Docker or credentials

#### Scenario: Limit the meaning of a software pass

- **WHEN** the packaged GPG and SVN clients pass the software check
- **THEN** signing and publication approvals remain separate and no credentials are inspected or recorded

#### Scenario: Recover a failed software check

- **WHEN** the check fails or is interrupted
- **THEN** the pending attempt blocks progress until explicit recovery and a successful retry
- **AND** neither standalone diagnostics nor `release done preparation.software` can complete it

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

### Requirement: Candidate software readiness

The CLI SHALL require fresh software evidence for each candidate using schema 3 or later while preserving shared preparation and pinned legacy procedures.

#### Scenario: Refresh changed inputs

- **WHEN** the image or a source pin changes before freezing
- **THEN** human and JSON views report the affected software result as stale
- **AND** confirmed refresh requires another software pass before further preparation or candidate execution
- **AND** unaffected evidence remains available and the frozen candidate rules continue to apply

#### Scenario: Replace a candidate

- **WHEN** a failed vote has been cleaned up and the next candidate starts
- **THEN** software readiness is checked again before candidate work
- **AND** prior candidate results and shared signing, Maven and consensus records remain intact

#### Scenario: Resume an earlier release

- **WHEN** the procedure pinned at release start uses schema 1 or 2
- **THEN** the existing manual software step and recorded outcomes remain usable without an image diagnostic command
