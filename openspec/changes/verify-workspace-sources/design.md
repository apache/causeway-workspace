## Context

The workspace owns the image digest and core gitlink.
Core selects the nested viewer and supplies scripts/ci/viewer-tests.list.
The published image already implements causeway-build v1.

## Goals / Non-Goals

Reproduce committed inputs without host Maven, credentials, publication clones or core launcher dependencies.
Keep native development, the primary core pipeline and image unchanged.

## Decisions

Use initialized Git objects by default and read the digest from the workspace commit.
Ignore working edits and staged pin changes.
For CI and replay, accept an explicit full core commit and fetch just the selected objects from fixed Apache remotes into disposable bare repositories.
Print the selection and fetch the nested viewer only for combined verification.
Probe the pinned image and finish both archives before streaming them to the isolated verify command.
Keep logs outside source trees.

Resolve core main once per run and share it between scopes.
Run a non-cancelling matrix for pinned and main inputs with separate core and viewer results.
Collect summaries and per-attempt artifacts even on failure.
Use the same default-branch dispatch and schedule policy as the experimental core workflow.

## Risks / Trade-offs

Four fresh builds cost runner time but expose drift and keep failures independent.
A SHA unavailable from the public remote fails explicitly.
The workflow must land on workspace main for a hosted dispatch.
Keep the experimental core workflow until hosted success is recorded.
