## Context

The core and viewer pilot established direct discovery under .agents/skills.
This is the first OpenSpec change for causeway-workspace.

## Goals / Non-Goals

Keep clones self-contained and let maintainers adopt updates independently.
Leave automation, publishing and release orchestration outside this change.

## Decisions

Pin [the reviewed source](https://github.com/apache/causeway-agent-skills/commit/55d9a3a451f65ca50c9bae48f88ee7e0e3ee1c59) in both consumers.
From the target root preview scripts/sync.sh with --revision and the full commit ID, then repeat with --apply after inspecting additions.
Omit --harness to avoid extra discovery paths.
Keep AGENTS.md outside the managed inventory so it can direct contributors to check the AsciiDoc placeholder and documentation without assuming a build or release command exists.

## Risks / Trade-offs

Global skills can mask missing files, so inspect resolved paths with isolated profiles.
Rehearse an update on disposable clones with a synthetic source commit and verify the deferred clone stays clean.
Review and revert adoption separately in each repository.
