# 07 — Interview Q&A, Architecture Doubts & Live Troubleshooting Notes

A living Q&A knowledge base capturing every architectural question, concept, and real-world troubleshooting lesson from our hands-on Kubernetes + Observability + GitOps lab.

---

## 1. Observability & Monitoring (Prometheus, Grafana, Loki, Alloy)

### Q1: Why do we need Loki and Alloy when we already have Prometheus and Grafana?
**Answer:**
- **Prometheus** stores **numeric time-series metrics** (CPU %, RAM MB, pod restarts, HTTP 5xx count, p99 latency). It tells you *when* and *how much* something broke.
- **Grafana Alloy** is the **log collector agent** (`DaemonSet`) running on every node. It tails container `stdout/stderr` logs, attaches Kubernetes labels (`namespace`, `pod`, `container`), and pushes them to Loki.
- **Loki** stores **text logs** ("Prometheus for Logs"). It indexes only labels (not full text), making it lightweight, and preserves **pre-crash / OOMKilled logs** even after pods are evicted. It tells you *why* something broke (stack traces, SQL timeouts).
- **Grafana** is the **visualization UI** that queries both Prometheus (PromQL) and Loki (LogQL) on a single screen for metrics-to-logs correlation.

**Files to Refer To:**
- [`observability/prom-values.yaml`](../observability/prom-values.yaml)
- [`observability/loki-values.yaml`](../observability/loki-values.yaml)
- [`observability/alloy-values.yaml`](../observability/alloy-values.yaml)
- [`docs/01-cluster-and-observability.md`](01-cluster-and-observability.md)

---

### Q2: Is Prometheus itself the "Node Exporter"?
**Answer:**
No. **`node-exporter`** exposes OS/hardware metrics (CPU, RAM, disk, network) and **`kube-state-metrics`** exposes Kubernetes object state (pod status, resource limits, restart counts). **Prometheus** is the central scraper and Time-Series Database (TSDB) that **pulls** metrics from those exporters and from application endpoints like `/actuator/prometheus`.

---

### Q3: What is PromQL and where do we run it?
**Answer:**
**PromQL (Prometheus Query Language)** is used to query, aggregate, and compute rates/percentiles from Prometheus metrics. You run it in **Grafana → Explore → Prometheus (Code mode)** (one query per box).

**Files to Refer To:**
- [`observability/queries.md`](../observability/queries.md)
- [`observability/prometheus-alerts.yaml`](../observability/prometheus-alerts.yaml)

---

### Q4: How do you triage HTTP 5xx (500–599) errors and p99 latency spikes in real time?
**Answer (4-Step SRE Triage Playbook):**
1. **Detect & Scope (Prometheus RED Metrics):** Check blast radius (1 pod vs all pods) and decode the exact 5xx status:
   - `500`: Unhandled app exception / bad config.
   - `502`: Backend pod crashed mid-request (`OOMKilled`) or lacked graceful `preStop` drain.
   - `503`: Pods `NotReady` (`readinessProbe` failing) or thread/connection pool exhausted.
   - `504`: Downstream dependency (DB, FIX gateway, pricing feed) is slow — p99 latency spikes before 504s appear.
2. **Check Saturation & Recent Changes:** Inspect `kubectl rollout history`, ArgoCD sync history, memory vs limits, and CPU throttling.
3. **Correlate Logs (Loki):** Query `{namespace="lab-helm"} |~ "(?i)(500|502|503|504|timeout|exception|oom)"` at the exact spike timestamp.
4. **Mitigate First, Debug Later:** Roll back immediately (`helm rollback` or `git revert`) to restore SLOs, then perform RCA.

---

## 2. Kubernetes Traffic Management, `/healthz`, and Deployment Strategies

### Q5: How should you expose ArgoCD and Grafana in an Enterprise vs a Lab?
**Answer:**
- **Lab:** `NodePort` (or `ssh -L` + `kubectl port-forward`) for quick access.
- **Enterprise Production:** Never expose internal tools on public NodePorts. Place them behind an **Internal Load Balancer + Ingress Controller (NGINX/Envoy/ALB)** with **TLS (`cert-manager`)**, **SSO/OIDC + RBAC (Okta/Azure AD)**, and restrict network access to **Corporate VPN / Zero-Trust Proxy**.

---

### Q6: Why is "Zero-Downtime" not a 4th strategy alongside Rolling Update, Blue-Green, and Canary?
**Answer:**
**Zero-Downtime** is the *outcome*, not a separate strategy. Any strategy achieves zero downtime only when paired with a proper **`readinessProbe`**, **graceful shutdown (`SIGTERM` + `preStop` sleep)**, and **backward-compatible DB schemas**.
- **Rolling Update (`maxUnavailable: 0, maxSurge: 1`):** Default for 80% of stateless microservices; lowest extra resource cost.
- **Blue-Green (`slot: blue ↔ green`):** Best when `v1` and `v2` cannot mix traffic or `<1s` rollback is required (costs `2x` resources briefly).
- **Canary (`10% → 30% → 100%` + Argo Rollouts):** Best for high-risk Fixed Income pricing/trading engines; limits blast radius and auto-rolls back on Prometheus 5xx/latency thresholds.

**Files to Refer To:**
- [`docs/02-deployment-strategies.md`](02-deployment-strategies.md)
- [`charts/bond-pricing/templates/deployment.yaml`](../charts/bond-pricing/templates/deployment.yaml)
- [`k8s/blue-green/`](../k8s/blue-green/)
- [`k8s/canary/`](../k8s/canary/)

---

### Q7: What does "a new pod should not take traffic before it is ready" mean, and what is `/healthz`?
**Answer:**
A container shows `Status: Running` within 1 second, but **Spring Boot + Hibernate + PostgreSQL connection pools** take 10–25 seconds to finish booting. Without a `readinessProbe`, Kubernetes routes traffic immediately to the booting pod and users get `Connection Refused` / `502`.

**`/healthz` is NOT a separate script** — it is an HTTP endpoint inside our Spring Boot controller ([`BondController.java`](../app/src/main/java/com/fixedincome/bondpricing/controller/BondController.java)) that runs `SELECT 1` against PostgreSQL:
- Returns **`200 OK`** only when both the app and PostgreSQL are healthy (`1/1 Ready`).
- Returns **`503 Service Unavailable`** if the DB is unreachable (`NotReady`), removing the pod from traffic.

---

### Q8: How does Kubernetes transfer traffic from `v1` to `v2`, how does it know which pod is `v2`, and does the Service URL change?
**Answer:**
1. **Traffic Transfer:** Kubernetes `Service` ([`service.yaml`](../charts/bond-pricing/templates/service.yaml)) selects pods with `app: bond-pricing`. The **Endpoints Controller** watches `readinessProbe` (`/healthz`) and only places `Ready` pod IPs into `Endpoints`. `kube-proxy` updates node `iptables`/IPVS rules so traffic shifts smoothly as `v2` pods become `Ready` and `v1` pods terminate.
2. **How Labels Work:** We set labels in [`deployment.yaml`](../charts/bond-pricing/templates/deployment.yaml) (`app: bond-pricing` is shared; `version: v1/v2` tracks the release). In **Rolling Update**, `Service` only checks `app: bond-pricing` + `readinessProbe`. In **Blue-Green**, we explicitly label `slot: blue` vs `slot: green` and switch the `Service` selector.
3. **Service URL:** **Never changes.** The `ClusterIP`, internal DNS, and `NodePort` remain static. Users/SREs verify the upgrade via the UI/JSON `"version"` field, `kubectl get pods --show-labels`, `helm history`, and ArgoCD UI.

---

## 3. Helm, ArgoCD Resource Tree & Artifact Management

### Q9: How does Helm pick `v2`/`v3`/`v4` from `values.yaml` for Dev, UAT, and Prod?
**Answer:**
Helm layers files left-to-right (**right-hand overrides left-hand**):
```bash
helm upgrade ... -f charts/bond-pricing/values.yaml -f charts/bond-pricing/environments/values-uat.yaml
```
- `values.yaml` holds the shared `image.tag` and `appVersionLabel`.
- `environments/values-<env>.yaml` only overrides `replicaCount` and `resources` (`CPU/RAM`).
Therefore, bumping `image.tag` once in `values.yaml` promotes the exact same immutable build across `fi-dev` (1 replica), `fi-uat` (2 replicas), and `prod` (3 replicas).

**Files to Refer To:**
- [`charts/bond-pricing/values.yaml`](../charts/bond-pricing/values.yaml)
- [`charts/bond-pricing/environments/`](../charts/bond-pricing/environments/)

---

### Q10: Where do all the boxes in the ArgoCD UI Resource Tree come from?
**Answer:**
- **Written by us (Git/Helm):**
  - `Application` → [`argocd/applicationset-envs.yaml`](../argocd/applicationset-envs.yaml) / [`argocd/application.yaml`](../argocd/application.yaml)
  - `Secret` (`bond-pricing-db-secret`) → [`postgres-secret.yaml`](../charts/bond-pricing/templates/postgres-secret.yaml)
  - `SVC` (`bond-pricing` & `bond-pricing-db`) → [`service.yaml`](../charts/bond-pricing/templates/service.yaml), [`postgres-service.yaml`](../charts/bond-pricing/templates/postgres-service.yaml)
  - `Deployment` (`bond-pricing`) → [`deployment.yaml`](../charts/bond-pricing/templates/deployment.yaml)
  - `StatefulSet` (`bond-pricing-db`) → [`postgres-statefulset.yaml`](../charts/bond-pricing/templates/postgres-statefulset.yaml)
- **Created automatically by Kubernetes Controllers:**
  - `Deployment` → creates **`ReplicaSet`** (for version history/rollback) → creates **App `Pods`**.
  - `StatefulSet` → creates **`ControllerRevision`** (version tracker) + **`PVC`** + **`DB Pod` (`bond-pricing-db-0`)**.
  - `CM (kube-root-ca.crt)` → auto-created in every namespace by Kubernetes.

---

### Q11: How do Maven `SNAPSHOT` vs `Release` repositories work in JFrog Artifactory?
**Answer:**
Enterprise teams maintain 3 Maven repositories configured via `<distributionManagement>` in [`app/pom.xml`](../app/pom.xml):
- **`libs-snapshot-local` (`1.0.0-SNAPSHOT`):** Mutable; receives feature/dev builds (`mvn deploy`).
- **`libs-release-local` (`1.0.0`):** **Immutable**; receives only approved `main`/release tag builds (required for FinTech audit compliance).
- **`libs-virtual`:** Single virtual URL combining local releases + remote Maven Central cache.

---

## 4. Real-World Troubleshooting Lessons Hit Live in This Lab

1. **ArgoCD CRD > 262KB `last-applied-configuration` Error:** Fixed using `kubectl apply --server-side --force-conflicts`.
2. **`livenessProbe` Killing Slow-Booting Spring Boot Pods in `fi-dev`:** `0.25` CPU slowed Hibernate startup past `25s`; fixed by raising `initialDelaySeconds: 45` and `cpu: 500m` in [`values-dev.yaml`](../charts/bond-pricing/environments/values-dev.yaml).
3. **Self-Hosted Runner `actions/checkout` Permission Denied:** Maven Docker container created `app/target/` owned by `root`; fixed with `docker run -u $(id -u):$(id -g)` in [`reusable-microservice-ci.yml`](../.github/workflows/reusable-microservice-ci.yml).
4. **Helm `pending-upgrade` Stuck After VM Reboot:** Cleared the stuck `sh.helm.release.v1.bond-pricing.v8` secret in `lab-helm` before re-running `deploy-prod`.
5. **Grafana `ERR_CONNECTION_TIMED_OUT`:** Pod showed `2/3 Running`, so `Service` `Endpoints` were empty; fixed with `kubectl rollout restart deploy/kube-prometheus-stack-grafana -n monitoring`.

---

## 5. Module 3 — Live Failure Injection Key Takeaways

| Failure Scenario | Root Cause & Exit Code | Where to See Evidence | Key Interview Takeaway |
|---|---|---|---|
| **`OOMKilled`** | Memory exceeds `resources.limits.memory` → Linux OOM killer sends `SIGKILL` (**Exit Code `137`**) | `kubectl describe pod`, Loki (`{namespace="fi-dev"}` keeps pre-crash logs), Prometheus `kube_pod_container_status_restarts_total` | `containerd` may report `reason="Error"` (with Exit Code `137`) when a subshell process is OOM-killed; always check Exit Code `137` + pre-crash logs in Loki. |
| **`CrashLoopBackOff`** | App exits on startup (e.g., `FAIL_STARTUP=true` → **Exit Code `1`**) | `kubectl logs --previous`, Loki, `kubectl describe pod` | `CrashLoopBackOff` is a **state** (`10s → 20s → 40s ... 5m` backoff), not the root cause itself. |
| **Broken `readinessProbe`** | Probe points to `/nonexistent` (`404`), container stays `0/1 Running` (`0 restarts`) | `kubectl get endpoints`, `kubectl describe pod` (`Events`), Prometheus `kube_pod_status_ready` | With `maxUnavailable: 0`, Kubernetes halts the rollout and keeps old `v1` pods serving traffic (**Zero Downtime**). |
| **`ImagePullBackOff`** | Wrong image tag (`nonexistent-tag-999`) or missing `imagePullSecret` | `kubectl describe pod` (`Events`), Prometheus `kube_pod_container_status_waiting_reason` | Container never starts, so **Loki has no app logs** — always check `kubectl describe pod` Events. |
