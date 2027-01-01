# Release CLI rehearsals

## MT-6 [From a fresh clone to verified core and viewer](specs/release-checklist/spec.md#requirement-verified-execution)

**Given** a disposable clone with no existing release records, use the following walkthrough to rehearse 4.0.0-M3 RC1.
Releases started under procedure schemas 1 and 2 keep their manual software step even after updating the scripts.
Leave that checkout intact.
Use Bash, recent Git with your name and email configured, Python 3.10+ with venv and pip, a running Linux Docker engine and internet access.
No host Maven, signing keys or deployment credentials are needed for this rehearsal.
Never push rehearsal commits or use the sample evidence in a real release.

**When** following the steps below, run one command at a time and stop on unexpected failures.

### 1. Create a disposable workspace

Before merge, run this from the root of your local `causeway-workspace` repository.
The clone uses committed files from the feature branch.
After merge, replace the `git clone` line with `git clone https://github.com/apache/causeway-workspace.git "$trial/4.0.0-M3"`.

```bash
trial=$(mktemp -d)
echo "$trial"
git clone --single-branch --branch CAUSEWAY-4087-check-release-prerequisites "$PWD" "$trial/4.0.0-M3"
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

### 2. Check the host and the pinned image

```bash
./build.sh doctor
```

If the image is missing, explicitly pull the committed digest and retry.
Skip this block if the first check passed.

```bash
docker pull "$(git show HEAD:build-image.lock)"
./build.sh doctor
```

Expect the Linux platform, all 19 tools and a digest beginning `sha256:cd9024ae911e` for image 1.4.0.
Resolve any remaining failures before continuing.
Standalone diagnosis leaves the checklist untouched.

### 3. Start the checklist

```bash
./build.sh release start
./build.sh release next
```

Press Enter twice to accept `4.0.0-SNAPSHOT` and `RC1`, then enter `4087` for the issue and `danhaywood` for the Apache ID.
Review the selected pins and enter `y`.
The release version comes from the branch name.
The first ready step should be `preparation.software`.

### 4. Record the real software check

Confirm the run with `y` after reviewing the candidate inputs.
The step should be automated and required per candidate.

```bash
./build.sh release explain preparation.software
./build.sh release run preparation.software
./build.sh release next
git show HEAD:releases/4.0.0-M3/RC1/progress.yaml
```

Check that the record identifies the platform, candidate, source pins and image digest.
**For a short 3i-d rehearsal, stop when `preparation.signing` is next.**
For the full rehearsal, continue in this same directory.

If the check failed, correct the cause and run `./build.sh doctor` again.
After confirming the attempt has stopped, use `./build.sh release recover preparation.software` and answer `y`.
Repeat step 4.
MT-2 below exercises this recovery path deliberately in a separate clone.

### 5. Simulate preparation and inspect the real sources

Only in this throwaway clone, answer `y` to the manual confirmations.
Use `https://lists.apache.org/thread/example` as the simulated consensus thread.
Do not send any mail.
The source inspection runs for real after confirmation.

To exercise skipping on a new schema 4 rehearsal, substitute `./build.sh release skip` for the first command below.
Try the synthetic value `<password>fake-example</password>` and check that the CLI asks again without repeating it in the preview.
Enter `Rehearsal only, no signing key on this machine` and confirm the named signing step.
Check that `./build.sh release status` shows signing as skipped and Maven as ready, then continue with the Maven command.

```bash
./build.sh release done preparation.signing
./build.sh release done preparation.maven
./build.sh release done preparation.docs
./build.sh release done preparation.consensus
./build.sh release run candidate.sources
```

### 6. Simulate the manual candidate steps

Confirm that `./build.sh release explain candidate.branch` keeps the branch local until approval at `candidate.push`.
Print the full pinned core SHA and paste it at both commit prompts for `candidate.branch` and `candidate.versions`.
These are placeholders for two distinct commits in a real release.
Confirm each simulated record with `y` and leave the source repositories unchanged.

```bash
git rev-parse HEAD:repos/causeway
./build.sh release done candidate.licences
./build.sh release done candidate.pom
./build.sh release done candidate.website
./build.sh release done candidate.branch
./build.sh release done candidate.versions
./build.sh release next
```

### 7. Run the real builds and stop before deployment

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
The software check was exercised with the published image.
The release manager subsequently confirmed that both `candidate.verify-core` and `candidate.verify-viewer` passed in this rehearsal.

### Resume or clean up

To resume in the same directory use `./build.sh release next`.
If a check failed or was interrupted, inspect its local log and confirm the process has stopped.
Only after confirming there were no outstanding effects, run `./build.sh release recover candidate.verify-viewer` using the affected step ID and explicitly rerun that check.
A viewer failure should leave core complete.
After reviewing the results, leave the checkout and discard only the temporary directory printed by `echo "$trial"` in the original shell.

Result:

## Additional checks (MT-1 to MT-3)

Use Bash, Git with a local identity, Python 3.10+ with venv and pip, and a Linux Docker engine on amd64 or arm64.
The affected commands are `build.sh doctor` and the Python release checklist.
The initial clone, setup, source initialisation and explicit pull need network access.
Use only disposable release records and keep signing and publication credentials outside the rehearsal.

For each scenario use the workspace root with this change checked out.
Prepare a fresh clone for each interactive rehearsal.

```bash
trial=$(mktemp -d)
git clone --single-branch . "$trial/workspace"
cd "$trial/workspace"
git remote remove origin
git config user.name Rehearsal
git config user.email rehearsal@example.invalid
git config commit.gpgsign false
./setup-release.sh
./build.sh init --no-publishing
./build.sh release check-guide
```

## MT-1 [Standalone diagnosis](specs/release-workspace/spec.md#requirement-standalone-prerequisite-diagnostics)

**Given** the fresh clone without publishing directories or release records.

**When** running the standalone check before and after explicitly obtaining the image.

```bash
./build.sh doctor
docker pull "$(git show HEAD:build-image.lock)"
./build.sh doctor
git status --short
```

**Then** a cache miss shows a pull command for the exact committed digest and exits nonzero.
On a warm cache both probes can pass.
Expect all three source repositories, the Linux platform and 19 tools, with signing and real site checks still outstanding.
Git status stays clean and no records are created.
Run the following fixtures to exercise incomplete setup, invalid reports, an unsupported platform and a simulated cache miss without removing any cached image.
Expect both diagnosis and release startup to reject leading or trailing spaces in the committed image reference.

```bash
.build/release-env/bin/python -B tests/test_release.py -v Rehearsal.test_doctor Rehearsal.test_doctor_report Rehearsal.test_doctor_invalid_lock
```

Result:

## MT-2 [Confirmed diagnosis and recovery](specs/release-checklist/spec.md#requirement-verified-execution)

**Given** a fresh clone with the selected image cached and a temporary Docker wrapper that simulates a missing image only for the first release check.

**When** running these commands one at a time.
At start accept the snapshot and candidate defaults, enter `4123` and `tester` and confirm the local commit.
Confirm the first run, expect failure, then inspect the attempt before confirming recovery and retrying.

```bash
git switch -c release/4.0.0-M3
./build.sh release start
mkdir "$trial/bin"
export REAL_DOCKER="$(command -v docker)"
cat > "$trial/bin/docker" <<'SH'
#!/bin/sh
if [ "$1" = image ]; then exit 1; fi
exec "$REAL_DOCKER" "$@"
SH
chmod +x "$trial/bin/docker"
PATH="$trial/bin:$PATH" ./build.sh release run preparation.software
./build.sh release next
./build.sh doctor
./build.sh release recover preparation.software
./build.sh release run preparation.software
./build.sh release next
git show HEAD:releases/4.0.0-M3/RC1/progress.yaml
```

**Then** standalone success does not clear the failed attempt.
A confirmed retry records the platform, actor, time, checked revision, procedure, candidate, source pins and image digest without raw logs.
The next step is `preparation.signing` and no approval has been granted.
For cancellation, bypass attempts and a concurrent workspace change, run the following offline checks.

```bash
.build/release-env/bin/python -B tests/test_release.py -v Rehearsal.test_software_gate Rehearsal.test_changed_during_software_check
```

Result:

## MT-3 [Input changes, replacement and compatibility](specs/release-checklist/spec.md#requirement-candidate-software-readiness)

**Given** the setup above and the test suite’s disposable local repositories and simulated Docker responses.

**When** running the refresh, handover, freeze and earlier procedure scenarios.

```bash
.build/release-env/bin/python -B tests/test_release.py -v \
  Rehearsal.test_antora_refresh Rehearsal.test_drift Rehearsal.test_handover_and_retry \
  Rehearsal.test_checks_and_recovery Rehearsal.test_manual_procedure Rehearsal.test_schema_two
```

**Then** changed inputs require fresh software evidence while unrelated work survives.
Frozen candidates cannot be refreshed.
RC2 starts with another check and keeps shared preparation and the RC1 history.
Releases pinned to schemas 1 and 2 continue to accept manual software confirmation.

Result:

## Cleanup and verification scope

Leave the disposable directory and remove only the temporary clone and wrapper created for the rehearsal.
Never push rehearsal commits.
The published 1.4.0 report was checked on native ARM64 and emulated AMD64.
The interactive rehearsal used local source clones, simulated a cache miss and ran the actual image on ARM64.
A native AMD64 workspace rehearsal, real licence checks, website preview and publication are *unverified* by these tests.

At archive time the two MT-6 build results were still outstanding.
The subsequent passes cover the pinned source builds only.
Step 3i-e will repeat them alongside licence checks and documentation preview.
