#!/usr/bin/env bash
# Probe Fib Station live endpoints on port 5000.
# Usage: bash scripts/verify-endpoints.sh
BASE="http://127.0.0.1:5000"
for ep in health account positions stats trades movers agents; do
  printf "=== /api/hermes/%s ===\n" "$ep"
  curl -s -m 5 "$BASE/api/hermes/$ep" 2>/dev/null | head -c 300
  echo
done
echo "=== root HTML (expect dist/index.html SPA, not legacy support.js) ==="
curl -s -m 5 "$BASE/" 2>/dev/null | head -c 200
echo
