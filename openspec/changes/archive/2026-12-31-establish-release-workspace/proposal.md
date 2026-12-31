## Why

A release manager needs to assemble a candidate in a fresh host directory without disturbing development checkouts.
A second committer must be able to reproduce the same source revisions and build image selection from a workspace tag without publication access.

## What Changes

- Establish the Git superproject for [CAUSEWAY-4087](https://issues.apache.org/jira/browse/CAUSEWAY-4087), step 3g of the [coordinated release roadmap](https://github.com/apache/causeway/blob/main/openspec/planned-changes/coordinated-release/README.md).
- Provide a thin root `build.sh` with host Git commands for `init`, `status` and preview-first `update`.
  Track core and Antora as direct submodules and follow the viewer revision selected by core.
- Initialise independent staging and production clones by default with `--no-publishing` for source-only use.
- Pin the build image by digest and provide a non-building root POM for IntelliJ.
  Document safe recovery and separate disposable state from future versioned release records.

## Capabilities

### New Capabilities

- `release-workspace` covers the host layout, pinned checkout, inspection, controlled updates and reproduction.

### Modified Capabilities

- `workspace-agent-skills` replaces the placeholder-only verification guidance with the workspace checks.

## Impact

Changes are confined to apache/causeway-workspace.
Normal host development, the core launcher, CI and the existing build image remain unchanged.
Container verification follows in 3h, the checklist and local skill in 3i and 3j, and applications in steps 4–6.
No release credentials, signing, site generation or publication are involved.
