## MODIFIED Requirements

### Requirement: Local verification and independent adoption

Maintainers SHALL control local guidance and the choice of shared revision independently of other consumers.

#### Scenario: Choose applicable checks

- **WHEN** a contributor reads AGENTS.md
- **THEN** the instructions explain how to check documentation and exercise the workspace launcher against disposable repositories without release credentials or publication
- **AND** they distinguish those checks from later container builds and release operations
- **AND** ordinary workspace operations remain usable without an agent

#### Scenario: Repeat or defer a revision

- **WHEN** the pinned distribution is reapplied or a peer adopts a later revision
- **THEN** this checkout remains unchanged until its maintainer selects a different revision
- **AND** a shared update preserves local guidance
