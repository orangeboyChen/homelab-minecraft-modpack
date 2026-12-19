<!--
File: AGENTS.md
Created: 2026-12-18
Description: Repository rules for the homelab Minecraft modpack.
-->

# Agent and contributor rules

This repository contains the source specification, pinned dependency lock,
and release automation for the Minecraft modpack. Read this file,
`README.md`, and the files you intend to change before editing.

## Language and commits

- Write code, comments, documentation, workflow names, commit messages, and PR
  titles in English. Mod display names may retain their official spelling.
- Use Conventional Commits for every commit and PR title, such as
  `fix(ci): verify server archive` or `feat(pack): add a mod`.
- Send content changes through pull requests. Squash merge after required
  checks pass. Do not push code directly to `main`.

## Pack data

- `packspec.json` contains CurseForge slugs and GitHub Release selectors, never resolved
  project IDs, file IDs, API keys, or local JAR paths.
- `locks/dependencies/` pins exact CurseForge files and GitHub assets and may be committed.
- Update the spec and lock together when changing mods. Confirm a new lock's
  project and file IDs before replacing the existing lock: `mcmod lock` may
  select newer files.
- Keep the client/server scopes accurate. The server image and server ZIP must
  exclude client-only mods.
- Never commit `.mcmod/`, `.release/`, `dist/`, `releases/`, downloaded JARs,
  archives, `.env`, or secrets.

## Checks before a PR

Run the pinned mcmod CLI's `validate` and `build --build-type all` commands.
Both workflows install `v0.1.1-canary.2` from the mcmod CLI Release and verify
its checksum and GitHub OIDC attestation before running it. GitHub `latest`
does not select this prerelease.
Run `sh -n docker/entrypoint.sh` and `actionlint` for workflow changes. A PR
must pass `.github/workflows/ci.yml`, including a real modpack build with the
CLI, archive integrity checks, a server-image build and a real client join.
Keep the CI game test on a disposable server with a loopback port. Never
apply its offline authentication or EULA settings to the released image.
Run `docker compose config --quiet` and the offline startup check in CI
when changing the image. Test only with isolated data, never a live world.
Keep runtime credentials and data out of Git and the Docker build context.
Preserve existing configuration on restart. Keep EULA acceptance opt-in.

## Release contract

- Manual releases run only from `main`. Use `v<MC>-<number>` for GitHub and
  `<MC>-<number>` for GHCR. Start at 1 for each Minecraft version and
  increment its highest number by one unless a higher number is supplied.
- The stable asset names for every release are `mc-mod-client.zip`,
  `mc-mod-server.zip`, and `modlist.md`. Keep these exact names so
  `/releases/latest/download/<asset>` remains valid across versions.
- Publish the GitHub Release and attach assets only after the server image has
  been pushed successfully to GHCR.
- Let GitHub generate the Release body with `--generate-notes`.
