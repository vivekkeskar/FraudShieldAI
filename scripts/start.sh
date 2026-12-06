#!/usr/bin/env bash

set -euo pipefail

export EMBEDDING_BACKEND=onnx
export ENABLE_BACKGROUND_WORKER=true

echo "Starting FraudShield Voice AI..."

exec python -m uvicorn backend.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --workers 1
