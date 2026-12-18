# File: Dockerfile
# Created: 2026-12-18
# Description: Packages the pinned server mod set into a Minecraft server image.
FROM itzg/minecraft-server:java21

ARG MC_VERSION
ARG NEOFORGE_VERSION
ARG PACK_VERSION

ENV TYPE=NEOFORGE \
    VERSION=${MC_VERSION} \
    NEOFORGE_VERSION=${NEOFORGE_VERSION}

LABEL org.opencontainers.image.title="homelab-minecraft-modpack" \
      org.opencontainers.image.version="${PACK_VERSION}"

COPY .release/server/ /opt/homelab-modpack/
COPY docker/entrypoint.sh /opt/homelab-entrypoint.sh

ENTRYPOINT ["/bin/sh", "/opt/homelab-entrypoint.sh"]
