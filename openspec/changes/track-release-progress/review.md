# Independent review of track-release-progress

Reviewed workspace changes from `034aa9d` through `9c86c34`, including proposal `bb9a085`, implementation `33b0f99`, documentation and the manual pack.
The worktree and index were clean at the start of review.
The refresh began with a clean index and worktree and includes all four commits after `3c48a04`.
The baseline is the parent of the proposal and supplied committed workspace verification without release tracking.

## Regressions introduced by this change

No regressions found in existing launcher behaviour.

## Pre-existing defects

None identified in the affected paths.

## Verification and open questions

### P1 Resolve verification commands against the recorded candidate (resolved)

At `6b40fed`, the instructions in `procedures/release/procedure.yaml:169,182` named the recorded core revision but gave commands that used the workspace's current HEAD.
In a disposable fixture I started RC1, committed a changed core gitlink and inspected `release explain candidate.verify-core`.
The displayed SHA still identified RC1, while following the suggested command would select the changed gitlink at `scripts/verify.sh:70`.
The image selection also follows HEAD at `scripts/verify.sh:33`.
This risked recording manual success for the wrong inputs.

Resolved in `98b5da5` at `procedures/release/procedure.yaml:169,182` and `scripts/release/cli.py:161`.
Both scopes now identify the original workspace checkout and pass the recorded core SHA explicitly.
The expanded regression at `tests/test_release.py:203-216` and MT-3 in the manual pack cover changed gitlinks and image digests.
The recheck found no unresolved requirement gaps.

### Checks and scope

Strict OpenSpec validation, the 47-step comparison with the pinned guide, Bash syntax checks, the Ruby workflow suite and Git whitespace checks passed.
The original fixture reproduced the gap and an independent recheck of the fix confirmed both scopes retain the original workspace, core and digest after both pins changed.
All seven release tests passed during review, and I reran the expanded pin-change regression at `21701ff`.

### Setup and status refresh

The changes at `0ed542b`, `abe8f53`, `6e4ccc0` and `9c86c34` introduce no additional findings.
I checked automatic environment selection, the status table, full release record IDs and MT-6 in the revised manual pack.
At `9c86c34` all seven Python tests, the workspace integration suite, Ruby workflow checks, Bash syntax, guide comparison, strict change validation and Git whitespace checks passed.
A sandbox restriction prevented hardlinking the disposable clone, so I repeated the check with Git's no-hardlinks option.
Two offline runs of `./setup-release.sh` reused an existing isolated environment in a disposable clone whose path contained spaces.
The release help worked without activation and the clone remained clean.
A fresh package download was outside this offline recheck.
No public release, remote push or Docker build was attempted.
