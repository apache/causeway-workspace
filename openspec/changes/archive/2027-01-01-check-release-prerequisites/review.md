# Independent review of check-release-prerequisites

Independently reviewed the workspace change from `3ed187c` through `4d35fb2` on `main`, including merge `a85c319`, both corrective commits and the final rehearsal notes.
The earlier review covered through `c09a2a3` on `CAUSEWAY-4087-check-release-prerequisites`.
The initial review covered `b1af7e2` before consolidation.
The implementation through `db8aa3c` was unchanged by the report and documentation commits.
Only the review report had local edits during the final check.
Scope included the launcher, pinned procedure and image, diagnostics, candidate evidence, legacy procedures, tests and manual instructions.

## Regressions introduced by this change

Both regressions found during the archive review are resolved.

### P1 — Resolved — Reject obvious credentials and logs before previewing a skip reason

The baseline restricted reasons to known values.
In `72c5d00`, any printable non-blank line passed validation.
In an isolated clone I confirmed that a synthetic XML password element appeared in the preview and committed preparation record after confirmation.
This could disclose private settings in a later handover.

Commit `e598edc` rejects common credential fields, private key headers, authenticated URLs and log prefixes before preview and persistence at `scripts/release/cli.py:115-134`.
The regression test at `tests/test_release.py:497` exercises cancellation and a successful retry with a public reason.
These patterns cannot recognise every possible secret, so reviewers still need to check the free text before confirming.

### P2 — Resolved — Defer the Core branch push until approval

The baseline requested local preparation of the release branch.
Commit `72c5d00` instructed a remote push during manual step `candidate.branch`, before the external approval for `candidate.push`.
Commit `217fda9` restores local preparation at `procedures/release/procedure.yaml:152` and leaves publication at the approved step at `procedures/release/procedure.yaml:264-270`.
The regression check is at `tests/test_release.py:119`.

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
The new test at `tests/test_release.py:285` confirms that diagnosis and release startup both reject leading and trailing spaces.
No requirement gaps remain open.

Strict change validation, Git whitespace checks, Bash syntax checks, launcher help, the workflow fixture and guide coverage passed.
All 67 headings matched the 47 steps.
The independent reproduction used a temporary local checkout and no real release records.
The coordinator ran the complete release and workspace suites and live ARM64 rehearsal.
I did not independently repeat the full suites, image pulls or native AMD64 verification.

I checked the README rehearsal link, MT-6 Bash syntax, image digest prefix and the 13 run and done commands against their order, modes and evidence in the procedure.
The short walkthrough ends at signing and the full walkthrough stops before deployment.
I did not run the two full builds.

### Archive review

I confirmed the merge base and reviewed the subsequent changes to checklist navigation, evidence handling, display modes, pinned procedures and manual tests.
I ran strict OpenSpec change validation, both Git whitespace checks, the seven ProcedureTest cases and the four Rehearsal cases for invalid locks, implicit steps, sensitive skip inputs and ordinary skips.
All passed.
The updated MT-6 instructions at `openspec/changes/check-release-prerequisites/manual-tests.md:97` and line 111 cover both corrections.
No unresolved findings or unmet requirements remain.

The release manager accepted deferral of the live Core and viewer builds to 3i-e.
I did not repeat the live image checks or exercise deployment, publication or native AMD64.
