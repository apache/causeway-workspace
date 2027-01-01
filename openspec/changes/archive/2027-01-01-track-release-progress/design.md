## Context

The [workspace layout](https://github.com/apache/causeway-workspace/blob/034aa9d3bde2b630ace25fc4f6a28221066c6cbc/openspec/changes/archive/2026-12-31-establish-release-workspace/design.md) reserved tracked procedures and release records.
[Verification](https://github.com/apache/causeway-workspace/blob/034aa9d3bde2b630ace25fc4f6a28221066c6cbc/openspec/changes/archive/2026-12-31-verify-workspace-sources/design.md) already runs committed inputs against a pinned image.
A checkout build and a check of the signed staging ZIP answer different questions.
Track each separately even when the same person performs both.

## Goals / Non-Goals

A manager can follow the complete procedure, hand over a pushed branch and recover after a failed vote.
A new committer can inspect it without submodules, Docker, release credentials or an agent.
The CLI records human attestations in this phase.
It never executes a checklist operation, infers a vote, changes tags or performs a remote write.

## Decisions

### Put orchestration in the workspace

Dispatch the release subcommand from the existing Bash launcher to host Python 3 with PyYAML.
Document an isolated installation and provide actionable missing-dependency diagnostics.
Only release commands load this runtime.
A container-only CLI would require Docker even to explain a step.
YAML keeps the procedure readable in review and JSON gives downstream tools a stable inspection interface.

### Model guide coverage explicitly

Keep the authoritative ordered procedure in YAML files under `procedures/release/`.
Use stable IDs, release or candidate scope, applicability, prerequisites, named operation, mode, required inputs, manual evidence fields, completion criteria, approval instructions, recovery and guide references.
Represent optional work with an explicit applicability decision and recorded reason.
Reject duplicate IDs or mapping keys, missing references, cycles, unsafe YAML constructors and executable command fields.
Resolve only known placeholders into displayed instructions.
Order ready steps by the procedure so the same record always yields the same recommendation.

| Committers’ Guide chapter | Work to represent |
|---|---|
| release-process-prereqs.adoc | Software, signing readiness, Maven settings and documentation tools |
| cutting-a-release.adoc | Consensus, sources, licences, website preview, versions, build checks, deploy, tagging, staging, reset, starter apps and vote call |
| verifying-releases.adoc | Signed source distribution, clean build, optional site and Creadur checks and voting instructions |
| post-release-successful.adoc | Result announcement, Central, tags, Jira, notes, distribution, site, merges, baselines, apps, ASF reporting and announcements |
| post-release-unsuccessful.adoc | Result announcement, component cleanup, staging drop and retry preparation |

Map each actionable section to a step or an explicit explanatory reference.
Compare the map with the five files under `antora/components/comguide/modules/ROOT/pages/` in an initialised pinned core checkout.
Flag unmapped or vanished headings for review and exercise the check offline with fixtures.
Use the pinned core revision for guide links.
Routine inspection uses committed workspace data alone.

### Start once and resume from Git

Follow the existing workspace convention of a dedicated branch such as `release/4.0.0-M3`.
After reviewing the pins and creating that branch, a manager runs the following illustrative sequence.

```sh
./build.sh release start
./build.sh release status
./build.sh release next --json
./build.sh release explain preparation.consensus
./build.sh release done preparation.consensus
```

Start confirms version, next snapshot, candidate number, umbrella Jira key and manager together before writing.
For example, 4.0.0-M3 can return to 4.0.0-SNAPSHOT.
Resolve candidate-specific names such as `release-4.0.0-M3-RC1` for core independently of the workspace branch.
Validate versions and IDs before building paths.
Capture committed core and Antora gitlinks, core's nested viewer pin and image digest when starting each candidate.
Use the committed procedure tree ID and the starting workspace commit so later progress commits do not silently select a new procedure.
Load that revision for subsequent steps and report missing history explicitly.

| Path relative to releases/4.0.0-M3/ | Content |
|---|---|
| release.yaml | Schema, confirmed context, procedure revision and active candidate |
| preparation.yaml | Shared preparation and its evidence |
| RC1/candidate.yaml | Candidate number and selected inputs |
| RC1/progress.yaml | Candidate steps, vote result, cleanup or publication history |

Record the actual operator separately from the original manager, a UTC time, manual mode, outcome and permitted public references.
Use bounded, typed evidence such as issue keys, public thread URLs and artifact identifiers.
Reject credentials, private attachments, raw logs and unknown fields.
Keep disposable output under ignored `.build/`.

### Make each transition a local checkpoint

Commit initialisation, each confirmed completion and candidate rollover locally on the matching release branch.
Limit each commit to the exact generated records, preserving unrelated staged and unstaged work.
Refuse detached or wrong branches, conflicts and unexpected edits to managed records.
Use a single writer and check the starting HEAD before committing.
On interruption or commit failure report the affected paths and safe recovery, derive completion from committed state and prevent duplicate checkpoints.
An explicit push remains the manager's handover decision.

### Keep failed attempts inspectable

```text
shared preparation → RC1 checks → vote result
                                  ├─ passed → publication → follow-up
                                  └─ failed → cleanup → candidate next → RC2 checks
```

Only an explicit human result selects a path.
A failed vote makes publication inapplicable and requires cleanup before rollover.
Keep workspace candidate tags immutable even when the current guide calls for deletion of component tags.
Record those manual component actions separately.
Advance the active candidate and create new records together, retaining applicable shared work and all earlier candidate evidence.
Changed-input invalidation, automated execution and enforcement of external approvals follow in 3i-b.

## Risks / Trade-offs

- A local commit is only available to another manager after a push.
  Display the checkpoint and remind the operator how to hand over the branch.
- A guide heading check cannot detect all prose changes.
  Require review of the coverage map when the guide or procedure changes.
- Human evidence can be mistaken.
  Label every 3i-a completion as manual and keep supporting references visible.

## Migration Plan

Rehearse a successful vote and an unsuccessful RC1 followed by RC2 with temporary repositories and simulated public references.
Keep the existing Committers’ Guide usable throughout adoption.
If tracking is interrupted, resume from the last committed record or continue manually using the guide without rewriting history.
