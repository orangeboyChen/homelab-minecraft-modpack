#!/bin/sh
# File: docker/entrypoint.sh
# Created: 2026-12-18
# Description: Prepares the pack as the Minecraft user before upstream configuration.
set -eu

pack=/opt/homelab-modpack
runtime=/opt/neoforge-runtime
manifest=.neoforge-manifest.json

if [ ! -w /data ] || [ ! -x /data ]; then
    echo "Minecraft needs a writable /data for UID $(id -u) and GID $(id -g)" >&2
    exit 1
fi

# Upstream can change the home UID while leaving the old primary group.
if [ "${SKIP_CHOWN_DATA:-false}" = false ] &&
    [ "$(stat -c %u /data)" = "$(id -u)" ] &&
    [ "$(stat -c %g /data)" != "$(id -g)" ]; then
    chgrp "$(id -g)" /data
fi

# Seed the bundled runtime before itzg checks for an existing installation.
if [ "${TYPE:-}" = NEOFORGE ] && [ -z "${NEOFORGE_INSTALLER:-}" ] && \
    [ "${NEOFORGE_FORCE_REINSTALL:-false}" = false ] && \
    printf '%s\n' "${VERSION:-}" "${NEOFORGE_VERSION:-}" | cmp -s "$runtime/versions" -
then
    if ! cmp -s "$runtime/$manifest" "/data/$manifest" || \
        ! cmp -s "$runtime/run.sh" /data/run.sh || \
        [ ! -s "/data/libraries/net/neoforged/neoforge/$NEOFORGE_VERSION/unix_args.txt" ]
    then
        rsync -rt --chmod=Du+rwx,Fu+rw "$runtime/libraries/" /data/libraries/
        install -m 0750 "$runtime/run.sh" /data/run.sh
        install -m 0640 "$runtime/$manifest" "/data/$manifest"
    fi
fi

# A directory link keeps the JARs in the image across container upgrades.
if [ ! -e /data/mods ] && [ ! -L /data/mods ]; then
    ln -s "$pack/mods" /data/mods
elif [ ! -d /data/mods ]; then
    echo "Invalid mods directory in /data" >&2
    exit 1
fi

for directory in config defaultconfigs resourcepacks; do
    if [ -d "$pack/$directory" ]; then
        mkdir -p "/data/$directory"
        rsync -r --chmod=Du+rwx,Fu+rw --ignore-existing "$pack/$directory/" "/data/$directory/"
    fi
done

if [ -f "$pack/server.properties" ] && [ ! -e /data/server.properties ] && [ ! -L /data/server.properties ]; then
    install -m 0640 "$pack/server.properties" /data/server.properties
fi

exec /image/scripts/start-configuration-upstream "$@"
