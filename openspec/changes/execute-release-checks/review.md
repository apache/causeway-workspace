# Independent review of execute-release-checks

Baseline `682ee88`, reviewed through `bbdbf99`.
Scope covers the proposal, implementation, tests, README and rehearsal pack.
The worktree was clean on inspection.

## Regressions introduced by this change

No regressions found in existing manual release behaviour.

## Pre-existing defects

No pre-existing defects identified.

## Verification and open questions

### P2 Check refreshed Antora objects

At `scripts/release/checks.py:36-37,55-60` source inspection checks the Antora object but the dependency begins at website preparation.
At `scripts/release/cli.py:260-262` an Antora-only refresh therefore keeps the successful source inspection even if the new commit is unavailable.
Validate the replacement object before retaining that evidence or invalidate its check.
Test an unavailable Antora SHA after initial source inspection.

### P2 Match the image's viewer suite order

At `scripts/release/checks.py:67-71` the host expects manifest order.
The image's `src/main/docker/commands/evidence.py:73` groups node executions before Java modules.
A valid Java-first list causes rejection despite complete evidence.
Group expectations in image order and test a Java-first manifest.

Both gaps involve new functions absent at the baseline.
Compared the prior checklist design, main spec, changed CLI and tests against the verification launcher and sibling image source.
Ran `git diff --check 682ee88..bbdbf99` and `git diff --cached --check` successfully.
The coordinator reported passing offline suites.
I did not repeat the suites or exercise live Docker, staging or publication.
