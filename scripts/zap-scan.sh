#!/usr/bin/env bash
# Authenticated ZAP scan of our own app. Exits 1 if a High alert is found.
set -euo pipefail
TOKEN=$(curl -sf http://localhost:8080/api/login -H 'Content-Type: application/json' \
  -d '{"username":"alice","password":"alice123"}' | jq -r .token)
rm -f zap/zap-report.*
chmod 777 zap
docker run --rm --network host -v "$PWD/zap:/zap/wrk" \
  -e ZAP_AUTH_HEADER=Authorization \
  -e ZAP_AUTH_HEADER_VALUE="Bearer $TOKEN" \
  -e ZAP_AUTH_HEADER_SITE=localhost \
  ghcr.io/zaproxy/zaproxy:stable zap.sh -cmd -port 8090 -autorun /zap/wrk/plan.yaml
