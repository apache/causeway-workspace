# Apache Causeway workspace agent guidance

Work from the repository root.
Write Markdown prose with one sentence per source line.
Follow the [branch and commit conventions](.agents/standards/commit-messages.md).

## Verification

Run applicable checks and report failures, skips and unverified behaviour.
Check `git diff --check` and `git diff --cached --check`.
For documentation and agent instructions, check formatting, links, examples and local skill references.

Check the [workspace README](README.adoc) against `./build.sh --help` and the paths in the launcher.
Run `bash -n` on each of `build.sh`, `setup-release.sh`, `scripts/*.sh` and `tests/*.sh` separately.
Run `bash tests/workspace.sh` with Bash and recent Git.
It creates temporary repositories and redirects Git to local fixtures without release credentials, network access or publication.
For POM changes run `mvn -o -q validate`.
The host commands work without an agent, sibling checkout or Docker.
Run `ruby tests/workflow.rb` with Ruby and its standard library to test the CI shell steps and matrix using simulated outcomes.
Both suites are offline.
For checklist work run `./setup-release.sh` and then `.build/release-env/bin/python -B tests/test_release.py -v`.
The suite uses disposable clones, a local bare remote and simulated evidence.
Run `./build.sh release check-guide` with pinned core initialised, or supply `--core-dir` pointing to a repository containing that commit.
Review changes in guide prose as well as the heading comparison.
Never rehearse completion against real release records.
For live verification use the README commands with Linux containers, network access and the committed image digest.
Keep deployment settings outside this process.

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
