<!--
File: AGENTS.md
Created: 2026-12-18
Description: Repository rules for the homelab Minecraft modpack.
-->

# Agent and contributor rules

This repository contains the source specification, pinned CurseForge lock,
checksums, and release automation for the Minecraft modpack. Read this file,
`README.md`, and the files you intend to change before editing.

## Language and commits

- Write code, comments, documentation, workflow names, commit messages, and PR
  titles in English. Mod display names may retain their official spelling.
- Use Conventional Commits for every commit and PR title, such as
  `fix(ci): verify server archive` or `feat(pack): add a mod`.
- Send content changes through pull requests. Squash merge after required
  checks pass. Do not push code directly to `main`.

## Pack data

- `packspec.json` contains editable CurseForge project slugs, never resolved
  project IDs, file IDs, API keys, or local JAR paths.
- `locks/dependencies/` pins exact CurseForge files and may be committed.
- `mods.sha256` contains the expected SHA-256 of every locked JAR. Update the
  spec, lock, and hash list together when changing mods. Confirm a new lock's
  project and file IDs before replacing the existing lock: `mcmod lock` may
  select newer files.
- Keep the client/server scopes accurate. The server image and server ZIP must
  exclude client-only mods.
- Never commit `.mcmod/`, `.release/`, `dist/`, `releases/`, downloaded JARs,
  archives, `.env`, or secrets.

## Checks before a PR

Run `python3 -m unittest discover -s tests -v`,
`python3 scripts/release.py verify --target client --archive <client.zip>`,
and the equivalent server check after building with the pinned mcmod CLI.
Run `sh -n docker/entrypoint.sh` and `actionlint` for workflow changes. A PR
must pass `.github/workflows/ci.yml`, including a real CLI build, hash checks,
and a server-image build.

## Release contract

- Manual releases run only from `main`. A supplied `vX.Y.Z` version takes
  precedence over the bump selector. Otherwise, bump `major`, `minor`, or
  `patch` from the greater of the latest stable tag and `packVersion`.
- `major` increments X and resets Y/Z; `minor` increments Y and resets Z;
  `patch` increments Z. An explicit version must exceed the latest stable tag.
- Release tags use `vX.Y.Z`; GHCR image tags use `X.Y.Z` without `v`.
- The stable asset names for every release are `mc-mod-client.zip`,
  `mc-mod-server.zip`, and `modlist.md`. Keep these exact names so
  `/releases/latest/download/<asset>` remains valid across versions.
- Publish the GitHub Release and attach assets only after the server image has
  been pushed successfully to GHCR.
