#!/usr/bin/env bash

set -euo pipefail

echo "Installing FraudShield dependencies..."
python -m pip install -r requirements.txt

echo "Checking dependencies..."
python -m pip check

echo "Preparing FraudShield knowledge base..."
export EMBEDDING_BACKEND=onnx

python -m backend.rag.ingest

echo "FraudShield build completed successfully."
