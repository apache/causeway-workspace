# Retire duplicate release instructions in Core

[Coordinated release roadmap](../README.md) · Step 9c · CAUSEWAY-4087

## When to proceed

Complete the [step 9 rehearsal](../coordinate-framework-and-app-releases/proposal.md) and at least one successful real coordinated release using the workspace.
Record the release version, workspace revision and public vote and publication evidence.
Resolve any gaps found during that release before removing instructions from Core.

## What changes

- Make the [versioned workspace guidance](../version-release-guidance/proposal.md) the authoritative operating procedure, including manual fallbacks, troubleshooting and recovery.
- Keep Core’s Committers’ Guide as the public entry point for release policy, manager responsibilities, onboarding, voting and independent verification of the signed source distribution.
  Provide a short getting-started section linking to the workspace README.
- Audit Antora navigation, anchors and incoming links before retiring duplicate instructions.
  Preserve shared prerequisites used by website maintenance and redirect old entry points to their replacements.
- Optionally evaluate including workspace guidance as an Antora content source so the website can display the same material without maintaining a second copy.

## Acceptance

A first-time release manager can start from Core and find the correct workspace instructions.
A voter can verify the release independently without installing the workspace.
Build the documentation and check navigation, retained anchors and website maintenance instructions.
Confirm that earlier releases still resolve their original pinned guidance.
