#!/usr/bin/env bash
# Authenticated ZAP scan of our own app. Waits for the app to be ready, then scans.
# Exits 1 if a High alert is found.
set -uo pipefail

TOKEN=""
for i in $(seq 1 20); do
  TOKEN=$(curl -s http://localhost:8080/api/login -H 'Content-Type: application/json' \
    -d '{"username":"alice","password":"alice123"}' | jq -r .token 2>/dev/null || true)
  [ -n "$TOKEN" ] && [ "$TOKEN" != "null" ] && break
  echo "waiting for app login... attempt $i"; sleep 3
done
if [ -z "$TOKEN" ] || [ "$TOKEN" = "null" ]; then
  echo "app never became ready for login"; exit 1
fi

set -e
rm -f zap/zap-report.*
chmod 777 zap
docker run --rm --network host -v "$PWD/zap:/zap/wrk" \
  -e ZAP_AUTH_HEADER=Authorization \
  -e ZAP_AUTH_HEADER_VALUE="Bearer $TOKEN" \
  -e ZAP_AUTH_HEADER_SITE=localhost \
  ghcr.io/zaproxy/zaproxy:stable zap.sh -cmd -port 8090 -autorun /zap/wrk/plan.yaml
