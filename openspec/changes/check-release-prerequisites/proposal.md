## Why

The first release step asks a manager to confirm a Linux tool list even when Docker supplies the build tools.
[Step 3i-d](../../planned-changes/coordinated-release/README.md) gives managers a repeatable way to find and fix missing prerequisites before a long build.

## What Changes

- Audit the guide against the actual commands and identify the remaining manual tools for [3i-e](../../planned-changes/coordinated-release/consolidate-release-tools/proposal.md).
- Add `./build.sh doctor` for a read-only check of host tools, required checkouts and the exact image selected by the committed lock.
- Reuse the checks for `./build.sh release run preparation.software` in new procedures with confirmed execution, recovery and evidence tied to the checked inputs.
- Preserve existing manual procedures and make remaining manual work visible even on success.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `release-workspace` adds standalone diagnostics before a release exists.
- `release-checklist` adds confirmed software checks and rules for rechecking changed inputs.

## Impact

CAUSEWAY-4087 changes the workspace launcher, Python release tooling, procedure, image lock, tests and documentation.
Use one reviewed multi-platform digest for diagnostics and the 3i-e licence and documentation rehearsal.
The [build-image change](https://github.com/apache/causeway-build-image/tree/CAUSEWAY-4087-check-release-prerequisites/openspec/changes/check-release-prerequisites) packages the release tools and diagnostic command together.
No changes to Core CI, signing, Maven settings or publication are needed.
