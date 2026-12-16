#!/bin/bash
# smoke-kind.sh: optional real deploy to a throwaway kind cluster, then curl /health through the Service.
# Exits 0 with "SKIPPED: ..." when docker, kind or kubectl is missing. Exits nonzero on any real failure.
set -euo pipefail
here=${BASH_SOURCE[0]%/*}; [ "$here" = "${BASH_SOURCE[0]}" ] && here=.  # no dirname: works with an empty PATH
cd "$here"
for tool in docker kind kubectl curl; do
  command -v "$tool" >/dev/null 2>&1 || { echo "SKIPPED: kind not installed ($tool missing)"; exit 0; }
done
docker info >/dev/null 2>&1 || { echo "SKIPPED: docker daemon not running"; exit 0; }

CLUSTER="k8s-deploy-gate-smoke"
PF_PID=""
cleanup() { [ -z "$PF_PID" ] || kill "$PF_PID" 2>/dev/null || true; kind delete cluster --name "$CLUSTER" >/dev/null 2>&1 || true; }
trap cleanup EXIT

docker build -t k8s-deploy-gate:1.0.0 .
kind create cluster --name "$CLUSTER" --config k8s/kind-config.yaml --wait 120s
kind load docker-image k8s-deploy-gate:1.0.0 --name "$CLUSTER"
kubectl apply -f k8s/deployment.yaml -f k8s/service.yaml
kubectl rollout status deployment/k8s-deploy-gate --timeout=120s
kubectl port-forward service/k8s-deploy-gate 18080:80 >/dev/null 2>&1 &
PF_PID=$!
body=""
for _ in $(seq 1 20); do
  body=$(curl -fsS --max-time 2 http://127.0.0.1:18080/health 2>/dev/null) && break
  sleep 1
done
[ "$body" = '{"status": "ok"}' ] || { echo "FAIL: /health returned '${body}'"; exit 1; }
echo "PASS: kind deploy, /health returned $body"
