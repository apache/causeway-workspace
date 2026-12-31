# Step 4a verification

Use disposable local clones of causeway-build-image at `790f9f6`, causeway-workspace at `cffcef5` and causeway-agent-skills at `55d9a3a451f65ca50c9bae48f88ee7e0e3ee1c59`.
Use Git, Python 3, Bash, Codex and Pi.
Set `tool` to the absolute path of the source clone's `scripts/sync.sh` and `revision` to the full source ID above.
Discard all disposable clones and test profiles afterwards.

## MT-1 — Standalone skill discovery

**Given** a clean consumer clone and empty trusted test profiles without global skills, start each harness at the clone root.
**When** requesting `skills/list` for that root after initializing `codex app-server`, compare the result with `{"type":"get_commands"}` in `pi --approve --mode rpc --no-session`.
**Then** expect the nine names from `ls .agents/skills/*/SKILL.md` once each, with every resolved source under this clone.
Check the lock's 17 entries against `shasum -a 256` and `git ls-files -s` and confirm no harness links.

Result:

## MT-2 — Local verification and independent adoption

**Given** both clean clones, follow the local links in AGENTS.md and compare instructions with the tracked project files.
**When** running `"$tool" --revision "$revision" --apply` in each clone, inspect `git status --porcelain`.
**Then** expect no changes and checks specific to the project.
For build-image compare all three Docker commands with the verify workflow.
For workspace verify the AsciiDoc title and absence of a build entry point.

Result:

## MT-3 — Repeat or defer a revision

**Given** only the disposable source clone, append a test sentence to `standards/commit-messages.md` and commit locally with `git commit -m "adds test sentence" -- standards/commit-messages.md`.
**When** setting `next` to that clone's new `git rev-parse HEAD`, run `"$tool" --revision "$next" --apply` from the disposable build-image root only.
**Then** expect `git diff --name-only` to list only `.agents/standards/commit-messages.md` and `.agents/upstream.lock`.
Confirm workspace still has the pilot lock and a clean tree.
Repeat the update there and expect the same two paths with AGENTS.md unchanged in both.

Result:

## Recorded results

Codex 0.178.0 and Pi 1.6.1 each reported nine distinct local skills in both clones.
No model access was needed for discovery.
Hashes, Git modes, local references and project checks matched and both repeat applications reported `Already up to date`.
Workspace stayed clean while build-image adopted the fixture revision.
Each update changed only the standard and lock.
No image build, release or publication was needed for these documentation and agent files.
