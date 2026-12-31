# Release workspace checks

Use Bash and recent Git in a disposable clone of the workspace branch.
Run `bash tests/workspace.sh` for the launcher and Git helpers.
It creates and removes its own local repositories including a workspace named `Release candidate` and a tag named `RC1`.
Each scenario can use a fresh run of that suite.
For interactive checks use a separate fresh clone per scenario and retain any evidence before discarding the clone.
No deployment settings or publication are needed.

## MT-1 [Reproducible host workspace](specs/release-workspace/spec.md)

**Given** the fixture core selects an older viewer and the site remote is inaccessible.

**When** running `./build.sh init --no-publishing`, then restoring site access and running `./build.sh init` twice.

**Then** the first run skips publishing and selects the older viewer.
The later runs preserve source pins and create separate asf-staging and asf-site clones without staging changes.
The RC1 replay after upstream advances matches all three original hashes and the image file.

Result:

## MT-2 [Local status](specs/release-workspace/spec.md)

**Given** a fresh clone without submodules or network access.

**When** running `./build.sh status`, then replacing the disposable clone's build-image.lock with the word latest and repeating.

**Then** the first report identifies missing sources, optional sites and the image digest.
The second reports an invalid digest and exits unsuccessfully.
With status.showUntrackedFiles set to no, confirm workspace-draft and the viewer draft still appear in the fixture status report.
Check the fixture's staged pin against the index field after updates.

Result:

## MT-3 [Deliberate updates](specs/release-workspace/spec.md)

**Given** the fixture advances core and Antora independently.

**When** running `./build.sh update`, advancing Antora again and running `./build.sh update --apply`.

**Then** the stale preview fails before either checkout moves.
After a fresh preview and successful apply, only direct pins differ in the working tree and the viewer matches core.
A detached RC1 checkout refuses apply.

Result:

## MT-4 [Safe recovery](specs/release-workspace/spec.md)

**Given** the fixture interrupts checkout with a failing post-checkout hook.

**When** examining `./build.sh status` and retrying apply first with a new local file and then after preserving it elsewhere.

**Then** status flags the interruption and the first retry protects the edit.
The second finishes the recorded plan.
In the Antora deinit case, confirm the unexpected saved origin is rejected before the checkout reappears and restoring the correct origin allows init.
Also check that the suite rejects a changed historical HTML file, wrong origin, symlink, local commit, staged edits, divergence and missing viewer object.

Result:

## MT-5 [Local verification and independent adoption](specs/workspace-agent-skills/spec.md)

**Given** the updated README and AGENTS guidance in a fresh clone with Maven installed.

**When** checking `./build.sh --help`, running the offline suite and `mvn -o -q validate`, and inspecting `git status --short`.

**Then** the documented commands match help, checks pass without sibling repositories and shared skills remain unchanged.
Check `git check-ignore publishing/test .build/test target/test` lists all three paths while `git check-ignore procedures/release/test releases/4.0.0-M3/test` lists none.

Result:

## Evidence

The offline suite, Bash syntax checks, Maven validation and ignore checks passed.
A temporary clone using local mirrors reproduced the real pinned source revisions twice with a clean index and working tree.
Default initialisation twice using local mirrors of both site branches also preserved a clean workspace.
Interactive IntelliJ import and live site downloads are *unverified*.
No container, deployment or publishing operation was attempted.
