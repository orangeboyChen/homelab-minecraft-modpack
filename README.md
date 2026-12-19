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

Run the **Release modpack** workflow on `main`. Enter an explicit version such
as `v1.0.3`, or leave it empty and select `major`, `minor`, or `patch`. An
explicit version takes priority. With no existing release tag, the bump starts
from `packVersion` in `packspec.json`; afterward it starts from the greater of
that version and the latest stable tag. Major resets minor and patch to zero;
minor resets patch to zero. The workflow stages `packVersion` for the build
without changing the committed spec.

The workflow pushes the server image to
`ghcr.io/orangeboychen/homelab-minecraft-modpack:X.Y.Z` first. The image is
based on `itzg/minecraft-server:java21`, runs NeoForge, and refreshes the
managed JARs in `/data/mods` at startup. Set `EULA=TRUE` when running it.
After the image push succeeds, the workflow creates GitHub Release `vX.Y.Z`
with GitHub-generated release notes and these exact asset names on every release:

- `mc-mod-client.zip`
- `mc-mod-server.zip`
- `modlist.md`

Once a release exists, the stable links are:

- [Latest client module pack](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/mc-mod-client.zip)
- [Latest server module pack](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/mc-mod-server.zip)
- [Latest mod list](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/modlist.md)
