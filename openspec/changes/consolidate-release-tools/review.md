# Independent review of consolidate-release-tools

Reviewed workspace baseline `c98a2f9` (parent of proposal `795de6f`) through `0afd340`, including `e6e2507`, the follow-up skip hint fix and MT-6 through MT-7.
The incremental review compares trials and metadata-controlled skips with `edddfc5`.
Reviewed Core documentation in `88ba48775f5` against its parent.

## Regressions introduced by this change

### P3 — Hide the skip command during pending website attempts (resolved)

At `848408e`, `scripts/release/cli.py:469` advertised a skip during a failed or running website check that `scripts/release/cli.py:582` rejected until recovery.
At `edddfc5`, automated steps could never display this hint.
Setting `procedures/release/procedure.yaml:143` to true made this case reachable.
I reproduced both commands in `show_next` for a failed website attempt.
The subsequent fix limits the hint to ready steps and `tests/test_release.py:698` checks that it disappears before recovery.
I called `show_next` again for ready, failed and running website steps and verified the hint appears only when ready.

Schemas 1–4 retain manual licence and website steps.

## Pre-existing defects

No independent findings.
The initial rehearsal reported 187 RAT entries, supplemental model findings and 75 unresolved cross-references on pinned sources.
After the fix, the four additional RAT reports included 790 more entries from the root aggregator.
This review did not establish the origin of individual findings.

## Verification and open questions

Both schema 5 evidence gaps found at `16c9651` are resolved in `28184fa`.
Original findings below refer to the earlier line numbers.

### P2 — Reject partial module reports (resolved)

At `scripts/release/prepare.sh:30–31` and `scripts/release/prepare.sh:51–52`, filtering out empty files and checking only that each list has content allows a missing or empty module report to disappear when another module has produced output.
The Groovy checker only sees files that exist, so a missing report from a module with a new dependency can hide an addition.
I exercised `scripts/release/tools.py:60–78` with mocked files listing just one module and a clean comparison and it accepted the evidence.

`scripts/release/prepare.sh:29–35,55` now checks the distinct reactor POM count against Maven’s total and requires reports for each POM through `scripts/release/evidence.sh:20–37`.
`tests/test_release.py:65–69` exercises both RAT filenames and dependency reports with a missing, empty or complete second output.

### P2 — Check every configuration page listed in generated navigation (resolved)

At `scripts/release/prepare.sh:75–78` and `scripts/release/prepare.sh:90–91`, only one configuration section is required before copying and after rendering.
The pinned Core navigation lists 21 entries and the destination already contains checked-in pages.
If generation omits `causeway.applib.adoc` while navigation still references it, the checked-in copy can satisfy Antora and the candidate can advance with stale content.

`scripts/release/prepare.sh:79–81,96` now checks the generated navigation against both fresh AsciiDoc and rendered HTML through `scripts/release/evidence.sh:39–47`.
The extraction matched all 21 checked-in navigation entries and `tests/test_release.py:71–74` exercises both formats.

### Checks and limits

Read the current release checklist, archived execution design, proposal, design, delta, tasks and MT-1 through MT-5.
Traced operation selection, recovery, pin invalidation, container commands, evidence validation and the fixture tests.
`bash -n scripts/release/prepare.sh`, workspace range and working tree whitespace checks, `git diff --cached --check` and the Core commit whitespace check passed.
On refresh, `.build/release-env/bin/python -B tests/test_release.py EvidenceTest -v` passed both tests, as did shell syntax checks on the two scripts separately and combined.
For schema 6 I traced trial execution, fresh output directories, pinned input checks, attempt handling, skip validation and record loading.
I reviewed the added trial, automated skip and schema 5 tests and MT-6 through MT-7.
The coordinator is rerunning the full suite separately.
I did not independently run Docker or confirm a clean real candidate through MT-4.
Update the walkthrough link in `README.adoc:7` when moving the manual pack to the archive.
