# 01 — Cluster Setup & Observability Stack

## 1. Component Roles (Interview Summary)

| Component | Role | How It Works |
|---|---|---|
| **node-exporter** | Hardware / OS metrics | Exposes CPU, RAM, Disk, and Network metrics on each node |
| **kube-state-metrics** | Kubernetes object metrics | Exposes Pod status, Deployment replicas, resource requests/limits, and restart counts |
| **Prometheus** | Time-Series DB & Scraper | **Pulls (scrapes)** numeric metrics from exporters and apps; evaluated via **PromQL** |
| **Grafana Alloy** | Log Collector / Shipper | Tails container `stdout/stderr` logs, attaches `namespace`/`pod`/`container` labels, and **pushes** to Loki |
| **Grafana Loki** | Log Aggregation ("Prometheus for Logs") | Indexes **only labels** (not full text), storing compressed log chunks; queried via **LogQL** |
| **Grafana** | Visualization & Correlation UI | Connects to both Prometheus and Loki to correlate metric spikes with exact error logs |

> **Why Loki if you already have Prometheus?**
> Prometheus tells you *when* and *how much* (e.g., 5xx error rate spiked to 12% at 14:05). Loki tells you *why* (the exact stack trace or `OutOfMemoryError` printed by the pod before it crashed or was evicted).

---

## 2. Backend Commands Executed on OCI VM (`k3s` + `Helm`)

```bash
# 1. Install k3s (disable Traefik to avoid port 80/443 conflict with host Nginx)
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC='--disable traefik --write-kubeconfig-mode 644' sh -
mkdir -p ~/.kube
sudo cp /etc/rancher/k3s/k3s.yaml ~/.kube/config
sudo chown ubuntu:ubuntu ~/.kube/config && chmod 600 ~/.kube/config

# 2. Install Helm v3
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

# 3. Install Observability Stack in 'monitoring' namespace
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
kubectl create namespace monitoring

helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  -n monitoring -f observability/prom-values.yaml

helm upgrade --install loki grafana/loki -n monitoring -f observability/loki-values.yaml
helm upgrade --install alloy grafana/alloy -n monitoring -f observability/alloy-values.yaml
```

---

## 3. Real-Time 5xx (500–599) & p99 Latency Triage Playbook

1. **Detect & Scope (Prometheus RED Metrics):**
   - Check 5xx % and p99 latency in Grafana Explore → **Prometheus** (see [`observability/queries.md`](../observability/queries.md)).
   - Identify blast radius: **1 pod** (node/OOM/deadlock) vs **all pods** (bad deployment or downstream DB/FIX gateway outage).
   - Decode the HTTP status:
     - `500`: Unhandled app exception / bad env var.
     - `502`: Backend pod crashed mid-request (`OOMKilled` or missing `preStop` graceful drain).
     - `503`: All pods `NotReady` (`readinessProbe` failing) or connection pool exhausted.
     - `504`: Downstream dependency timeout (p99 latency spikes before 504s appear).
2. **Check Saturation & Recent Changes:**
   - `kubectl rollout history deployment/<name> -n <ns>` or ArgoCD Sync History.
   - Check `container_memory_working_set_bytes / kube_pod_container_resource_limits` and CPU throttling.
3. **Correlate Logs in Loki:**
   - Filter at the exact spike timestamp: `{namespace="lab-argocd", pod=~"bond-pricing-.*"} |~ "(?i)(500|502|503|504|timeout|exception|oom)"`.
4. **Mitigate First, Debug Later:**
   - Rollback immediately (`helm rollback` or `git revert` in ArgoCD) to restore SLOs, then perform RCA.
