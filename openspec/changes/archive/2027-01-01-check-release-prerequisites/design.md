## Context

The [proposal](proposal.md) replaces a manual tool inventory with checks for the build path the workspace actually uses.
The pinned Linux guide names Maven 3.9.7 while the current image supplies Maven 3.10.2 and Java 21.
The existing launcher already reads committed pins and checks Linux Docker architecture.
The 3i-b checklist records intent before execution and can show progress without Docker.

## Goals / Non-Goals

Give release managers a quick diagnosis before starting and a reproducible software check during a release.
Keep the local check usable even when setup is incomplete.
Leave source inspection, full Maven builds, verification of staged artifacts and credentials to their own steps.

## Decisions

### Diagnose from the host

Dispatch `./build.sh doctor` in Bash before Python activation or release branch checks.
Check the shell, recent Git features used by the workspace, configured Git identity without printing it, Python 3.10+, venv, pip, the local release interpreter and its required imports.
Report independent failures together, skip dependent probes explicitly and offer fixes such as `./setup-release.sh`.
Do not install tools, pull images, fetch refs or repair checkouts automatically.

Check the committed Core, nested viewer and Antora pins against initialised local repositories.
Report missing, dirty or mismatched checkouts with recovery guidance and never change them.
Require the pinned objects to be available and distinguish local edits from missing inputs because verification uses committed archives.
Treat absent publishing clones as optional, including after `init --no-publishing`.
Check the Linux Docker daemon using the same architecture aliases as verification.

### Use one diagnostic contract

Read `build-image.lock` from HEAD for standalone use and require agreement with the recorded candidate for release execution.
Use `docker run --rm --pull=never --network none IMAGE causeway-build v1 doctor` without mounts, credentials or input.
A missing digest prints the exact `docker pull IMAGE` command for the operator.
Reject unsupported commands, timeouts, nonzero exits, inconsistent or incomplete reports and architecture mismatches.
The image owns version rules.
The workspace validates schema 1, status, platform and the mandatory tool results in the [companion design](https://github.com/apache/causeway-build-image/blob/v1.4.0/openspec/changes/archive/2027-01-01-check-release-prerequisites/design.md).
Render grouped results and fixes without echoing raw subprocess output.
Use the same non-mutating probe for both entry points, with structured results for the Python runner.

### Pin skip permissions with the procedure

Schema 4 adds a required boolean `skippable` to each step.
Only manual checks may opt in.
The procedure validator rejects a skippable vote outcome because the result selects publication or cleanup.
The guide’s `optional` flag remains independent of this permission.
For schemas 1–3 retain the existing optional review prompt and accept historical skips, including approved external reviews.
The new skip command requires explicit permission in schema 4.

### Keep software evidence with the candidate

Introduce procedure schema 3 while preserving the pinned schema 1 and 2 validators, manual step and historical records.
Keep the ID `preparation.software` first and make it an automated candidate-scoped operation.
This permits a new image or host on RC2 without overwriting RC1.
Remove the shared signing step’s direct dependency on software and require both software and shared consensus for `candidate.sources`.
Enforce the initial software gate in readiness and mutation checks for pending preparation and candidate work, without invalidating previously completed shared preparation.
Keep failed-vote cleanup available against the original pins.

Bind software evidence to the procedure, candidate, image digest and three source pins.
An explicit refresh drops affected software evidence and blocks further work until a fresh pass.
Treat this as a readiness gate separate from build dependency propagation so an image change still preserves independent source inspection and licence evidence.
Retain existing freeze, approval and recovery rules.
Validate the selection before and after the check and store only allowlisted result data, actor, time, operation, platform and input identities.
An operator changing machines should run standalone diagnostics on the new host.

### Audit the boundary

Trace guide requirements to executable consumers and document tool, version source, execution location and remaining manual action.
Complete the tool inventory before publishing the companion image.
Alongside the existing build tools, require report entries for `groovy`, `pandoc`, `jq`, `antora-cli`, `antora-site-generator`, `asciidoctor-kroki`, `serve`, `dos2unix`, `curl`, `unzip`, `svn` and `gpg`.
Treat a missing or failed entry as a prerequisite failure even if the aggregate reports success.
Test Groovy licence parsing, Pandoc conversion and Antora generation in the image smoke suite before adopting the digest.
Keep these fixtures out of the quick host check.
Label unverified uses explicitly and show manual gaps even after a successful check.
Reuse the same digest for actual licence checks and documentation preview in 3i-e.
GPG and SVN availability says nothing about signing keys or publication access, which remain out of scope until 8b.

## Risks / Trade-offs

An offline check requires the selected image to be cached.
A stale report cannot prove a future host will work or that registries and deployment credentials are available.
Document these limits and retain the independent verification steps.

## Migration Plan

Test the contract against fixtures, then exercise a published multi-platform image by digest before adopting the lock and schema together.
Keep previous images available for old candidates.
If rollout fails, defer new procedure adoption and retain readers for any already recorded schema 3 or 4 release.
