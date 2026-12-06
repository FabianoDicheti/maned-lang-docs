#!/bin/sh
# Container entrypoint: the two maned-serve processes of PCA-tutorial/serve.sh,
# listening on 0.0.0.0 - inside a container 127.0.0.1 is unreachable from the
# published ports.
#   features.mnd on :8090, which also serves web/
#   pca.mnd      on :8091, which the page reaches by CORS
#
# The page calls the PCA server at "its own port + 1", so keep the two ports
# consecutive. CORS_ORIGIN must be the exact address the browser opens.
set -e
cd /app

maned-serve features.mnd --port 8090 --host 0.0.0.0 --workers 8 --static web &
FEATURES=$!
maned-serve pca.mnd --port 8091 --host 0.0.0.0 --workers 8 \
  --cors "${CORS_ORIGIN:-http://localhost:8090}" &
PCA=$!
trap 'kill "$FEATURES" "$PCA" 2>/dev/null' INT TERM EXIT

echo "open http://localhost:8090"
wait
