#!/usr/bin/env bash
# Generate Python protobuf stubs for one service from proto/*.proto.
# Usage: scripts/gen_proto.sh <service-name>
set -euo pipefail

SERVICE="${1:?usage: gen_proto.sh <service-name>}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$ROOT_DIR/services/$SERVICE/myolink_pb"
PYTHON="${PYTHON:-$ROOT_DIR/.venv/bin/python}"

# Use grpc_tools' bundled protoc so the generated code's required runtime
# version always matches the `protobuf` package actually installed (the
# Homebrew protoc binary can outpace what's published on PyPI).
mkdir -p "$OUT_DIR"
"$PYTHON" -m grpc_tools.protoc \
  --proto_path="$ROOT_DIR/proto" \
  --python_out="$OUT_DIR" \
  "$ROOT_DIR"/proto/*.proto
touch "$OUT_DIR/__init__.py"

echo "Generated proto stubs -> $OUT_DIR"
