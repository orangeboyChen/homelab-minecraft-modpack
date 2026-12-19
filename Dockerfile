# File: Dockerfile
# Created: 2026-12-18
# Description: Runs the pinned server pack with the upstream Minecraft launcher.
FROM itzg/minecraft-server:java21

ARG MC_VERSION
ARG NEOFORGE_VERSION

ENV TYPE=NEOFORGE \
    VERSION=${MC_VERSION} \
    NEOFORGE_VERSION=${NEOFORGE_VERSION} \
    OVERRIDE_SERVER_PROPERTIES=false \
    ENABLE_RCON=false \
    UMASK=0027

# Install outside /data so a runtime volume cannot hide the bundled files.
RUN mkdir -p /opt/neoforge-runtime && \
    mc-image-helper install-neoforge \
      --minecraft-version="$MC_VERSION" \
      --neoforge-version="$NEOFORGE_VERSION" \
      --output-directory=/opt/neoforge-runtime && \
    test -s /opt/neoforge-runtime/.neoforge-manifest.json && \
    test -s /opt/neoforge-runtime/run.sh && \
    printf '%s\n' "$MC_VERSION" "$NEOFORGE_VERSION" > /opt/neoforge-runtime/versions

ARG PACK_VERSION

LABEL org.opencontainers.image.title="homelab-minecraft-modpack" \
      org.opencontainers.image.version="${PACK_VERSION}"

COPY --chmod=a=rX .release/server/ /opt/homelab-modpack/

# Keep the upstream entrypoint and its UID/GID handling. Prepare the pack
# after privilege drop and before server.properties is generated.
RUN test -x /image/scripts/start-configuration && \
    mv /image/scripts/start-configuration /image/scripts/start-configuration-upstream
COPY --chmod=755 docker/entrypoint.sh /image/scripts/start-configuration
