#!/usr/bin/env bash
# Automated Build, Package, Deploy, and Smoke-Test Script
set -euo pipefail

TAG="${1:-java-v1}"
NAMESPACE="${2:-lab-helm}"
DB_PASS="${DB_PASS:-StrongLabPass#2026}"

echo "=== 1. Multi-stage Docker build (Maven + JUnit -> Thin JRE) ==="
docker build -t "bond-pricing:${TAG}" ./app

echo "=== 2. Import image into k3s containerd ==="
docker save "bond-pricing:${TAG}" | sudo k3s ctr images import -

echo "=== 3. Helm zero-downtime RollingUpdate deploy ==="
helm upgrade --install bond-pricing ./charts/bond-pricing \
  -n "${NAMESPACE}" --create-namespace \
  --set "image.tag=${TAG}" \
  --set "db.password=${DB_PASS}" \
  --set service.type=NodePort \
  --set service.nodePort=30800 \
  --wait

echo "=== 4. Automated SRE Smoke Test ==="
python3 ./scripts/ops_health_check.py "http://127.0.0.1:30800" "${NAMESPACE}"
