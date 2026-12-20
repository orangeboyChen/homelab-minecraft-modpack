<!--
File: README.md
Created: 2026-12-18
Description: Explains the modpack specification, checks, and release artifacts.
-->

# homelab-minecraft-modpack

Minecraft 1.21.1 / NeoForge 21.1.268 pack with 21 shared mods, six client
mods and one server mod. The lock pins 27 CurseForge files and Server
Enhanced Mod v1.0.6 from GitHub Releases.

Server Enhanced Mod uses the release asset pattern
`serverenhancedmod-{loader}-{mcVersion}-*.jar`. When changing Minecraft
or the loader, choose a tag that publishes a matching JAR, run
`mcmod lock` and review the selected files before committing.

## Run the server

Use [compose.yaml](compose.yaml) with Docker Compose. Choose a published
image tag from [Releases](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases).
For example, tag `v1.21.1-1` corresponds to
`ghcr.io/orangeboychen/homelab-minecraft-modpack:1.21.1-1`. Set
`MINECRAFT_IMAGE` to the full image reference in `.env` to change it.

After accepting the [Minecraft EULA](https://aka.ms/MinecraftEULA), create
`.env` next to the Compose file. On Linux use the numeric owner and group
of your dedicated data directory, available via `id -u` and `id -g` for
the current account. The defaults are shown below.

```dotenv
EULA=TRUE
MC_UID=1000
MC_GID=1000
MC_MEMORY=4G
```

```sh
mkdir -p data
docker compose up -d
docker compose logs -f minecraft
```

The image includes the pinned NeoForge and Minecraft server runtime. On first
start it seeds the runtime into `data/`, where subsequent starts reuse it.
Wait for `Done` and check `docker compose exec minecraft mc-health`. Allow
TCP and UDP on port 25565 for Minecraft and Sable. The Compose file publishes
these ports on all host interfaces. RCON is disabled by default and metrics
stay internal.

Simple Voice Chat uses UDP port 24454, which Compose also publishes. Allow
that port through your firewall and forward it if players connect through a
router. Players need the client pack to use voice chat. See the
[Simple Voice Chat server setup guide](https://modrepo.de/minecraft/voicechat/wiki/server_setup).

### Data and configuration

The server uses `./data` as its writable `/data`. Use a dedicated directory
because the base image can change ownership recursively on startup.
The image supplies the pinned JARs. Stop the server with `docker compose stop`
before editing the following files or restoring backups.

| Host path | Purpose |
| --- | --- |
| `data/world/` | World, dimensions and player data for the default level name |
| `data/server.properties` | Game settings, including MOTD and level name |
| `data/config/` | Mod configuration, including `serverenhancedmod-server.toml` |
| `data/defaultconfigs/` | Templates for new worlds |
| `data/world/serverconfig/` | World-specific overrides supported by individual mods |
| `data/ops.json`, `data/whitelist.json` | Operators and allowed players |

Place custom files there before first start or edit generated files while
stopped. For example, set `port = 0` under `[prometheus]` in
`data/config/serverenhancedmod-server.toml` to disable the metrics endpoint.
The image seeds missing defaults and preserves edits. Minecraft may
reformat properties when saving. Keep webhook credentials in private
runtime configuration. Never put them in the pack or image.

For upgrades, stop the server, back up the entire `data/` directory
without following symbolic links, change `MINECRAFT_IMAGE`, then run
`docker compose pull` and `docker compose up -d`. Keep the UID and GID
stable. Test Minecraft version changes on a copy of the world first.

## Local checks

Both GitHub Actions workflows use the published mcmod CLI
`v0.1.1-canary.2`, with checksum and OIDC attestation verification. Run the
same CLI locally to check the pack:

```sh
mcmod validate
mcmod validate --lock locks/dependencies/1.21.1-neoforge.json
mcmod build --build-type all
```

CI checks both generated ZIPs and prepares `mc-mod-client.zip`,
`mc-mod-server.zip`, `modlist.md`, and `modpack-manifest.json`. It stages the
server ZIP contents under `.release/server/` for the Docker build. Generated
downloads, archives, and image contents are ignored by Git.

The expected client and server archives contain 27 and 22 JARs respectively.

## Pull request checks

`.github/workflows/ci.yml` checks English Conventional Commit subjects and
PR titles, workflow syntax, the pinned mcmod build, both ZIP archives, and a
local server-image build. An offline container test verifies UID/GID,
config seeding and restart behavior without accepting the EULA or running
the game.

A separate step starts the built server image with a fresh world and
runs the client ZIP under Xvfb with Java 21 and NeoForge. The test requires
`PackSmoke` to join the game and remain online for 20 seconds. Only the
disposable CI server uses `EULA=TRUE` and offline authentication on a
loopback port. No Microsoft credentials or existing worlds are used.
These checks run on pull requests and on `main`.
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
based on `itzg/minecraft-server:java21`, runs NeoForge, and includes the server JARs.
After the image push succeeds, the workflow creates GitHub Release `v1.21.1-10`
with GitHub-generated release notes and these exact asset names on every release:

- `mc-mod-client.zip`
- `mc-mod-server.zip`
- `modlist.md`
- `modpack-manifest.json`

The manifest is generated from the packaged ZIPs and includes the pack,
Minecraft, and NeoForge versions. Each client and server entry lists its
archive name and packaged mods with their names, JAR filenames, and declared
versions. A JAR without a declared version is listed with a null version.

Once a release exists, the stable links are:

- [Latest client module pack](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/mc-mod-client.zip)
- [Latest server module pack](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/mc-mod-server.zip)
- [Latest mod list](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/modlist.md)
- [Latest release metadata](https://github.com/orangeboyChen/homelab-minecraft-modpack/releases/latest/download/modpack-manifest.json)
