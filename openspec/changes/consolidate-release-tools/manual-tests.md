# Rehearse candidate checks from a fresh clone

Use Git with a configured identity, Bash, Python 3.10+ with venv and pip, Docker, network access and enough disk space for two Maven builds.
Run from the workspace feature branch or main after merge.
Keep all trial commits local.
Never use the trial branch for a real release.

## MT-1 — Bootstrap and inspect sources

[Verified execution](specs/release-checklist/spec.md#requirement-verified-execution) covers the tool summary in `806728d`.

**Given** a clean workspace checkout, prepare an isolated clone.

```bash
trial=$(mktemp -d)
git clone --single-branch "$PWD" "$trial/4.0.0-M3"
cd "$trial/4.0.0-M3"
git remote remove origin
git switch -c release/4.0.0-M3
./setup-release.sh
./build.sh init --no-publishing
./build.sh doctor
./build.sh release check-guide
```

**When** the image is available, start with the suggested snapshot and RC1, issue 3910 and manager `rehearsal`.
If doctor reports a missing image, pull the exact digest it displays and repeat doctor.

```bash
./build.sh release start
./build.sh release run preparation.software
for check in signing maven docs consensus; do
  ./build.sh release skip "preparation.$check"
done
./build.sh release run candidate.sources
./build.sh release status
```

Confirm each run and give `Isolated rehearsal without credentials` for each manual skip.

**Then** the software summary identifies the platform, the source check passes and the next step is `candidate.licences`.

Result:

## MT-2 — Preview independently

[Documentation checks](specs/release-checklist/spec.md#requirement-candidate-licence-and-documentation-checks)

**Given** MT-1 and a free port 5000, record `git rev-parse HEAD`.

**When** you run `./build.sh release preview --build`, inspect the log and open both paths under http://127.0.0.1:5000 in a browser.

- `/docs/latest/about.html`
- `/refguide/latest/config/sections/causeway.core.config.html`

**Then** the pages load and show generated content.
Check navigation and diagrams, including any cross-reference errors in `run.log`.
Press Ctrl-C and check that HEAD and the current step are unchanged.

Result:

## MT-3 — Collect licence evidence

[Licence checks](specs/release-checklist/spec.md#requirement-candidate-licence-and-documentation-checks)

**Given** MT-1, run the check with no signing or deployment credentials.

**When** you confirm `./build.sh release run candidate.licences`, inspect `rat-errors.txt` and `licences.txt` beside the printed log.

**Then** findings prevent completion and `./build.sh release status` shows the blocked downstream steps.
After the process exits use `./build.sh release recover candidate.licences` to clear the attempt.
Stop here on findings and use the standalone path in MT-5.
A clean report instead unlocks `candidate.pom`.

Result:

## MT-4 — Generate and serve a recorded preview

[Documentation checks](specs/release-checklist/spec.md#requirement-candidate-licence-and-documentation-checks)

**Given** clean licence results and a reviewed `org.apache:apache` parent, record `./build.sh release done candidate.pom`.

**When** you confirm `./build.sh release run candidate.website` and then run `./build.sh release preview`, inspect both pages from MT-2.

**Then** generation records success before the server starts.
Serving uses the generated files without rebuilding or advancing the checklist.
Stop with Ctrl-C.

Result:

## MT-5 — Watch both verification builds

[Verified execution](specs/release-checklist/spec.md#requirement-verified-execution) covers the progress display in `251f6ef`.

**Given** an eligible rehearsal candidate, follow `./build.sh release next` through the local branch and version reviews.
Avoid all external actions.

**When** the corresponding checks become ready, confirm each one.

```bash
./build.sh release run candidate.verify-core
./build.sh release run candidate.verify-viewer
```

**Then** each shows a log path, occasional module counts, phase results and an outcome.
Check the full logs against the summaries, including the viewer test groups.
A failed build must offer recovery and leave the step incomplete.

If blocked earlier, exercise the same underlying builds independently without recording success or testing the summary UI.

```bash
core=$(git rev-parse HEAD:repos/causeway)
./build.sh verify --core "$core"
./build.sh verify --viewer --core "$core"
```

Result:

## MT-6 — Try a check without advancing

[Verified execution](specs/release-checklist/spec.md#requirement-verified-execution)

**Given** MT-1, no pending attempt and an unchanged selection, note the output of `git rev-parse HEAD` and `./build.sh release next`.

**When** you run `./build.sh release try candidate.verify-core` before licence clearance and then `./build.sh release try candidate.licences`, compare both outputs after each trial.

**Then** the check reports its own result and log path.
HEAD and the next step remain unchanged, even if findings prevent a pass.
Retry without recovery.

Result:

## MT-7 — Skip website generation explicitly

[Manual completion and scoped commits](specs/release-checklist/spec.md#requirement-manual-completion-and-scoped-commits)

**Given** a fresh schema 6 rehearsal with `candidate.pom` complete and no pending attempt, check `./build.sh release next`.

**When** you run `./build.sh release skip`, enter `Already reviewed in a separate rehearsal` and confirm.

**Then** status shows the reason and a skipped website step.
The next step is `candidate.branch`.
Run `./build.sh release try candidate.website`, stop with Ctrl-C and verify the skip remains recorded.
Confirm mandatory checks such as `candidate.verify-core` cannot be skipped when ready.

Result:

## Cleanup

Stop the preview, return to the original checkout and discard only the temporary clone after saving any needed reports.

## Rehearsal evidence

Used disposable clones on Linux ARM64 Docker with the 3i-d digest `sha256:cd9024ae911e1075c4deeda259f06bc5799247ce132c41fcc676e389fcb36f4b`.
Core `754b68643d4a`, viewer `c081e904a4f6` and Antora `fed382ed9bf5` came from local Git objects at the committed pins.
A fresh network clone via `init` was *unverified* in this run.
No signing, publication, deployment or external Git changes took place.

- MT-1 passed with 19 image tools and the source objects present.
  The standalone guide check matched all 67 headings across 47 steps.
- MT-2 served both pages on loopback with HTTP 200.
  The final build checked the generated sections and rendered HTML.
  Antora logged 75 unresolved cross-references, so publication needs a separate link review.
  Visual layout and diagrams remain *unverified*.
- MT-3 correctly blocked the POM and website steps and returned to ready after explicit recovery.
  The initial 172 XML reports contained 187 unapproved entries.
  The stronger check in `28184fa` collected XML from all 176 modules including four default `rat.txt` files.
  The root aggregator alone added 790 entries, bringing the total to 977 including repeated paths.
  Investigate the paths against the project licence policy before using these pins for release.
  All 176 dependency reports were present.
  The summary added in `e6e2507` matched `licences.txt` with 19 proposed additions and 10 removals in the supplemental model.
- MT-4 was *unverified* with a clean real candidate because genuine findings blocked the earlier step.
  Fixture tests exercised successful recording, serving and refusal of partial output.
- MT-5 passed via standalone verification using `./build.sh verify --core` and `./build.sh verify --viewer --core` with the committed Core SHA.
  Core passed in 12 minutes 25 seconds and the viewer reactor in 10 minutes 32 seconds.
  Replaying the complete transcripts through the release runner produced four phase confirmations per build and confirmed two Node and eight Java viewer test groups.
  Recording those builds in a real release checklist remains *unverified*.
- MT-6 used a fresh local clone and the pinned image for software preparation.
  An out-of-order `candidate.sources` trial passed while signing remained next, HEAD stayed fixed and the worktree stayed clean.
  Repeated licence trials, viewer failure and verification trials used simulated tool output.
  Full Docker builds through `try` remain *unverified*.
- MT-7 used the simulated image to exercise cancellation, a confirmed skip, a subsequent preview trial and recovery after failure.
  Commit `0afd340` suppresses the skip hint while recovery is pending.
  The real candidate remains blocked on licence findings, so a live website skip is *unverified*.
