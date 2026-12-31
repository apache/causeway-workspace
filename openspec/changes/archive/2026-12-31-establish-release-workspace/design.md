## Context

The workspace at `d1d0184` contains a placeholder README and shared skills.
Core already owns a viewer gitlink and a versioned container interface.
The image accepts staged inputs and committed archives for builds.
Managing host checkouts requires Git and filesystem access, so it belongs in the workspace.

## Goals / Non-Goals

Make a fresh directory per quarterly release disposable and a committed candidate reproducible.
Allow inspection and source preparation with host Git and Bash on macOS and Linux without Docker, Maven, credentials for deployment or a sibling checkout.
Keep native development independent.
Leave build execution, changing the core viewer pin, signing, external writes and workflow automation to their respective owners and later steps.

## Decisions

### Store each input once

Keep the thin launcher at the root and separate host Git helpers under `scripts/`.
Resolve paths relative to the workspace root and quote them, including directories containing spaces.
Use canonical public Apache GitHub URLs for new clones.

| Path | Selection | Update source |
|---|---|---|
| `repos/causeway` | Workspace gitlink | `apache/causeway` branch `main` |
| `repos/causeway/viewers/webcomponents` | Selected core commit's gitlink | No independent branch |
| `repos/causeway-antora` | Workspace gitlink | `apache/causeway-antora` branch `master` |
| `build-image.lock` | Reviewed image reference with SHA-256 digest | Explicit review only |
| `publishing/causeway-site-staging` | Ignored clone of `apache/causeway-site` | `asf-staging` |
| `publishing/causeway-site-production` | Separate ignored clone of the same remote | `asf-site` |

Use `.gitmodules` branch values only for discovering updates.
Record the two source revisions as gitlinks without a parallel hash manifest.
At implementation confirm public availability of the initial revisions.
Core `754b68643d4` selects viewer `c081e904a4f`.
Recheck Antora's current master after the skills rollout.
Seed the image lock from [core's reviewed lock](https://github.com/apache/causeway/blob/754b68643d4a03479a9e73ce1c3539e85d0c49e6/scripts/ci/build-image.lock).
The current reference uses the interim Docker Hub namespace.
Validate the digest syntax locally and defer pulling and probing the image to 3h.
Changing a gitlink must never refresh the digest.

### Initialise and inspect

A release manager starts a fresh clone and a working branch.

```sh
git clone https://github.com/apache/causeway-workspace.git 4.0.0-M3
cd 4.0.0-M3
git switch -c release/4.0.0-M3
./build.sh init
./build.sh status
```

Initialise the direct and nested sources at recorded commits and create both ordinary publishing clones by default.
A reviewer can instead clone a candidate tag and run `./build.sh init --no-publishing`.
This skips both site checkouts completely, even if they already exist.
A later default init can add them.
Existing site clones stay on their current commits on the expected branches.
Never pull, copy site data, index or push as a side effect.
Site branch tips are destinations and do not determine the candidate.

Make status local and read-only, even before initialisation or without a network.
Show expected and actual inputs, dirty or missing paths, local branch or detached state, the locked image and optional publishing availability.
Distinguish workspace HEAD, staged gitlinks and checked-out revisions so pending pin changes remain visible.
An absent optional site cannot prevent source-only work.

### Select new inputs deliberately

1. Run `./build.sh update` to fetch direct branch tips and resolve the viewer from the proposed core commit.
   Show current and proposed commit IDs, including any viewer change.
   Keep the preview under ignored local state with its workspace revision, targets and selected commits.
   Fetching and writing this preview must leave checkouts and the index untouched.
2. Run `./build.sh update --apply` on a working branch to revalidate the same plan.
   Refuse missing or stale plans and request a new preview if any inputs or targets moved.
   Require fast-forward development updates for direct sources and allow core to select an earlier viewer revision deliberately.
   Refuse updates from a detached candidate checkout.
3. Advance the source checkouts only, leaving direct Git differences unstaged.
   Inspect `git diff --submodule=log` and the nested viewer through status.
   Stage the reviewed direct gitlinks explicitly and commit them in the workspace.
   No helper commits, tags, pushes or independently stages a viewer revision.

### Protect local work and recover

Preflight all affected paths before moving any checkout.
Check repository identity, expected remotes and branches, local-only commits, dirty or untracked files, conflicting index entries, path escapes and the availability of selected objects.
Validate nested URLs before fetching.
Preserve existing work and explain the offending path, expected and actual state and safe next action.
A fresh staging clone can report mixed line endings in historic HTML.
Diagnose this separately by comparing raw bytes with the indexed blob, without blanket exceptions for generated paths or normalising content.

Reuse valid completed checkouts on retry.
For incomplete or unrecognised directories stop with recovery instructions rather than deleting them.
For an interrupted update retain old and proposed revisions and report which moves completed.
Resume only if each affected checkout still matches a known safe state.
A committed workspace tag can always be reconstructed in another directory provided the pinned objects remain available.

### Keep release history independent of transient state

Ignore publishing clones, caches, logs, preview plans and generated output.
Keep tracked procedure definitions and non-sensitive release records eligible for Git under `procedures/release/` and `releases/<version>/`.
Step 3i introduces their schema and the distinction between release-wide and candidate-specific evidence.
Do not create a fictitious candidate or store credentials.
Use a packaging-only root POM without child modules so IntelliJ can open an empty workspace without starting builds.

## Risks / Trade-offs

Default initialisation downloads two large site clones.
Document the opt-out prominently and use it for source-only verification.
Git operations across independent repositories are not atomic, so recovery must be tested at intermediate states.
A pinned Antora checkout alone cannot guarantee reproducible site output while playbooks read mutable URLs.
Step 9 must consume the local bundle and record additional documentation inputs.
