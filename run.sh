#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
echo "=========================================================="
echo " Starting AI Technical Interview Platform"
echo "=========================================================="

cleanup() {
  echo -e "\nStopping backend server (PID $BACKEND_PID)..."
  kill $BACKEND_PID 2>/dev/null || true
  exit 0
}
trap cleanup SIGINT SIGTERM EXIT

echo "1. Starting FastAPI backend on http://127.0.0.1:8000..."
(cd "$DIR/backend" && source venv/bin/activate && uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

sleep 1

echo "2. Starting Vite React frontend on http://localhost:5173..."
cd "$DIR/frontend" && npm run dev
