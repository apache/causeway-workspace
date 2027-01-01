# Manual release checklist tests

Use disposable workspace clones, Git with a public user.name and email, Bash and Python 3.10 or newer.
Follow the README virtual environment setup and run `.build/release-env/bin/python -B tests/test_release.py -v` for isolated fixtures.
The affected components are the release dispatcher, Python CLI and YAML procedure.
Use only simulated evidence and a local bare remote for handover.
Run each scenario independently and discard the test clones and remote afterwards.
No deployments, public pushes or actual votes are required.

## MT-1 [Procedure coverage](specs/release-checklist/spec.md)

**Given** an initialised core checkout or another repository containing the pinned core object.

**When** running `./build.sh release check-guide` with optional `--core-dir /path/to/core` and then changing a mapped heading in a disposable copy.

**Then** the original reports 47 steps and the edited version identifies obsolete and missing mappings.
The schema fixtures also reject cycles, duplicate IDs, unknown fields and unsafe YAML.

Result:

## MT-2 [Start and prerequisites](specs/release-checklist/spec.md)

**Given** a clean workspace initialised with `./build.sh init --no-publishing` on `release/4.0.0-M3`.

**When** running `./build.sh release start` with 4.0.0-SNAPSHOT, RC1, CAUSEWAY-4123 and danhaywood, cancel once before confirming on a second run.

**Then** cancellation leaves Git unchanged and confirmation makes one local checkpoint with shared and RC1 records.
A repeat refuses replacement.
Without PyYAML the release command explains setup and ordinary `./build.sh status` still works.

Result:

## MT-3 [Handover and guidance](specs/release-checklist/spec.md)

**Given** the handover fixture in `Rehearsal.test_handover_and_retry` after the explicit local push.

**When** inspecting `./build.sh release status --json`, `./build.sh release next` and `./build.sh release explain candidate.branch` in the second clone.

**Then** the status matches the original, the first step is preparation.software and the branch is release-4.0.0-M3-RC1.
No submodules, Docker or new Git changes are required.
In `Rehearsal.test_explain_uses_candidate_after_pin_changes` change the gitlink and image after starting RC1.
Both verification instructions must still select the recorded workspace revision and use `--core` with the original SHA.

Result:

## MT-4 [Scoped manual completion](specs/release-checklist/spec.md)

**Given** the started fixture in `Rehearsal.test_protected_state` with both staged and unstaged changes to draft.

**When** confirming `./build.sh release done preparation.software` and later simulating a failed pre-commit hook on preparation.consensus.

**Then** only preparation records enter the successful commit.
The failed commit leaves the last confirmed step unchanged and allows recovery as described in README.adoc.
A credential-bearing URL is refused without echoing its contents.

Result:

## MT-5 [Independent candidates](specs/release-checklist/spec.md)

**Given** the two-clone rehearsal with a preserved RC1 tag and simulated failed vote.

**When** trying `./build.sh release candidate next` before and after cleanup and then recording a successful RC2 vote.

**Then** early rollover fails, shared preparation survives, RC1 records and tag remain intact and RC2 starts with pending candidate checks.
Only the successful path offers publication and a completed release cannot roll over.

Result:

## MT-6 [Bootstrap and workspace status](specs/release-checklist/spec.md)

**Given** a fresh clone in a directory containing spaces with Python 3.10 or newer and no active virtual environment.

**When** running `./setup-release.sh` twice, then opening a fresh shell and running `./build.sh release --help` and `./build.sh status`.

**Then** setup reuses the ignored environment, help works without shell activation and the status table labels missing checkouts.
After initialisation, compare the 12-character Git IDs and displayed image prefix with `git submodule status --recursive` and `cat build-image.lock`.
Check that the optional sites are marked and release records retain full IDs.

Result:

## Evidence

Seven release tests, pinned guide comparison, Bash syntax checks, `bash tests/workspace.sh` and `ruby tests/workflow.rb` passed.
Manual interaction by a second human and real release actions are *unverified*.
