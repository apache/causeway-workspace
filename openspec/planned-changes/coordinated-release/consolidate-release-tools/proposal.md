# Consolidate release tools in the build image

[Coordinated release roadmap](../README.md) · Step 3i-e · CAUSEWAY-4087

## Why

A release manager should be able to prepare and verify a candidate without maintaining separate Java, Node and documentation toolchains on the host.

## What changes

- Use the [3i-d audit](../check-release-prerequisites/proposal.md) to decide which tools to package, replace or retire.
  Check the Groovy licence report, jq, Pandoc, Antora, its extensions and the preview server against real commands.
- Extend the single build image with the required non-sensitive tools and commands.
  Update its diagnostics, publish a reviewed version and pin its digest in the workspace.
- Update workspace instructions and Core’s Committers’ Guide to distinguish host setup, container operations and remaining manual steps.
  Explain both the manual and workspace paths and keep the manual instructions available until [step 9c](../retire-duplicate-release-instructions/proposal.md).
- Leave credential mounts, signing, staging and publication to [8b](../prepare-containerised-releases/proposal.md) and later release work.

## Acceptance

Rehearse from a fresh workspace on a host with Bash, Git, Python and Docker, without host Java, Maven, Node or globally installed documentation tools.
Run the software check, Core and viewer verification, licence checks and a local documentation preview.
Record the commands, pinned image and results, including any remaining gaps.
Use no release credentials and make no external changes during the rehearsal.
