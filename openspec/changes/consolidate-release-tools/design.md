## Context

The release checklist records intent before running an operation and verifies evidence before advancing.
The guide assumes local tool installations, writable sources and an extra causewaystuff CLI for project indexes.
The 3i-d image already contains the tools needed for configuration pages, licence reports and a local preview.

## Goals / Non-Goals

Exercise the real pinned sources without changing checkouts, the image digest, CI or publishing sites.
Keep existing schema 1–4 releases readable and executable.
Project index regeneration, correcting licence findings, approving publication and the staged ZIP remain separate work.

## Decisions

Use schema 5 to bind two candidate steps to fixed workspace operations.
Feed archives of the selected Core and viewer revisions into fresh image containers.
Use the pinned Antora UI bundle for the site and a clean output directory for each run.
Keep only fixed result codes and input identities in release history.
Invalidate reports when the image or relevant source pins change.
Reject missing reports, unresolved licence findings and missing generated pages even after a zero exit.
Run an explicit loopback preview with serve against the generated site, separately from generation, so the checklist never waits for a server to stop.
Use fixed commands and a fresh output mount without Git credentials, user caches or publishing destinations.

Keep full verification logs local.
Derive concise progress from the same stream used to verify pinned inputs, Maven success and the expected viewer suites.
Present actionable failure and recovery instructions without embedding raw output in the release records.

## Risks / Trade-offs

Maven downloads and Kroki rendering need network access.
The preview uses checked-in project indexes and represents a local review, not production publication.
Repeated builds cost time but avoid reusing stale output.

## Independent execution and recorded skips

Use the pinned operation and existing evidence checks for `release try STEP`.
Require current inputs, no unresolved attempt and completed software preparation before trying downstream checks.
Use fresh local output for each trial and keep the website preview on loopback.
Schema 6 extends the existing skip flag to automated candidate checks.
Enable only website generation in this procedure and store the confirmed reason as a manual decision without build evidence.
