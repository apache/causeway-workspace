# Rehearse release prerequisite checks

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
A native AMD64 workspace rehearsal, a full project build, real licence checks, website preview and publication are *unverified* by these tests.
