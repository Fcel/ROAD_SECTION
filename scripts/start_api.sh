#!/usr/bin/env bash
# RoadSection API başlatıcı
# Kullanım: ./scripts/start_api.sh [port]

set -e

PORT=${1:-8000}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "RoadSection API başlatılıyor..."
echo "  Proje: $PROJECT_ROOT"
echo "  Port:  $PORT"
echo "  Docs:  http://localhost:$PORT/docs"
echo ""

cd "$PROJECT_ROOT"
pip install -r backend/requirements.txt -q

cd "$PROJECT_ROOT"
PYTHONPATH="$PROJECT_ROOT" uvicorn backend.main:app \
  --host 0.0.0.0 \
  --port "$PORT" \
  --reload
