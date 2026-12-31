# Workspace verification

Use disposable clones of apache/causeway-workspace at the revision under test.
The affected components are build.sh, scripts/verify.sh and the Workspace verification workflow.
Use Bash and Git, with Ruby for workflow fixtures.
Live builds need Linux Docker on amd64 or arm64, four CPUs per build and network access for dependencies.
Keep logs for comparison and discard temporary clones after inspection.

## MT-1 [Committed verification](specs/release-workspace/spec.md)

**Given** a fresh clone at the reviewed pins, run `./build.sh init --no-publishing` and record `./build.sh status`.

**When** running `./build.sh verify` and `./build.sh verify --viewer` independently.

**Then** both commands exit zero and report the committed image digest and core SHA.
Only the combined command includes the viewer SHA selected by core and reports the expected viewer test groups.
Confirm status is unchanged and neither command requires a publishing clone.

Result:

## MT-2 [Replay, failure and preserved host behaviour](specs/release-workspace/spec.md)

**Given** a fresh clone without submodules, set `CORE_SHA=$(git rev-parse HEAD:repos/causeway)`.

**When** following the README with `./build.sh verify --viewer --core "$CORE_SHA"` and separately running `bash tests/workspace.sh`.

**Then** replay selects the same commits as MT-1 without initialising local repositories.
The fixture verifies the archived bytes, ignores a local lock edit, rejects an incompatible interface, retains a simulated failed build log and still verifies core with the viewer offline.
Existing init, status and update scenarios continue to pass.

Result:

## MT-3 [Hosted comparisons](specs/release-workspace/spec.md)

**Given** the local workflow definition and Ruby standard library.

**When** running `ruby tests/workflow.rb`.

**Then** both sources receive the expected SHA, a simulated viewer failure leaves a diagnostic summary and log, and each core job still succeeds.
Failure to resolve main leaves the pinned input usable.

Result:

## MT-4 [Hosted evidence for core retirement](specs/release-workspace/spec.md)

**Given** the workflow has landed on workspace main.

**When** dispatching Workspace verification on main and inspecting its four jobs.

**Then** compare each pair's core SHA and digest, inspect the combined viewer confirmation and download the per-scope logs.
Record the run URL and all four outcomes before retiring the experimental core workflow.

Result:

## Evidence

The offline Bash and Ruby suites passed.
For the pinned core and viewer, a public replay with a Docker stand-in produced byte-identical tar input to local Git archives.
The hosted workflow and full Docker replay of an explicit SHA are *unverified*.

MT-1 passed on Linux arm64 using the local launcher from 5d04a38 copied to a disposable clone at 91fc05c after initialising from local mirrors.
The committed workspace inputs were core `754b68643d4a03479a9e73ce1c3539e85d0c49e6`, viewer `c081e904a4f697d5188e88d4d9c9276ffe0e0e35` and image digest `sha256:4f6bece05c7d02933a9a94a8b6d6421e4d70fc2c015fae0c3df352794440e946`.
Core completed 165 modules in 7m28s.
Combined verification completed 176 modules in 8m05s and confirmed all ten groups listed by core.
Both exited successfully.
