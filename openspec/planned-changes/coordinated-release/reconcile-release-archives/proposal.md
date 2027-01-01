# Reconcile release archive ownership

[Coordinated release roadmap](../README.md) · Step 3i-c · CAUSEWAY-4087

## Ownership

Keep the historical change with the repository that implements the behaviour today.
Keep live specifications with the repository responsible for meeting their requirements.
An imported historical design describes the original implementation and does not reinstate a retired command.

| Step | Destination | Responsibility |
|---|---|---|
| [3c](../../../changes/archive/2026-12-30-establish-containerised-build-environment/proposal.md) | Workspace | Image selection, Core and viewer verification |
| [3e](../../../changes/archive/2026-12-31-add-parallel-container-ci/proposal.md) | Workspace | Hosted verification and comparisons |
| [3f](https://github.com/apache/causeway-build-image/blob/main/openspec/changes/archive/2026-12-31-move-build-logic-into-image/proposal.md) | Build image | Versioned executable build procedures |

Core retains the native development and launcher retirement records, including steps 3d and 3h.
Its current specifications cover the verification handoff, reactor inputs and independence of the primary CI pipelines.
Steps 3g, 3i-a and 3i-b already have workspace archives.

## Transfer and publication

- [x] Import proposal history, designs, tasks, deltas, reviews and test records from Core.
- [x] Check the original trees, authors and dates and record the [workspace mapping](../../../archive-transfer/README.md) and [image mapping](https://github.com/apache/causeway-build-image/blob/main/openspec/archive-transfer/README.md).
- [x] Link the roadmap to the destination archives and retire superseded planning drafts.
- [x] Publish both destinations using merges that preserve both parents.
- [x] Verify that each filtered tip is reachable from the corresponding remote main branch and compare the recorded archive trees at the import commits.
- [x] Remove only the three transferred directories from Core and check incoming links in a separate change.

## Verification

On 2027-01-01, both import merges and their filtered second parents were reachable from the published main branches of Workspace (`f47b9ce`) and Build image (`b5805f7`).
All three archive trees matched the Core snapshot at the import commits.
The later Core correction to the step 3g link was already present in the build image copy.

The separate Core cleanup follows the [transfer procedure](https://github.com/apache/causeway/blob/main/openspec/archive-transfer.md).
It removes the duplicate archives for 3c, 3e and 3f and redirects the retained 3d design to the workspace copy of 3c.
Core retains its live specifications and the original Git history.
