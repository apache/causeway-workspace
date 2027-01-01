# Independent review of execute-release-checks

Baseline `682ee88`, reviewed through `850a759` after initial review at `bbdbf99`.
Scope covers the proposal, implementation, tests, README and rehearsal pack.
The worktree was clean on inspection.

## Regressions introduced by this change

No regressions found in existing manual release behaviour.

## Pre-existing defects

No pre-existing defects identified.

## Verification and open questions

No open requirement gaps remain.
The two original findings below refer to the initial revision.

### P2 Check refreshed Antora objects (resolved)

At `scripts/release/checks.py:36-37,55-60` source inspection checks the Antora object but the dependency begins at website preparation.
At `scripts/release/cli.py:260-262` an Antora-only refresh therefore keeps the successful source inspection even if the new commit is unavailable.
Validate the replacement object before retaining that evidence or invalidate its check.
Test an unavailable Antora SHA after initial source inspection.

Resolved in `b3d63dc` at `scripts/release/cli.py:260-262` by checking the changed object before preserving source evidence.
The regression fixture at `tests/test_release.py:235-247` checks rejected and successful replacements.

### P2 Match the image's viewer suite order (resolved)

At `scripts/release/checks.py:67-71` the host expects manifest order.
The image's `src/main/docker/commands/evidence.py:73` groups node executions before Java modules.
A valid Java-first list causes rejection despite complete evidence.
Group expectations in image order and test a Java-first manifest.

Resolved in `b3d63dc` at `scripts/release/checks.py:72-78` by grouping and validating suites in image order.
The fixture at `tests/test_release.py:105` lists Java first and exercises Node-first output.

### Verification scope

Both gaps involve new functions absent at the baseline.
Compared the prior checklist design, main spec, changed CLI and tests against the verification launcher and sibling image source.
Ran `git diff --check 682ee88..850a759` and `git diff --cached --check` successfully.
I checked MT-5 against both regression fixtures.
The coordinator reported passing offline suites and focused reruns.
I did not repeat the suites or exercise live Docker, staging or publication.
