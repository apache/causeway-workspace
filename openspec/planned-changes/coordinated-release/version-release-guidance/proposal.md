# Version release guidance with the checklist

[Coordinated release roadmap](../README.md) · Step 3i-f · CAUSEWAY-4087

## Why

A release manager resuming a candidate needs instructions that match the procedure selected when the release began.
Today the checklist refers to headings in five Core chapters, and `release check-guide` checks headings alone.

## What changes

- Import the operational parts of Core’s guide into `procedures/release/guidance/` as AsciiDoc, recording the source revision and preserving attribution.
  Cover preparation, cutting a candidate, managing the vote and both post-vote paths.
  Link to Core for policy and independent voter checks.
- Keep sequencing, dependencies, execution modes and evidence rules in `procedure.yaml`.
  Give each step a stable guidance reference and keep the instructions in the same pinned procedure tree.
- Have `release next` point to the relevant section and `release explain` show its guidance in the terminal.
  Resolve references for new releases from the recorded workspace revision, including after handover or a change of candidate.
  Preserve machine-readable output for [step 3j](../assist-release-managers/proposal.md).
- Extend `release check-guide` to validate the selected procedure and its matching guidance together.
  Check the current draft before release start and the pinned procedure when resuming a release.
  Retain Core links and heading checks for older procedures using their recorded Core revision.
- Leave Core’s manual path available through [step 9c](../retire-duplicate-release-instructions/proposal.md).
  Track changes affecting both paths during the transition.

## Acceptance

Check every step for a resolvable reference, including steps on both vote paths.
Reject missing sections, missing manual instructions, missing descriptions of automated actions and absent recovery guidance where required.
Review the content against the original chapters for accuracy and test the checks with deliberately broken examples.
Resume both an older Core-backed release and a new workspace-backed release after changing the working copy of the guidance.
Confirm that each still shows its original instructions and that a second clone can follow the same steps without an agent.
