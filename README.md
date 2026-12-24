# Kubernetes & SRE Interview Lab (Fixed Income Technology)

A hands-on, production-style Kubernetes, Observability, GitOps (ArgoCD + Helm), and Live Incident Debugging lab built on **Oracle Cloud Infrastructure (OCI)** running **k3s**.

---

## Architecture Diagram

```mermaid
flowchart LR
    Dev[Engineer / GitHub Push] -->|CI/CD Build & Push| GHCR[(Container Registry)]
    Dev -->|Update Helm values.yaml| Git[(Git Repo)]
    Git -->|Poll / Webhook| ArgoCD[ArgoCD Controller]
    ArgoCD -->|Helm Render & Sync| K8s[k3s Cluster: lab-argocd]

    subgraph Cluster["Oracle Cloud VM (k3s - ARM64)"]
        K8s --> App["bond-pricing Pods (v1/v2)<br/>maxUnavailable: 0, maxSurge: 1"]
        App -->|stdout/stderr logs| Alloy[Grafana Alloy DaemonSet]
        Alloy -->|Push Logs| Loki[(Grafana Loki)]
        App -->|/metrics| Prom[(Prometheus TSDB)]
        NodeExp[node-exporter + kube-state-metrics] -->|Scrape| Prom
        Prom -->|PromQL| Grafana[Grafana UI :30300]
        Loki -->|LogQL| Grafana
    end
```

---

## Repository Structure & Quick Reference ("Which File for What?")

| Topic / Interview Question | File to Refer To | What It Contains |
|---|---|---|
| **Sample Microservice & Container Build** | [`app/main.py`](app/main.py), [`app/Dockerfile`](app/Dockerfile) | Stateless Python HTTP service exposing `/`, `/healthz`, and `/metrics` (Prometheus 200/500 counters) |
| **CI/CD Build & GitOps Pipeline** | [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) | GitHub Actions pipeline: multi-arch Docker build/push to GHCR + automated Helm `values.yaml` bump for ArgoCD |
| **Helm Chart (Zero-Downtime Rolling Update)** | [`charts/bond-pricing/templates/deployment.yaml`](charts/bond-pricing/templates/deployment.yaml) | `RollingUpdate` (`maxUnavailable: 0`, `maxSurge: 1`), `readinessProbe`, `livenessProbe`, `checksum/config` |
| **Blue-Green Deployment Strategy** | [`k8s/blue-green/service-switch.yaml`](k8s/blue-green/service-switch.yaml) | Instant Service selector switch (`slot: blue` ↔ `slot: green`) with zero-downtime rollback |
| **ArgoCD GitOps Configuration** | [`argocd/application.yaml`](argocd/application.yaml), [`argocd/git-server.yaml`](argocd/git-server.yaml) | Declarative `Application` with `automated` sync, `prune`, `selfHeal`, and in-cluster Git daemon |
| **Observability Stack Helm Values** | [`observability/prom-values.yaml`](observability/prom-values.yaml), [`observability/loki-values.yaml`](observability/loki-values.yaml), [`observability/alloy-values.yaml`](observability/alloy-values.yaml) | Prometheus, Grafana (`NodePort 30300`), Loki (`SingleBinary`), and Grafana Alloy River config |
| **PromQL & LogQL Runbook** | [`observability/queries.md`](observability/queries.md) | Memory vs limits, 5xx error rate, p99 latency, and pre-crash pod logs |
| **Guide 1: Cluster & Observability** | [`docs/01-cluster-and-observability.md`](docs/01-cluster-and-observability.md) | Component roles, setup commands, and real-time 5xx triage playbook |
| **Guide 2: Deployment Strategies & Rollback** | [`docs/02-deployment-strategies.md`](docs/02-deployment-strategies.md) | Rolling Update vs Blue-Green diagrams, `helm rollback`, and ArgoCD `git revert` |
| **Guide 3: Failure Injection Runbook** | [`docs/03-failure-injection-runbook.md`](docs/03-failure-injection-runbook.md) | `OOMKilled`, `CrashLoopBackOff`, Broken `readinessProbe`, `ImagePullBackOff` |
