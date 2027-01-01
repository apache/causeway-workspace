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

The CLI SHALL record only explicitly confirmed manual outcomes through `release done <step-id>` and automatically commit each successful transition locally.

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
