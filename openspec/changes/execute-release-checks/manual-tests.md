# Release CLI rehearsals

Use Git, Bash and Python 3.10+ in the workspace root.
Run `./setup-release.sh` first.
The checks exercise `scripts/release` and `procedures/release` through the launcher.
Each command creates and removes its own temporary repositories for `release/4.0.0-M3`.
Use only these fixtures for simulated approvals or vote outcomes.
Real Docker execution and live external effects are *unverified*.

## MT-1 [Verified execution](specs/release-checklist/spec.md#requirement-verified-execution)

**Given** the fixture pins core, viewer, Antora and the image for RC1.
**When** running `.build/release-env/bin/python -B tests/test_release.py -v Rehearsal.test_checks_and_recovery`.
**Then** core remains complete after a failed viewer check or inadequate evidence.
Deployment stays blocked and the staged ZIP still needs separate verification.

Result:

## MT-2 [Approval and recovery](specs/release-checklist/spec.md#requirement-approval-and-recovery)

**Given** an interrupted viewer check and a deployment to staging repository 1033.
**When** running `.build/release-env/bin/python -B tests/test_release.py -v Rehearsal.test_checks_and_recovery Rehearsal.test_handover_and_retry`.
**Then** a pending intent prevents replay and denial prevents completion.
After reconciliation the check can be retried.
Only a passed vote permits publication approval.

Result:

## MT-3 [Input changes and immutable candidates](specs/release-checklist/spec.md#requirement-input-changes-and-immutable-candidates)

**Given** both RC1 checks succeeded.
**When** running `.build/release-env/bin/python -B tests/test_release.py -v Rehearsal.test_drift Rehearsal.test_handover_and_retry Rehearsal.test_checks_and_recovery`.
**Then** an image change invalidates verification and a core change invalidates both checks while preserving consensus.
Refresh is refused after tagging.
After a failed vote and cleanup, RC2 retains preparation and the old RC1 records and tag remain intact.

Result:

## MT-4 [Existing releases](specs/release-checklist/spec.md#requirement-verified-execution)

**Given** the workspace instructions in `README.adoc` and a schema 1 release.
**When** running `./build.sh release --help` and `.build/release-env/bin/python -B tests/test_release.py -v Rehearsal.test_manual_procedure`.
**Then** the documented commands are present and the old release still supports manual completion after a procedure upgrade.

Result:

## MT-5 [Replacement inputs](specs/release-checklist/spec.md#requirement-input-changes-and-immutable-candidates) and [viewer order](specs/release-checklist/spec.md#requirement-verified-execution)

**Given** an unavailable Antora commit and a Java-first viewer manifest.
**When** running `.build/release-env/bin/python -B tests/test_release.py -v Rehearsal.test_antora_refresh Rehearsal.test_checks_and_recovery`.
**Then** an unavailable UI blocks refresh and a valid replacement resumes at website preparation.
Complete Node-first image output is accepted for the Java-first manifest.

Result:
