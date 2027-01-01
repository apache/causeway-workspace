# Integrate licence checks and documentation preview

[Coordinated release roadmap](../README.md) · Step 3i-e · CAUSEWAY-4087

## Why

A release manager should be able to prepare and verify a candidate without maintaining separate Java, Node and documentation toolchains on the host.

## What changes

- Use the [3i-d toolchain](../../../changes/archive/2027-01-01-check-release-prerequisites/proposal.md) at the digest already pinned in the workspace.
- Run Maven licence collection and the Groovy missing-licence report against the actual project from the workspace.
- Exercise configuration generation with Groovy and Pandoc, build the site with Antora and Kroki and provide a local preview using serve.
  Verify that the generated configuration pages exist so skipped generation cannot pass silently.
- Update workspace instructions and Core’s Committers’ Guide to distinguish host setup, container operations and remaining manual steps.
  Explain both the manual and workspace paths and keep the manual instructions available until [step 9c](../retire-duplicate-release-instructions/proposal.md).
- Leave credential mounts, signing, staging and publication to [8b](../prepare-containerised-releases/proposal.md) and later release work.

## Acceptance

Rehearse from a fresh workspace on a host with Bash, Git, Python and Docker, without host Java, Maven, Node or globally installed documentation tools.
Run the software check, Core and viewer verification, licence checks and a local documentation preview.
Confirm the digest matches 3i-d and record the commands, outputs and remaining gaps.
No second image publication is planned.
Use no release credentials and make no external changes during the rehearsal.
