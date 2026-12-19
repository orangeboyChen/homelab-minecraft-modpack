<!--
File: README.md
Created: 2026-12-18
Description: Explains the modpack specification, checks, and release artifacts.
-->

# homelab-minecraft-modpack

Minecraft 1.21.1 / NeoForge 21.1.219 pack with 19 shared mods, six client
mods and one server mod. The lock pins 25 CurseForge files and Server
Enhanced Mod from GitHub Releases. The server archive matches the 20
active JARs from the reference server by name and SHA-256.

Server Enhanced Mod v1.0.3 predates Minecraft-specific filenames. This
pack only accepts that legacy asset on NeoForge for Minecraft 1.21.1.
When upgrading, select a published tag with a matching build, use
`serverenhancedmod-{loader}-{mcVersion}-*.jar` as its `assetPattern`,
and run `mcmod lock` again. Review the selected files before committing.

## Local checks

Both GitHub Actions workflows use the published mcmod CLI
`v0.1.1-canary.1`, with checksum and OIDC attestation verification. Run the
same CLI locally to check the pack:

```sh
mcmod validate
mcmod validate --lock locks/dependencies/1.21.1-neoforge.json
mcmod build --build-type all
```

CI checks both generated ZIPs and prepares stable release assets named
`mc-mod-client.zip`, `mc-mod-server.zip`, and `modlist.md`. It stages the
server ZIP contents under `.release/server/` for the Docker build. Generated
downloads, archives, and image contents are ignored by Git.

The pinned CLI built a 25-JAR client ZIP and a 20-JAR server ZIP from the
committed lock. Both ZIPs passed integrity checks. This checks the archives,
not Minecraft runtime behavior.

## Pull request checks

`.github/workflows/ci.yml` checks English Conventional Commit subjects and
PR titles, workflow syntax, the pinned mcmod build, both ZIP archives, and a
local server-image build. The same build check runs on `main`.
See [AGENTS.md](AGENTS.md) for contribution rules.

## Manual releases

Run **Release modpack** on `main`. Leave the number empty to publish the
next release for the Minecraft version in `packspec.json`. The sequence
starts at 1 for each game version. An optional positive integer must
exceed the highest number already tagged for that game version.
For example, after `v1.21.1-9`, the next tag is `v1.21.1-10`. The first
release for 1.21.2 would be `v1.21.2-1`. The workflow stages the selected
version in `packVersion` without changing the committed spec.

The workflow pushes the server image to
`ghcr.io/orangeboychen/homelab-minecraft-modpack:1.21.1-10` first. The image is
based on `itzg/minecraft-server:java21`, runs NeoForge, and refreshes the
managed JARs in `/data/mods` at startup. Set `EULA=TRUE` when running it.
After the image push succeeds, the workflow creates GitHub Release `v1.21.1-10`
with GitHub-generated release notes and these exact asset names on every release:

- `mc-mod-client.zip`
- `mc-mod-server.zip`
- `modlist.md`

Once a release exists, the stable links are:

- [Latest client module pack](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/mc-mod-client.zip)
- [Latest server module pack](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/mc-mod-server.zip)
- [Latest mod list](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/modlist.md)
