## ADDED Requirements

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
