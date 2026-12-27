#!/usr/bin/env bash
# Builds the app and deploys it on the kind cluster. Safe to run again after a change.
set -euo pipefail
APP_DIR=${1:-app}
kind get clusters 2>/dev/null | grep -qx shopcart || kind create cluster --name shopcart --config k8s/kind.yaml --wait 180s
kubectl config use-context kind-shopcart
docker build -t shopcart:local "$APP_DIR"
kind load docker-image shopcart:local --name shopcart
kubectl apply -f k8s/00-namespace.yaml
bash scripts/create-secrets.sh
kubectl apply -f k8s/10-rbac.yaml -f k8s/20-postgres.yaml -f k8s/30-app.yaml
kubectl apply -f k8s/40-deny-all.yaml -f k8s/50-allow.yaml
kubectl -n shopcart rollout status deploy/postgres --timeout=180s
kubectl -n shopcart rollout restart deploy/shopcart-app
kubectl -n shopcart rollout status deploy/shopcart-app --timeout=240s
curl -sf --retry 10 --retry-delay 3 --retry-all-errors http://localhost:8080/health
