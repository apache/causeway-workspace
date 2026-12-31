# workspace-agent-skills Specification

## Purpose

Provide shared OpenSpec skills in a fresh clone while keeping project verification and update decisions local.

## Requirements

### Requirement: Standalone skill discovery

A causeway-workspace clone SHALL include the nine pilot skills, standards, resources, notices and source lock as ordinary files.

#### Scenario: Start a clean session

- **WHEN** a contributor starts Codex or Pi at the clone root without global Causeway skills
- **THEN** each shared skill appears once with a local source path and local workflow references resolve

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
