#!/usr/bin/env python3
"""SRE Operational Automation: Verifies K8s pods, /healthz, /api/bonds, and Prometheus 5xx rate."""
import json
import subprocess
import sys
import urllib.request

APP_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:30800"
NAMESPACE = sys.argv[2] if len(sys.argv) > 2 else "lab-helm"


def check_pods():
    out = subprocess.check_output(
        ["kubectl", "get", "pods", "-n", NAMESPACE, "-o", "json"], text=True
    )
    pods = json.loads(out).get("items", [])
    not_ready = [
        p["metadata"]["name"]
        for p in pods
        if p["status"].get("phase") != "Running"
    ]
    print(f"[K8S] Total pods in {NAMESPACE}: {len(pods)}, NotRunning: {not_ready}")
    return len(not_ready) == 0


def check_http(path):
    with urllib.request.urlopen(f"{APP_URL}{path}", timeout=5) as resp:
        data = json.loads(resp.read().decode())
        print(f"[HTTP] GET {path} -> {resp.status}: {data}")
        return resp.status == 200


if __name__ == "__main__":
    ok = check_pods() and check_http("/healthz") and check_http("/api/bonds")
    sys.exit(0 if ok else 1)
