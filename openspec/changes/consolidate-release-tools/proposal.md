## Why

Step 3i-e lets a release manager collect licence evidence and preview the documentation using the toolchain already checked by 3i-d.
Long build transcripts currently obscure which step is running and whether it succeeded.

## What Changes

- Run RAT, dependency licence collection and the Groovy report against pinned sources.
- Regenerate configuration pages using Groovy and Pandoc and build a local Antora preview with Kroki and the pinned UI.
- Show concise progress and results for automated checks while retaining complete local logs for diagnosis.
- Preserve earlier pinned checklists and the manual Core guide.
- Keep credentials, approval for external actions, staging and publication outside these checks.
- Allow out-of-order trials without recording results and permit a confirmed website skip under the new procedure.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `release-checklist` covers pinned automated licence and site checks, local preview and readable execution evidence.

## Impact

Changes affect the workspace CLI, procedure, tests, release guide and Core documentation.
Use the existing 3i-d image without changing the image, primary CI or publication repositories.
