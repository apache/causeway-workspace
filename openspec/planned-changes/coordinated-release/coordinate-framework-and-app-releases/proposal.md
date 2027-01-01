# Coordinate releases and verify the source distribution

[Coordinated release roadmap](../README.md) · Step 9 · Workspace, image, six software repositories and site

## Why

Release managers need a repeatable way to release the framework, viewer and four apps together without exposing unfinished candidates to starter users.

## What Changes

- Automate the [checklist](../../../changes/archive/2027-01-01-track-release-progress/proposal.md) progressively and retain manual fallbacks.
- Extend the [workspace guidance](../version-release-guidance/proposal.md) and verification script with a resumable preparation procedure recording starting revisions, candidate commits and pins.
- Update explicit project, parent, BOM and dependency versions in each repository and verify effective versions.
- Commit the viewer first, then update the viewer gitlink and versions in core and prepare the four application commits.
- Confirm all candidate commits are retrievable before tagging the workspace with the core, application and Antora pins, image digest and candidate metadata.
- Drive preparation, staging, vote material, approved publication and next-snapshot updates through resumable image commands with explicit checkpoints.
- Assemble the signed source archive from core, its nested viewer and the four pinned apps, checking licences, notices, generated outputs and absent or dirty submodules.
- Stage framework and viewer artifacts and verify apps against staged artifacts separately from the source build.
- Keep app deployment disabled unless separately agreed.
- After approval and artifact availability, tag the corresponding commits, advance stable app branches and reset development versions and pins.
- Generate the site with the pinned `repos/causeway-antora/build/ui-bundle.zip` in place of mutable branch URLs.
  Resolve and record historical documentation revisions used by the playbook.
- Preview in the separate `asf-staging` checkout and publish to `asf-site` only after approval, preserving `content/schema` and `content/versions`.
- Record both site revisions before and after publication and retain recovery evidence outside the disposable workspace.
- Document retry and abandoned candidate handling without moving candidate or approved tags.

## Acceptance

Rehearse the complete coordinated release from the pinned workspace guidance, including a failed candidate, retry and site recovery without changing production.
Compare the steps with Core’s manual procedure and resolve omissions before using the workspace for a real release.
Keep the manual procedure available until [step 9c](../retire-duplicate-release-instructions/proposal.md).
Recreate the candidate from its tagged workspace and recursive pins in a second host checkout.
Extract the archive outside Git, run both build stages and test all four apps.
Verify the released starter commits work unchanged using public artifacts before advancing the advertised branches.
