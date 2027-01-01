# Independent review of track-release-progress

Reviewed workspace changes from `034aa9d` through `21701ff`, including proposal `bb9a085`, implementation `33b0f99`, documentation and the manual pack.
The worktree and index were clean at the start of review.
Only this untracked report remained during the final recheck.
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
I reviewed the recorded workspace integration results.
No public release, remote push or Docker build was attempted.
