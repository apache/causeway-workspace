# Apache Causeway workspace agent guidance

Work from the repository root.
Write Markdown prose with one sentence per source line.
Follow the [branch and commit conventions](.agents/standards/commit-messages.md).

## Verification

Run applicable checks and report failures, skips and unverified behaviour.
Check `git diff --check` and `git diff --cached --check`.
For documentation and agent instructions, check formatting, links, examples and local skill references.

The [workspace README](README.adoc) is a placeholder.
Check AsciiDoc headings, links and command examples against files present in this checkout.
There is currently no build, test runner or release command here.
Do not assume sibling checkouts or a populated release workspace.
When executable tooling is introduced, document its prerequisites and verification steps here.

## OpenSpec

OpenSpec is optional.
Use the OpenSpec CLI and the [local workflow](.agents/standards/openspec-workflow.md).
Start with `$openspec` for routing or `$openspec-oneshot` for a complete change.
Keep one active change per worktree.
By default have a second agent run `openspec-review` after implementation and before archive.
Commit its report separately and only push on request.
Run `openspec validate "<name>" --type change --strict` before archive and validate affected specs after sync.
Keep the synced specs and archived change together.

## Updating shared skills

Use the [lock](.agents/upstream.lock) to identify the reviewed [shared source](https://github.com/apache/causeway-agent-skills).
Propose shared changes upstream and keep project guidance here.
Set `tool` to the absolute path of the reviewed checkout's `scripts/sync.sh` and `revision` to the reviewed full commit ID.
From this repository root preview with `"$tool" --revision "$revision"`.
Review the plan, apply with `"$tool" --revision "$revision" --apply` and repeat the preview.
Keep the default layout without `--harness` and commit the managed files and lock together.
