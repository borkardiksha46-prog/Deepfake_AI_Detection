#!/usr/bin/env bash
set -Eeuo pipefail

# Start from this script's location, regardless of the caller's working directory.
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

PYTHON="$PROJECT_DIR/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  echo "Python environment missing. Create it with: python3 -m venv .venv" >&2
  echo "Then install dependencies with: .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi
if [[ ! -f "$PROJECT_DIR/models/genimage_resnet50_real/best.pth" && -z "${MODEL_PATH:-}" ]]; then
  echo "Model checkpoint missing. Put the trained checkpoint at models/genimage_resnet50_real/best.pth or set MODEL_PATH." >&2
  exit 1
fi
if [[ ! -f "$PROJECT_DIR/frontend/package.json" ]]; then
  echo "Frontend files are missing: frontend/package.json" >&2
  exit 1
fi
if [[ ! -x "$PROJECT_DIR/frontend/node_modules/.bin/vite" ]]; then
  echo "Frontend dependencies missing. Run: cd frontend && npm install" >&2
  exit 1
fi

export MODEL_PATH="${MODEL_PATH:-$PROJECT_DIR/models/genimage_resnet50_real/best.pth}"
export HOST="${HOST:-127.0.0.1}"
export PORT="${PORT:-8002}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"
BACKEND_URL="http://127.0.0.1:${PORT}"
FRONTEND_URL="http://127.0.0.1:${FRONTEND_PORT}"
BACKEND_PID=""

cleanup() {
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

if curl --silent --fail "$BACKEND_URL/health" >/dev/null 2>&1; then
  echo "Using existing backend at $BACKEND_URL"
else
  echo "Starting backend at $BACKEND_URL ..."
  "$PYTHON" -m uvicorn fastapi_service.main:app --host "$HOST" --port "$PORT" &
  BACKEND_PID=$!
  ready=0
  for _ in $(seq 1 60); do
    if curl --silent --fail "$BACKEND_URL/health" >/dev/null 2>&1; then
      ready=1
      break
    fi
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
      echo "Backend stopped during startup. See the error above." >&2
      exit 1
    fi
    sleep 1
  done
  if [[ "$ready" != 1 ]]; then
    echo "Backend did not become ready within 60 seconds. Check the error above or choose another PORT." >&2
    exit 1
  fi
fi

echo "Backend ready: $BACKEND_URL/health"
echo "Frontend starting: $FRONTEND_URL (Ctrl+C to stop)"
cd "$PROJECT_DIR/frontend"
npm run dev -- --host 127.0.0.1 --port "$FRONTEND_PORT" --strictPort
