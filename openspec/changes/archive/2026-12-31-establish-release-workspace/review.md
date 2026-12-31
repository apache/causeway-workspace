# Independent review of establish-release-workspace

Reviewed `d1d0184..08d9083` including the proposal, implementation, guidance and manual tests.
Only this untracked review was present during recheck and `d1d0184` is the parent of proposal `38cdaae`.
The baseline had shared skills and a placeholder README without a workspace launcher.

## Regressions introduced by this change

No regressions in existing behaviour found.

## Pre-existing defects

None identified.

## Verification and open questions

### P1 Check retained submodule origins before reactivation

At `e709098` in `scripts/workspace.sh:190-194`, init called Git before checking the origin of a previously deinitialised submodule.
In a disposable fixture I changed the Antora origin to an unexpected URL, ran `git submodule deinit -- repos/causeway-antora` and repeated `./build.sh init --no-publishing`.
Git restored the working checkout before the launcher rejected its origin.
A missing pin could also cause a fetch from that retained remote.
Resolved by `219bde4` in `scripts/workspace.sh:188-209`.
I independently repeated the failure for Antora and the nested viewer at `08d9083`.
Both attempts refused the retained origin and left the respective checkout absent.
The updated suite also confirms successful initialisation after restoring the expected Antora origin.

### P2 Include untracked files consistently in status

At `e709098` in `scripts/workspace.sh:139` and `scripts/workspace.sh:154`, status inherited the user's untracked file display preference.
With `status.showUntrackedFiles=no` on the viewer, I added an untracked draft and saw a clean viewer in status while update correctly rejected it.
Resolved by `219bde4` with explicit `--untracked-files=normal` at both locations.
The updated suite verifies both workspace and viewer drafts and my independent probe confirmed the viewer draft appeared at `08d9083`.

### Checks and limits

The offline integration suite, individual Bash syntax checks, help, Maven offline validation, strict OpenSpec validation and Git whitespace checks passed.
The two additional disposable fixture probes above exposed gaps in new requirements introduced with the launcher at `56c1ff9`.
Both gaps are resolved and no open findings remain.
I reran the suite, syntax checks for changed scripts, strict validation and Git whitespace checks at `08d9083`.
An initial probe invocation used the wrong script directory and was corrected before collecting results.
Live network operations, actual release inputs, interactive IntelliJ import, container execution and publication were outside this review.
