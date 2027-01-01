# Release CLI rehearsals

## MT-6 [From a fresh clone to verified core and viewer](specs/release-checklist/spec.md#requirement-verified-execution)

**Given** a disposable clone with no existing release records, use the following walkthrough to rehearse 4.0.0-M3 RC1.
An existing 3i-a release keeps its original manual procedure even after updating the scripts.
Leave that checkout intact.
Use Bash, recent Git with your name and email configured, Python 3.10+ with venv and pip, a running Linux Docker engine and internet access.
No host Maven, signing keys or deployment credentials are needed for this rehearsal.
Never push rehearsal commits or use the sample evidence in a real release.

**When** following the steps below, run one command at a time and stop if any command fails.

### 1. Create a disposable workspace

Before merge, clone your local feature branch directly.
After merge, replace the `git clone` line with `git clone https://github.com/apache/causeway-workspace.git "$trial/4.0.0-M3"`.

```bash
trial=$(mktemp -d)
git clone --single-branch --branch CAUSEWAY-4087-execute-release-checks /Users/danhaywood/repos/github/apache/causeway-workspace "$trial/4.0.0-M3"
cd "$trial/4.0.0-M3"
git remote remove origin
git switch -c release/4.0.0-M3
./setup-release.sh
./build.sh init --no-publishing
./build.sh status
./build.sh release check-guide
```

Removing the disposable workspace's remote prevents an accidental push back to the original checkout.
The launcher automatically uses the virtual environment.
Check that core, Webcomponents and Antora are clean with matching revisions.
The two site checkouts are optional and the guide check should report 47 steps for this revision.

### 2. Start the checklist

```bash
./build.sh release start
./build.sh release next
```

Enter `4.0.0-SNAPSHOT`, `RC1`, `CAUSEWAY-4087` and `danhaywood` in that order.
Review the selected pins and enter `y`.
The release version comes from the branch name.
The first ready step should be `preparation.software`.

### 3. Simulate preparation and inspect the real sources

Only in this throwaway clone, answer `y` to the manual confirmations.
Use `https://lists.apache.org/thread/example` as the simulated consensus thread.
Do not send any mail.
The source inspection runs for real after confirmation.

```bash
./build.sh release done preparation.software
./build.sh release done preparation.signing
./build.sh release done preparation.maven
./build.sh release done preparation.docs
./build.sh release done preparation.consensus
./build.sh release run candidate.sources
```

### 4. Simulate the manual candidate steps

Print the full pinned core SHA and paste it at both commit prompts for `candidate.branch` and `candidate.versions`.
These are placeholders for two distinct commits in a real release.
Leave the source repositories unchanged.

```bash
git rev-parse HEAD:repos/causeway
./build.sh release done candidate.licences
./build.sh release done candidate.pom
./build.sh release done candidate.website
./build.sh release done candidate.branch
./build.sh release done candidate.versions
./build.sh release next
```

### 5. Run the real builds and stop before deployment

Review each proposed command and answer `y`.
The builds fetch the recorded core SHA and use the pinned image.
The second build includes the viewer selected by that core commit.
These checks do not verify a separately versioned tree or the staged source ZIP.

```bash
./build.sh release run candidate.verify-core
./build.sh release run candidate.verify-viewer
./build.sh release status
./build.sh release next
git log -6 --oneline
```

**Then** source inspection and both checks should be complete, with `candidate.deploy` ready and awaiting approval.
Stop here without approving or deploying anything.
Live Docker results remain *unverified* until this walkthrough succeeds.

### Resume or clean up

To resume in the same directory use `./build.sh release next`.
If a check failed or was interrupted, inspect its local log and confirm the process has stopped.
Only after confirming there were no outstanding effects, run `./build.sh release recover candidate.verify-viewer` using the affected step ID and explicitly rerun that check.
A viewer failure should leave core complete.
After reviewing the results, leave the checkout and discard only the temporary directory printed by `echo "$trial"` in the original shell.

Result:

## Offline scenarios (MT-1 to MT-5)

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
