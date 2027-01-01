# Build from managed workspace checkouts

[Coordinated release roadmap](../README.md) · Step 3k · Workspace and build image

## Why

After `./build.sh update --apply`, the new pins are staged and the selected sources are on disk.
Plain `verify` still archives the previous workspace commit's pins.
The current reminder works around this by passing the new Core SHA to `--core`, which fetches the sources again.

The release workspace now manages a predictable host directory layout.
Use that layout for both verification and installation before [adding standalone applications](../integrate-standalone-starter-apps/proposal.md).
Today the image receives a tar stream for both operations.
Verification uses Git archives, while installation already has a staging command that reads a read-only mount and writes an archive.

## Proposed behaviour

- Make ordinary `./build.sh verify` and `./build.sh verify --viewer` build the clean, checked-out revisions.
  After applying a reviewed update, the same commands should work before and after the workspace commit.
  Drop the proposed `--staged` option.
  If the checkout disagrees with the staged selection, stop and show how to inspect the mismatch.
  Always resolve the viewer from the selected Core commit.
- Keep formal `release run` checks bound to the recorded candidate inputs and procedure.
  Reject mismatches before recording success and retain the [existing evidence and recovery rules](../../../changes/archive/2027-01-01-execute-release-checks/proposal.md).
  Report the actual source SHAs and image digest for every build.
- Preserve `--core SHA` for explicit replay and CI without initialised submodules.
  Keep the archive path for replay unless temporary checkouts prove simpler.
  Until the new behaviour ships, keep the explicit SHA in the post-apply reminder.

## Container design

Prefer read-only bind mounts of just the selected source directories under `/workspace/repos/`.
Reuse or adapt the image's staging logic to copy tracked inputs into a disposable writable build directory.
Exclude Git metadata, ignored build outputs, unselected modules, publishing clones and credentials.
Check that the copied inputs match the selected commits, including when files change during staging.

Direct writable mounts would simplify file access but allow Maven and frontend tools to change the host checkout.
Reserve deliberate source edits and credential mounts for [release preparation](../prepare-containerised-releases/proposal.md).
Use a fresh Maven repository for verification and share one initially empty repository across the install and consumer stages of a single [two-stage build](../orchestrate-two-stage-verification/proposal.md).
Keep independent verification of the extracted [release distribution](../coordinate-framework-and-app-releases/proposal.md).

## Acceptance

- Rehearse preview, apply, verify and commit with a changed Core and nested viewer.
  Show that both builds select the same new SHAs on either side of the workspace commit.
- Reject dirty or mismatched inputs and demonstrate that ignored files and previous build outputs cannot affect the build.
  Compare mounted and archived builds of identical commits on Linux and Docker Desktop for macOS, including elapsed time and host filesystem changes.
- Prove that candidate drift cannot produce passing release evidence and that explicit CI replay still works in a fresh clone.
- Update the image interface, workspace image lock, CLI help, post-apply guidance, tests and release-manager skill together.
  Preserve replay for existing pinned images.
