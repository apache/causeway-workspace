# Independent review of check-release-prerequisites

Reviewed the workspace change from `3ed187c` through `b1af7e2` on `CAUSEWAY-4087-check-release-prerequisites`.
The worktree was clean before review.
Scope included the launcher, pinned procedure and image, diagnostics, candidate evidence, legacy procedures, tests and manual instructions.

## Regressions introduced by this change

No regressions found in existing behaviour.

## Pre-existing defects

No findings.

## Verification and open questions

### P2 — Reject malformed committed image locks during diagnosis

The new standalone check at `scripts/release/doctor.py:173` reads the lock through `read()`, which strips surrounding whitespace at line 45 before validation.
In a disposable rehearsal, I committed a single leading space before the valid image reference.
With simulated Docker responses, `./build.sh doctor` reported a valid image and exited zero, but `./build.sh release start` then failed with `Invalid image digest`.
This misses the new requirement to check the exact committed input before creating a release.
Preserve non-newline whitespace as `scripts/release/records.py:34-38` does and add a committed malformed-lock regression to the standalone tests.

Strict change validation, Git whitespace checks, Bash syntax checks, launcher help, the workflow fixture and guide coverage passed.
All 67 headings matched the 47 steps.
The independent reproduction used a temporary local checkout and no real release records.
The coordinator ran the complete release and workspace suites and live ARM64 rehearsal.
I did not independently repeat the full suites, image pulls or native AMD64 verification.
