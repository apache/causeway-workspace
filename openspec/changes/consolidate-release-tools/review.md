# Independent review of consolidate-release-tools

Reviewed workspace baseline `c98a2f9` (parent of proposal `795de6f`) through `16c9651`, including local task ticks, manual tests and the supplemental model summary in `scripts/release/tools.py` and `tests/test_release.py`.
Reviewed Core documentation in `88ba48775f5` against its parent.

## Regressions introduced by this change

No findings for existing workflows.
Schemas 1–4 retain manual licence and website steps.

## Pre-existing defects

No independent findings.
The coordinator reports 187 RAT entries, supplemental model findings and 75 unresolved cross-references on pinned sources.
This review did not establish the origin of individual findings.

## Verification and open questions

Both gaps below concern the new schema 5 requirement for candidate licence and documentation checks.

### P2 — Reject partial module reports

At `scripts/release/prepare.sh:30–31` and `scripts/release/prepare.sh:51–52`, filtering out empty files and checking only that each list has content allows a missing or empty module report to disappear when another module has produced output.
The Groovy checker only sees files that exist, so a missing report from a module with a new dependency can hide an addition.
I exercised `scripts/release/tools.py:60–78` with mocked files listing just one module and a clean comparison and it accepted the evidence.
Check the output against expected report-producing modules, allowing documented exclusions, and test two modules with one report missing or empty.

### P2 — Check every configuration page listed in generated navigation

At `scripts/release/prepare.sh:75–78` and `scripts/release/prepare.sh:90–91`, only one configuration section is required before copying and after rendering.
The pinned Core navigation lists 21 entries and the destination already contains checked-in pages.
If generation omits `causeway.applib.adoc` while navigation still references it, the checked-in copy can satisfy Antora and the candidate can advance with stale content.
Check every referenced section in the fresh directory and each corresponding HTML page in the site.
Test omission of a second section while retaining the current sample page.

### Checks and limits

Read the current release checklist, archived execution design, proposal, design, delta, tasks and MT-1 through MT-5.
Traced operation selection, recovery, pin invalidation, container commands, evidence validation and the fixture tests.
`bash -n scripts/release/prepare.sh`, workspace range and working tree whitespace checks, `git diff --cached --check` and the Core commit whitespace check passed.
The coordinator is running the suites and live rehearsal separately.
I did not independently run Docker or confirm a clean real candidate through MT-4.
Update the walkthrough link in `README.adoc:7` when moving the manual pack to the archive.
