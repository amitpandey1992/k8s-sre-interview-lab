# 04 — Enterprise Reusable CI/CD Pipeline (40+ Microservices)

## Why a Reusable Pipeline? (VP / Platform Engineering Interview Answer)

When an organization runs **40+ microservices** (e.g., `bond-pricing`, `fx-rates`, `yield-curve`, `risk-engine`, `settlement-api`), copying and pasting CI/CD YAML across 40 repositories creates **configuration drift**, **security gaps**, and **maintenance nightmares**.

Instead, the **Platform / DevOps Team** maintains **one central Reusable Workflow** (`workflow_call`), and each microservice team only maintains a **15-line Caller Workflow**.

---

## Architecture Diagram

```mermaid
flowchart TB
    subgraph AppTeams["40+ Microservice Repos (Thin 15-Line Caller)"]
        A1["bond-pricing<br/>caller-bond-pricing.yml"]
        A2["fx-rates<br/>caller-fx-rates.yml"]
        A3["risk-engine<br/>caller-risk-engine.yml"]
    end

    subgraph Platform["Central Platform Repo (.github/workflows/reusable-microservice-ci.yml)"]
        J1["1. test-and-lint<br/>Unit tests + Helm lint"]
        J2["2. build-and-push<br/>Multi-arch Docker -> GHCR"]
        J3["3. gitops-bump<br/>Update Helm values.yaml & Git Push"]
        J1 --> J2 --> J3
    end

    A1 -->|workflow_call| J1
    A2 -->|workflow_call| J1
    A3 -->|workflow_call| J1

    J3 -->|Triggers Auto-Sync| ArgoCD[ArgoCD -> Kubernetes Cluster]
```

---

## Files in This Repository

| File | Owner | Purpose |
|---|---|---|
| [`.github/workflows/reusable-microservice-ci.yml`](../.github/workflows/reusable-microservice-ci.yml) | Platform / DevOps Team | Central `on: workflow_call` pipeline: lint, unit test, multi-arch Docker build/push, and GitOps `values.yaml` commit |
| [`.github/workflows/caller-bond-pricing.yml`](../.github/workflows/caller-bond-pricing.yml) | Microservice Team | Minimal 15-line caller passing `service_name`, `app_context`, `chart_values_path`, and `deploy_strategy` |

---

## Key Benefits to Highlight in Interviews

1. **Zero Duplication (DRY):** Updating a security scanner (e.g., Trivy), Docker base policy, or Helm lint rule in `reusable-microservice-ci.yml` immediately applies to all 40+ microservices.
2. **Enforced Compliance (Fixed Income / FinTech):** App teams cannot bypass unit tests, `helm lint`, or non-root image checks because the pipeline stages are locked in the central platform workflow.
3. **GitOps Separation of Concerns:** CI **never** runs `kubectl apply` directly against production. CI only builds the immutable image (`<sha>`) and bumps `values.yaml` in Git; **ArgoCD** handles the Kubernetes sync.
