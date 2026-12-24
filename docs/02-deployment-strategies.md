# 02 — Deployment Strategies, Rolling Updates, Blue-Green & Rollback

## 1. Zero-Downtime Rolling Update (`charts/bond-pricing/templates/deployment.yaml`)

In Fixed Income / Trading services, dropping even a single in-flight request during a deployment is unacceptable. We enforce:
- `maxUnavailable: 0` → Never terminate an old `v1` pod until a new `v2` pod is **Ready**.
- `maxSurge: 1` → Spin up 1 extra `v2` pod above desired replicas (`2 → 3` temporarily).
- `readinessProbe` → Traffic is only routed to `v2` once `/healthz` returns `200 OK`.
- `checksum/config` annotation → Ensures ConfigMap changes automatically trigger a new ReplicaSet rollout.

```mermaid
sequenceDiagram
    participant RS_v1 as ReplicaSet v1 (2 pods)
    participant RS_v2 as ReplicaSet v2 (0 pods)
    participant Svc as Service Endpoints

    Note over RS_v1,Svc: Upgrade triggered (v1 -> v2) with maxUnavailable: 0, maxSurge: 1
    RS_v2->>RS_v2: Create 1st v2 pod (Total = 3)
    RS_v2->>RS_v2: readinessProbe /healthz -> 200 OK
    RS_v2->>Svc: Add v2 pod to Service Endpoints
    RS_v1->>Svc: Remove 1st v1 pod & terminate
    RS_v2->>RS_v2: Create 2nd v2 pod & pass readinessProbe
    RS_v2->>Svc: Add 2nd v2 pod to Service Endpoints
    RS_v1->>Svc: Terminate 2nd v1 pod (Total = 2 v2 pods)
```

---

## 2. Blue-Green Deployment (`k8s/blue-green/`)

**When to use Blue-Green over Rolling Update:**
- When you cannot mix `v1` and `v2` traffic simultaneously (e.g., schema/protocol changes).
- When you need **instantaneous sub-second rollback** by switching the Service selector back.

```mermaid
flowchart TD
    Svc["Service: bond-pricing-live<br/>selector: slot=blue"] -->|100% Live Traffic| Blue["Deployment: bond-pricing-blue (v1)"]
    Svc -.->|0% Traffic - Smoke Test Ready| Green["Deployment: bond-pricing-green (v2)"]
```

**Commands (`k8s/blue-green/`):**
```bash
kubectl create namespace lab-bluegreen
kubectl apply -f k8s/blue-green/

# 1. Smoke-test Green pods before switching live traffic
kubectl port-forward -n lab-bluegreen deploy/bond-pricing-green 8081:80

# 2. Cutover 100% traffic from Blue -> Green
kubectl patch svc bond-pricing-live -n lab-bluegreen -p '{"spec":{"selector":{"app":"bond-pricing","slot":"green"}}}'

# 3. Instant Rollback (Green -> Blue)
kubectl patch svc bond-pricing-live -n lab-bluegreen -p '{"spec":{"selector":{"app":"bond-pricing","slot":"blue"}}}'
```

---

## 3. Helm Rollback vs ArgoCD GitOps Rollback

### A. Helm Rollback (`lab-helm` namespace)
```bash
# Deploy v1 -> Upgrade to v2 -> Rollback to Revision 1
helm upgrade --install bond-pricing ./charts/bond-pricing -n lab-helm --wait
helm upgrade bond-pricing ./charts/bond-pricing -n lab-helm --set appVersionLabel=v2 --wait
helm history bond-pricing -n lab-helm
helm rollback bond-pricing 1 -n lab-helm --wait
```

### B. ArgoCD GitOps Rollback (`lab-argocd` namespace)
> **Important Interview Distinction:** When ArgoCD has `syncPolicy.automated.selfHeal: true`, running `argocd app rollback` is blocked or immediately overwritten by `selfHeal` because Git is the single source of truth. The **GitOps-native rollback** is `git revert`:

```bash
# 1. Upgrade via Git commit
sed -i 's/appVersionLabel:.*/appVersionLabel: v2/' charts/bond-pricing/values.yaml
git commit -am "feat: upgrade bond-pricing to v2" && git push origin main

# 2. Clean GitOps Rollback
git revert HEAD --no-edit && git push origin main
kubectl annotate application bond-pricing -n argocd argocd.argoproj.io/refresh=hard --overwrite

# (For manual-sync ArgoCD apps without selfHeal:)
# argocd app history bond-pricing
# argocd app rollback bond-pricing <HISTORY_ID>
```
