## 1. Workspace inputs

- [x] 1.1 Confirm public core, nested viewer and Antora revisions and add the two direct gitlinks with canonical URLs and explicit development branches in .gitmodules.
- [x] 1.2 Seed build-image.lock from the reviewed core digest and validate its format without pulling or running the image.
- [x] 1.3 Add the packaging-only root POM and ignore publishing clones, transient plans, caches, logs and generated outputs while keeping release records trackable.

## 2. Host launcher

- [x] 2.1 Add thin build.sh argument handling, root discovery, help and a shared Git inspection layer with path, remote, branch and worktree safeguards.
- [x] 2.2 Implement offline status with recursive expected, staged and checked-out revisions, dirty state, publishing availability and image selection.
- [x] 2.3 Implement repeatable pinned source initialisation and independent site clones by default, with --no-publishing and recovery from incomplete setup.
- [x] 2.4 Implement update preview from the configured branches, resolving the proposed viewer from core and recording the exact plan outside Git.
- [x] 2.5 Implement guarded update --apply, stale-plan refusal and safe retry after partial progress, leaving direct pin differences unstaged.

## 3. Verification and operator guidance

- [x] 3.1 Add disposable Git fixtures covering fresh and repeated init, offline status, paths containing spaces, independent site clones and source-only operation with inaccessible publishing remotes.
- [x] 3.2 Exercise stale previews, wrong remotes, unsafe paths, local-only commits, dirty and mixed-ending checkouts, divergent targets, missing objects and interrupted operations without losing work.
- [x] 3.3 Reproduce a tagged workspace in a second clone after upstream tips advance and compare all recursive pins and the image digest, including a viewer tip ahead of the core selection.
- [x] 3.4 Replace the README placeholder and update AGENTS.md with host prerequisites, IntelliJ import, commands, verification, recovery, release branch usage and the boundaries of later automation.
