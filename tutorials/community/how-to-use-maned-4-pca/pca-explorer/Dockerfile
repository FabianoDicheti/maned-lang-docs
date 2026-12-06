# PCA Explorer in a container: Debian + the official Maned installer + the
# programs and page of tutorials/PCA-tutorial.
#
# The build context is tutorials/ (see docker-compose.yml), so the image is
# always built from the canonical PCA-tutorial sources rather than a copy that
# could drift. Dockerfile.dockerignore keeps the rest of tutorials/ out of the
# context.
FROM debian:bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*

ARG MANED_VERSION=0.4.3
RUN curl -fsSL https://fabianodicheti.github.io/maned/install.sh \
      | sh -s -- --version "$MANED_VERSION" --prefix /opt/maned
ENV PATH=/opt/maned/bin:$PATH

WORKDIR /app
COPY PCA-tutorial/ /app/
COPY community/how-to-use-maned-4-pca/pca-explorer/serve.sh /app/serve-docker.sh

EXPOSE 8090 8091
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s \
  CMD curl -fs http://127.0.0.1:8090/health >/dev/null && curl -fs http://127.0.0.1:8091/health >/dev/null || exit 1
CMD ["sh", "/app/serve-docker.sh"]
