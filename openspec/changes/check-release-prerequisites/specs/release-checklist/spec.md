## MODIFIED Requirements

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

## ADDED Requirements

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
