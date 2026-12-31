## ADDED Requirements

### Requirement: Committed verification

The launcher SHALL verify committed sources with the workspace commit's image digest and the causeway-build v1 interface without invoking core's launcher or mounting host state.

#### Scenario: Verify core

- **WHEN** the operator runs `./build.sh verify`
- **THEN** only the pinned core archive is supplied, without requiring a viewer checkout or including local edits

#### Scenario: Verify the selected viewer

- **WHEN** the operator adds `--viewer`
- **THEN** the archive includes exactly the viewer selected by the chosen core under viewers/webcomponents and core supplies the test expectations

#### Scenario: Replay a hosted input

- **WHEN** verification specifies `--core` with a full commit ID
- **THEN** disposable repositories provide that core and any requested nested input without moving workspace pins

#### Scenario: Detect failure

- **WHEN** input acquisition, archiving, interface checks or the container fail
- **THEN** the launcher reports failure and retains available diagnostics without starting a build on incomplete inputs

### Requirement: Hosted comparisons

Workspace CI SHALL offer manual and scheduled default-branch verification without publication credentials, shared caches or pull request triggers.

#### Scenario: Compare candidates and development

- **WHEN** the workflow runs
- **THEN** separate core and combined jobs exercise both workspace pins and a shared resolution of current core main using the event workspace revision

#### Scenario: Preserve evidence on viewer failure

- **WHEN** viewer acquisition or tests fail
- **THEN** core results remain independent and each scope retains its available inputs, elapsed time, outcome, toolchain, reactor and test evidence and diagnostic log
