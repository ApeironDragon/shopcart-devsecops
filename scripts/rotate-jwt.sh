#!/usr/bin/env bash
# Replaces the JWT signing key in the cluster. Every token signed with the old key stops working.
set -euo pipefail
kubectl -n shopcart patch secret shopcart-secrets --type merge \
  -p "{\"stringData\":{\"JWT_SECRET\":\"$(openssl rand -hex 32)\"}}"
kubectl -n shopcart rollout restart deploy/shopcart-app
kubectl -n shopcart rollout status deploy/shopcart-app --timeout=180s
echo "JWT key rotated; previously issued tokens are now invalid"
