#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PYTHON="$ROOT/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  echo "Project virtual environment not found. Create it and install requirements.txt first." >&2
  exit 1
fi

if [[ ! -d "$ROOT/frontend/dist" ]]; then
  echo "Built frontend not found. Run 'cd frontend && npm install && npm run build' first." >&2
  exit 1
fi

if [[ -z "${MODEL_PATH:-}" ]]; then
  export MODEL_PATH="$ROOT/models/genimage_resnet50_real/best.pth"
  if [[ ! -f "$MODEL_PATH" ]]; then
    echo "Trained GenImage checkpoint not found at $MODEL_PATH." >&2
    echo "Set MODEL_PATH to a trained checkpoint, or explicitly choose models/synthetic_demo/best.pth for demo mode." >&2
    exit 1
  fi
  echo "Starting the GenImage Stable Diffusion V1.4 ResNet-50 classifier."
  echo "Its results are limited to this dataset and do not establish face-deepfake or unseen-generator performance."
fi

export PORT="${PORT:-8002}"
export HOST="${HOST:-127.0.0.1}"

exec "$ROOT/.venv/bin/uvicorn" fastapi_service.main:app --host "$HOST" --port "$PORT"
