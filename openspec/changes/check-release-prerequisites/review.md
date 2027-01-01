# Independent review of check-release-prerequisites

Reviewed the workspace change from `3ed187c` through `c09a2a3` on `CAUSEWAY-4087-check-release-prerequisites`.
The initial review covered `b1af7e2` before consolidation.
The implementation through `db8aa3c` was unchanged by the report and documentation commits.
Only the review report had local edits during the final check.
Scope included the launcher, pinned procedure and image, diagnostics, candidate evidence, legacy procedures, tests and manual instructions.

## Regressions introduced by this change

No regressions found in existing behaviour.

## Pre-existing defects

No findings.

## Verification and open questions

### P2 — Resolved — Reject malformed committed image locks during diagnosis

At `b1af7e2` the standalone check at `scripts/release/doctor.py:173` read the lock through `read()`, which stripped surrounding whitespace at line 45 before validation.
In a disposable rehearsal, I committed a single leading space before the valid image reference.
With simulated Docker responses, `./build.sh doctor` reported a valid image and exited zero, but `./build.sh release start` then failed with `Invalid image digest`.
This missed the new requirement to check the exact committed input before creating a release.

Commit `89205b1` preserves non-newline whitespace at `scripts/release/doctor.py:45` consistently with `scripts/release/records.py:34-38`.
I reran `Rehearsal.test_doctor_invalid_lock` and `Rehearsal.test_doctor` successfully.
The new test at `tests/test_release.py:208-215` confirms that diagnosis and release startup both reject leading and trailing spaces.
No requirement gaps remain open.

Strict change validation, Git whitespace checks, Bash syntax checks, launcher help, the workflow fixture and guide coverage passed.
All 67 headings matched the 47 steps.
The independent reproduction used a temporary local checkout and no real release records.
The coordinator ran the complete release and workspace suites and live ARM64 rehearsal.
I did not independently repeat the full suites, image pulls or native AMD64 verification.

I checked the README rehearsal link, MT-6 Bash syntax, image digest prefix and the 13 run and done commands against their order, modes and evidence in the procedure.
The short walkthrough ends at signing and the full walkthrough stops before deployment.
I did not run the two full builds.
