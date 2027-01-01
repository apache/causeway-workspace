## Context

The release checklist already pins a procedure tree and records preparation separately from candidate work.
The workspace verify command selects the image from its commit, reads committed archives and returns the image's exit status.
The image enforces viewer expectations from core.

## Goals / Non-Goals

Make pass, failure, stale evidence and interrupted operations distinguishable after handover.
Only local Git inspection and verification can run automatically.
External operations remain manual and credentials stay outside the process.

## Decisions

### Use a fixed set of operations

Declare automated source inspection and both verification scopes in a new procedure revision.
Bind each ID to an allowlisted operation, never arbitrary YAML commands.
Keep the original manual procedure readable and usable for existing rehearsal branches.
Display the chosen operation and inputs before confirmation.
Inspect recorded Git objects locally and call the existing workspace verification command with the exact core SHA.
Require success, matching input banner, final Maven success and the complete expected viewer confirmation when selected.
Retain only structured evidence in Git.
Keep diagnostic logs local.
A second build implementation would duplicate the image contract.

### Track inputs and their dependencies

Use the pinned procedure tree, candidate ID, core, nested viewer, Antora and image digest as input identities.
Bind deployment and staged ZIP checks to the staging identifier and require independent manual verification of that distribution.
Compare committed pins during inspection without requiring populated submodules.
A core change invalidates source selection and downstream work.
Antora changes affect website work and dependants, while an image change affects verification and dependants.
Use dependency edges to propagate staleness and retain unaffected work.
Require an explicit confirmed candidate refresh to capture changed inputs before continuing.
Preserve superseded evidence in Git history.
Block refresh after tagging or a vote call.
Keep failed-candidate cleanup attached to the original inputs and use candidate next for replacements.
The existing procedure remains pinned throughout a release.

### Persist intent before execution

Use scoped local commits for started, failed, approved and reconciled states so another clone can diagnose interrupted operations.
A failed check never unlocks its dependants.
An unresolved attempt requires checking the existing effects before clearing it for retry.
Use explicit manual approval per external step, including deployment and publication.
Document that the CLI controls checklist transitions and cannot police actions performed outside it.
Only an explicit successful vote with evidence opens the publication path.

## Risks / Trade-offs

Local progress commits add history but avoid automatic replay after interruption.
Use disposable repositories, simulated Docker outcomes and a local comparison with the pinned guide.
Keep the release procedure and build image independently versioned.
