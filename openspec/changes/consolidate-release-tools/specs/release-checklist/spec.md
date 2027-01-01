## MODIFIED Requirements

### Requirement: Verified execution

The CLI SHALL resolve `release run [STEP]` from the pinned checklist and execute only eligible software diagnostics, source inspection, licence checks, documentation generation, core verification and combined viewer verification after displaying the planned operation and receiving confirmation.

#### Scenario: Verify selected inputs

- **WHEN** a manager runs an eligible check
- **THEN** the CLI checks software prerequisites, inspects the selected source objects, collects licence reports, generates a site or invokes the existing verification launcher with the recorded inputs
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

#### Scenario: Observe a long build

- **WHEN** the manager runs a candidate build
- **THEN** the CLI shows the selected step, progress, local log location and outcome without streaming the full Maven transcript by default
- **AND** incomplete evidence or a nonzero exit still prevents success and identifies the recovery command

## ADDED Requirements

### Requirement: Candidate licence and documentation checks

For new schema 5 candidates the workspace SHALL run licence and documentation checks in the pinned image using committed inputs without release credentials or changes to source checkouts.
Older procedures SHALL retain their manual steps.

#### Scenario: Review licence evidence

- **WHEN** the manager confirms `candidate.licences`
- **THEN** RAT, Maven dependency licence collection and Core's Groovy report run on fresh sources
- **AND** missing reports, failed commands and unresolved findings prevent a passing check

#### Scenario: Preview documentation

- **WHEN** the manager confirms `candidate.website`
- **THEN** Groovy and Pandoc regenerate configuration pages and Antora builds a site using Kroki and the pinned UI
- **AND** missing generated pages or missing site output prevent success
- **AND** the manager can serve the result on loopback without deploying it

#### Scenario: Refresh the candidate

- **WHEN** inputs change
- **THEN** the CLI invalidates affected evidence and dependent steps while preserving independent results
