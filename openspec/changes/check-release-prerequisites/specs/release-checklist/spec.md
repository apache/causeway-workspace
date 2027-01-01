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

- **WHEN** the manager confirms `./build.sh release run preparation.software` for a new schema 3 candidate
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

## ADDED Requirements

### Requirement: Candidate software readiness

The CLI SHALL require fresh software evidence for each schema 3 candidate while preserving shared preparation and pinned legacy procedures.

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
