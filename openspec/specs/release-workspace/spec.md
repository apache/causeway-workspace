# release-workspace Specification

## Purpose

Help release managers assemble, inspect and update pinned Causeway sources in a dedicated host workspace and reproduce a candidate from its tag.

## Requirements

### Requirement: Reproducible host workspace

The workspace SHALL pin core and Antora as direct Git submodules, follow core's nested viewer gitlink and record a reviewed image digest in `build-image.lock`.
The host launcher SHALL support workspace management without Docker or a configured release account.

#### Scenario: Initialise the complete workspace

- **WHEN** a release manager runs `./build.sh init` in a fresh workspace
- **THEN** core and Antora are checked out at the workspace commits under `repos/causeway` and `repos/causeway-antora`
- **AND** `repos/causeway/viewers/webcomponents` matches the selected core commit even if a newer viewer is available
- **AND** two independent ignored clones of causeway-site use `publishing/causeway-site-staging` on `asf-staging` and `publishing/causeway-site-production` on `asf-site`
- **AND** repeating init leaves those revisions and the workspace index unchanged

#### Scenario: Reproduce an older candidate without publishing repositories

- **WHEN** development branches have advanced and a reviewer runs `./build.sh init --no-publishing` in a second clone at a previous workspace tag
- **THEN** the recursive source commits and image digest match that tag
- **AND** the command neither contacts site remotes nor creates, changes or removes publishing checkouts
- **AND** a subsequent default init can add missing site clones without advancing source pins

#### Scenario: Import and retain release records

- **WHEN** the workspace is opened before initialisation
- **THEN** its packaging-only Maven POM needs no child checkout and starts no application build
- **AND** disposable outputs are ignored while non-sensitive procedure definitions and release records remain trackable

### Requirement: Local status

The launcher SHALL report committed and checked-out revisions, commit age and upstream distance using cached references by default.

#### Scenario: Inspect incomplete or changed inputs

- **WHEN** the operator runs `./build.sh status` offline
- **THEN** it works without contacting remotes or modifying checkouts and identifies missing sources, checked-out and expected commits, staged pin changes, local edits and branch or detached state
- **AND** it distinguishes absent publishing clones from missing required inputs and reports the locked image or an invalid lock

#### Scenario: Refresh upstream comparisons

- **WHEN** the operator runs `./build.sh status --fetch`
- **THEN** the launcher refreshes the selected remote-tracking branches for existing checkouts without moving checkouts, staging pins or changing the update plan
- **AND** viewer freshness is informational because Core selects its revision

### Requirement: Deliberate updates

The launcher SHALL separate discovery of upstream revisions from changing working checkouts and leave commits, tags and publication under operator control.

#### Scenario: Preview development revisions

- **WHEN** the operator runs `./build.sh update`
- **THEN** it reports current and proposed direct revisions from configured development branches and derives the proposed nested viewer from core
- **AND** it records the preview locally without moving checked-out revisions, staging files or touching publishing clones

#### Scenario: Apply the reviewed selection

- **WHEN** the operator runs `./build.sh update --apply` on a workspace branch with an unchanged valid preview
- **THEN** only the selected source checkouts advance to the reviewed inputs including the viewer selected by core
- **AND** only changed direct pins are staged after all checkouts succeed, preserving unrelated work
- **AND** no source branch, candidate tag, image lock or remote is advanced by the command

#### Scenario: Reject a stale or unsafe selection

- **WHEN** there is no matching preview, a target has moved, a direct update diverges or the workspace is detached at a tag
- **THEN** apply fails before moving any checkout and explains how to prepare a valid selection

### Requirement: Safe recovery

The launcher SHALL preserve local work, avoid unintended filesystem or network destinations and report actionable recovery instructions.

#### Scenario: Detect unsafe state

- **WHEN** an affected checkout has unexpected edits, local-only commits, a conflicting index, a wrong remote or branch, an unsafe path or an unavailable required object
- **THEN** the launcher identifies the affected path and reason before changing existing checkouts
- **AND** it preserves staged, unstaged and untracked work without reset, deletion or automatic cleanup

#### Scenario: Resume after interruption

- **WHEN** initialisation or an update stops after only some checkouts complete
- **THEN** a retry can reuse completed work whose state still matches the intended operation
- **AND** an unexpected partial directory or subsequent edit is preserved and reported for manual recovery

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

### Requirement: Standalone prerequisite diagnostics

The workspace SHALL provide `./build.sh doctor` before release creation, reporting host, checkout and image readiness with a nonzero exit for any failed or unverifiable required check.

#### Scenario: Check a workspace without publishing clones

- **WHEN** a manager runs doctor after setup and `init --no-publishing` with the required repositories and compatible cached image
- **THEN** the report identifies host tools, Python environment, Core, nested viewer, Antora, Docker platform, committed image digest and image tool results
- **AND** absent site clones are optional and remaining manual prerequisites are identified separately
- **AND** the command succeeds without modifying Git, checkouts or release records

#### Scenario: Detect a partial toolchain

- **WHEN** the image reports overall success but omits or fails a required build or release tool
- **THEN** the command identifies the affected tool and fails without installing replacements or requesting credentials

#### Scenario: Diagnose incomplete setup

- **WHEN** the release environment is missing, a pinned source is unavailable or Docker cannot run the selected image
- **THEN** diagnostics report actionable remedies, continue independent checks and identify skipped probes
- **AND** no installation, network fetch, checkout update or automatic image substitution occurs

#### Scenario: Verify the selected image

- **WHEN** the launcher checks the committed digest
- **THEN** it runs the diagnostic command offline without credentials or host mounts
- **AND** a missing image, unsupported platform or command, mismatched architecture, timeout, invalid report or failing exit prevents success
