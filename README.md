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
| **🎯 Role & Requirements Master Mapping** | [`docs/00-JD-MAPPING.md`](docs/00-JD-MAPPING.md) | **Point-by-point mapping** of every VP DevOps / Fixed Income requirement to this repo |
| **⚡ 2-Min End-to-End Quick Overview** | [`docs/06-END-TO-END-QUICK-OVERVIEW.md`](docs/06-END-TO-END-QUICK-OVERVIEW.md) | **Short interview cheat sheet**: Step 1 → Step 8 workflow from Git Push to Monitoring |
| **❓ Interview Q&A & Doubts Log** | [`docs/07-INTERVIEW-QA-AND-DOUBTS.md`](docs/07-INTERVIEW-QA-AND-DOUBTS.md) | **All doubts, Q&A, explanations, file references, and live troubleshooting notes** |
| **Sample Microservice & Container Build** | [`app/main.py`](app/main.py), [`app/Dockerfile`](app/Dockerfile) | Stateless Python HTTP service exposing `/`, `/healthz`, and `/metrics` (Prometheus 200/500 counters) |
| **CI/CD Build & GitOps Pipeline** | [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) | Single-repo GitHub Actions: multi-arch Docker build/push + Helm `values.yaml` bump |
| **Reusable Platform CI/CD (40+ Services)** | [`.github/workflows/reusable-microservice-ci.yml`](.github/workflows/reusable-microservice-ci.yml), [`.github/workflows/caller-bond-pricing.yml`](.github/workflows/caller-bond-pricing.yml) | Central `workflow_call` platform pipeline + 15-line microservice caller |
| **Helm Chart (Zero-Downtime Rolling Update)** | [`charts/bond-pricing/templates/deployment.yaml`](charts/bond-pricing/templates/deployment.yaml) | `RollingUpdate` (`maxUnavailable: 0`, `maxSurge: 1`), `readinessProbe`, `livenessProbe`, `checksum/config` |
| **Blue-Green Deployment Strategy** | [`k8s/blue-green/service-switch.yaml`](k8s/blue-green/service-switch.yaml) | Instant Service selector switch (`slot: blue` ↔ `slot: green`) with zero-downtime rollback |
| **Canary Deployment Strategy** | [`k8s/canary/deployment-canary.yaml`](k8s/canary/deployment-canary.yaml), [`k8s/canary/argo-rollout-canary.yaml`](k8s/canary/argo-rollout-canary.yaml) | 90/10 native K8s canary + Argo Rollouts progressive delivery with Prometheus analysis |
| **ArgoCD GitOps Configuration** | [`argocd/application.yaml`](argocd/application.yaml), [`argocd/git-server.yaml`](argocd/git-server.yaml) | Declarative `Application` with `automated` sync, `prune`, `selfHeal`, and in-cluster Git daemon |
| **Observability Stack Helm Values** | [`observability/prom-values.yaml`](observability/prom-values.yaml), [`observability/loki-values.yaml`](observability/loki-values.yaml), [`observability/alloy-values.yaml`](observability/alloy-values.yaml) | Prometheus, Grafana (`NodePort 30300`), Loki (`SingleBinary`), and Grafana Alloy River config |
| **PromQL & LogQL Runbook** | [`observability/queries.md`](observability/queries.md) | Memory vs limits, 5xx error rate, p99 latency, and pre-crash pod logs |
| **Guide 1: Cluster & Observability** | [`docs/01-cluster-and-observability.md`](docs/01-cluster-and-observability.md) | Component roles, setup commands, and real-time 5xx triage playbook |
| **Guide 2: All 3 Deployment Strategies** | [`docs/02-deployment-strategies.md`](docs/02-deployment-strategies.md) | Rolling Update, Blue-Green, Canary + Mermaid diagrams, `helm rollback` & ArgoCD `git revert` |
| **Guide 3: Failure Injection Runbook** | [`docs/03-failure-injection-runbook.md`](docs/03-failure-injection-runbook.md) | `OOMKilled`, `CrashLoopBackOff`, Broken `readinessProbe`, `ImagePullBackOff` |
| **Guide 4: Reusable 40-Service CI/CD** | [`docs/04-reusable-cicd-pipeline.md`](docs/04-reusable-cicd-pipeline.md) | Platform `workflow_call` architecture + Mermaid diagram |
| **Guide 5: Full-Stack App + PostgreSQL** | [`docs/05-fullstack-app-and-postgres.md`](docs/05-fullstack-app-and-postgres.md) | FastAPI + PostgreSQL `StatefulSet`, `Secret`, `PVC`, `initContainer`, and live deploy steps |
