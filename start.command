#!/usr/bin/env bash
# macOS double‑click launcher: starts backend and opens the UI
set -u

cd "$(dirname "$0")"

# Load selected variables from .env if present (OPENAI_API_KEY, PORT, OPENAI_TRANSCRIBE_MODEL, PYTHON_BIN)
if [[ -f .env ]]; then
  while IFS= read -r line; do
    [[ -z "${line// }" || "${line}" =~ ^# ]] && continue
    if [[ "$line" =~ ^[A-Za-z_][A-Za-z0-9_]*= ]]; then
      export "$line"
    fi
  done < .env
fi

PYBIN=${PYTHON_BIN:-python3}
PORT=${PORT:-8001}

if ! command -v "$PYBIN" >/dev/null 2>&1; then
  echo "Python not found (looked for $PYBIN). Set PYTHON_BIN in .env or install python3." >&2
  exit 1
fi

# Start server in background if not already listening
if ! lsof -Pi :"$PORT" -sTCP:LISTEN -t >/dev/null 2>&1; then
  echo "Starting backend on port $PORT..."
  nohup "$PYBIN" server.py >/tmp/transcribe_server.log 2>&1 &
  for i in {1..6}; do
    sleep 0.5
    if lsof -Pi :"$PORT" -sTCP:LISTEN -t >/dev/null 2>&1; then
      break
    fi
  done
else
  echo "Backend already running on port $PORT"
fi

# Open the UI
open "$(pwd)/index.html"

echo "Launched Transcribe. You can close this window."

