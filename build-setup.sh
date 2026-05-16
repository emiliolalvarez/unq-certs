#!/usr/bin/env bash
# Builds the setup wizard binary.
# Run from the project root.
#
# Usage:
#   ./build-setup.sh              # native Go (if installed)
#   ./build-setup.sh --docker     # Linux AMD64 (server default)
#   ./build-setup.sh --docker-mac # macOS ARM64 (Apple Silicon)
#   ./build-setup.sh --docker-linux-amd64 # Linux x86_64

set -euo pipefail

SCRIPT_DIR="scripts/setup"
OUTPUT="./setup"

build_docker() {
  local goos="$1" goarch="$2"
  echo "Building via Docker (${goos}/${goarch})..."
  docker run --rm \
    -v "$(pwd):/project" \
    -w "/project/${SCRIPT_DIR}" \
    -e GOOS="${goos}" \
    -e GOARCH="${goarch}" \
    golang:1.23-alpine \
    sh -c "go mod download && go build -o /project/setup ."
}

case "${1:-}" in
  --docker)
    build_docker linux arm64
    ;;
  --docker-mac)
    build_docker darwin arm64
    ;;
  --docker-linux-amd64)
    build_docker linux amd64
    ;;
  *)
    echo "Building with local Go toolchain..."
    pushd "${SCRIPT_DIR}" > /dev/null
    go mod download
    go build -o "../../setup" .
    popd > /dev/null
    ;;
esac

echo "Binary ready: ${OUTPUT}"
echo "Run from the project root: ./setup"
