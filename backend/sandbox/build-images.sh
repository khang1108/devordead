#!/usr/bin/env sh
# Build the four sandbox images used by backend/app/sandbox.py (BR3 / NFR02).
set -eu
cd "$(dirname "$0")"
DOCKER="${DEVORDEAD_DOCKER_BIN:-docker}"
"$DOCKER" build -t devordead-sbx-python:1 -f Dockerfile.python .
"$DOCKER" build -t devordead-sbx-node:1   -f Dockerfile.node .
"$DOCKER" build -t devordead-sbx-cpp:1    -f Dockerfile.cpp .
"$DOCKER" build -t devordead-sbx-java:1   -f Dockerfile.java .
echo "Sandbox images ready."
