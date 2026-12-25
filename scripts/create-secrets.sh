#!/usr/bin/env bash
# Creates the app secrets with random values. Does nothing if they already exist.
set -euo pipefail
if kubectl -n shopcart get secret shopcart-secrets >/dev/null 2>&1; then
  echo "secrets already exist"; exit 0
fi
kubectl -n shopcart create secret generic shopcart-secrets \
  --from-literal=DB_PASSWORD="$(openssl rand -hex 16)" \
  --from-literal=JWT_SECRET="$(openssl rand -hex 32)" \
  --from-literal=ADMIN_PASSWORD="$(openssl rand -hex 12)"
