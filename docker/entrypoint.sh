#!/bin/sh
# File: docker/entrypoint.sh
# Created: 2026-12-18
# Description: Installs the baked server mod set into the writable data volume.
set -eu

mkdir -p /data/mods
for jar in /data/mods/*.jar; do
    if [ -f "$jar" ]; then
        rm -- "$jar"
    fi
done
cp /opt/homelab-modpack/mods/*.jar /data/mods/

for directory in config defaultconfigs resourcepacks; do
    if [ -d "/opt/homelab-modpack/$directory" ]; then
        mkdir -p "/data/$directory"
        cp -R "/opt/homelab-modpack/$directory/." "/data/$directory/"
    fi
done

if [ -f /opt/homelab-modpack/server.properties ]; then
    cp /opt/homelab-modpack/server.properties /data/server.properties
fi

exec /image/scripts/start "$@"
