# Audit release prerequisites and automate software checks

[Coordinated release roadmap](../README.md) · Step 3i-d · CAUSEWAY-4087

## Why

The Committers’ Guide assumes a release manager maintains a local build toolchain.
The workspace already uses a pinned container for Core and viewer verification.
Identify which tools each release command actually invokes and where it runs.

## What changes

- Map the guide’s prerequisites to their consumers, distinguishing host tools, image tools, remaining manual work and obsolete requirements.
- Add `./build.sh doctor` to check Bash, Git, Python and its release environment, Docker availability and architecture, the pinned image and the required checkouts.
  Respect workspaces initialised with `--no-publishing`.
- Have the image report and validate its own tool versions through a diagnostic command.
  Keep tool version requirements in the image and use the exact digest selected for the check.
- Reuse the diagnostics for `./build.sh release run preparation.software` with the existing approval, evidence and recovery rules.
  Preserve the procedure pinned by existing releases.
- Report which prerequisites remain manual until [3i-e](../consolidate-release-tools/proposal.md).
  Keep signing, Maven credentials and publication access outside this check.

## Acceptance

Run diagnostics before starting a release without writing checklist records or mounting credentials.
Show actionable fixes and return a nonzero status for missing required prerequisites.
Demonstrate a failed check, correction and successful retry in a disposable release.
Record success only for the inputs checked and handle image changes without silently reusing obsolete evidence.
