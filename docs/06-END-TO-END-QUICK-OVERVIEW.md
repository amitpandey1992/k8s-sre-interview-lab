# 06 — End-to-End Quick Interview Overview (Git Push → Production → Monitoring)

A concise, 2-minute interview cheat sheet showing the complete flow from code commit to live observability.

---

## End-to-End Workflow Diagram

```mermaid
flowchart LR
    S1["1. Code & Git Push<br/>(Java + Spring Boot)"] --> S2["2. Reusable CI<br/>(Maven + JUnit + Sonar + Trivy)"]
    S2 --> S3["3. Multi-Stage Docker<br/>(JDK -> Thin JRE)"]
    S3 --> S4["4. JFrog Artifactory<br/>(Push Immutable Image)"]
    S4 --> S5["5. GitOps Bump<br/>(Update values.yaml)"]
    S5 --> S6["6. ArgoCD Pull & Sync<br/>(dev -> uat -> prod)"]
    S6 --> S7["7. K8s + PostgreSQL<br/>(Rolling/Blue-Green/Canary)"]
    S7 --> S8["8. Observability<br/>(Prom + Alloy + Loki + Grafana)"]
```

---

## Step-by-Step Flow (Point-Wise)

1. **Step 1 — Developer Commits Code (`app/`):**
   - Pushes Java 17 Spring Boot code to `main` (or opens a PR).
   - App connects to PostgreSQL via Kubernetes `Secret` and exposes `/healthz` and `/actuator/prometheus`.

2. **Step 2 — Reusable CI Triggers (`.github/workflows/caller-bond-pricing.yml` → `reusable-microservice-ci.yml`):**
   - Microservice repo uses a 15-line caller; central platform workflow runs for all 40+ services:
     - `mvn -B test` (compiles Java + runs JUnit 5 unit tests).
     - **SonarQube** (code quality gate) + **Trivy** (dependency/vulnerability scan).
     - `helm lint` (validates Kubernetes manifests).

3. **Step 3 — Multi-Stage Docker Build (`app/Dockerfile`):**
   - **Stage 1 (`maven:3.9-eclipse-temurin-17`):** Builds the fat JAR.
   - **Stage 2 (`eclipse-temurin:17-jre-jammy`):** Copies only the JAR into a thin JRE image, non-root `appuser`, `-XX:MaxRAMPercentage=75.0`.

4. **Step 4 — Artifact Storage (JFrog Artifactory):**
   - CI pushes immutable Docker image (`<commit-sha>`) to `docker-local` in **JFrog Artifactory**.
   - Maven JARs publish to `libs-snapshot-local` (dev) or `libs-release-local` (immutable prod).

5. **Step 5 — GitOps Config Update (`charts/bond-pricing/values.yaml`):**
   - CI updates `image.tag` in `values.yaml` and commits back to Git. *(CI never runs `kubectl apply` directly.)*

6. **Step 6 — ArgoCD Pulls & Syncs (`argocd/application.yaml` / `applicationset-envs.yaml`):**
   - **ArgoCD** detects the Git commit, renders Helm (`values.yaml` + `values-<env>.yaml`), and deploys to separate namespaces (`fi-dev`, `fi-uat` auto-sync; `fi-prod` manual approval).

7. **Step 7 — Zero-Downtime Kubernetes Deployment + DB (`charts/bond-pricing/templates/`):**
   - `initContainer` (`pg_isready`) waits for **PostgreSQL `StatefulSet`** (`bond-pricing-db-0` + `PVC`).
   - App rolls out via **Rolling Update** (`maxUnavailable: 0, maxSurge: 1` + `/healthz` probe), **Blue-Green**, or **Canary**.
   - Secured by `NetworkPolicy` (only app reaches DB `:5432`), least-privilege RBAC, and Vault/K8s `Secret`.

8. **Step 8 — Monitoring, Logging & Alerting (`observability/`):**
   - **Prometheus** scrapes pod/node/app metrics (`/actuator/prometheus`, `node-exporter`, `kube-state-metrics`).
   - **Grafana Alloy** ships container `stdout/stderr` logs to **Loki** (preserves pre-crash/OOM logs).
   - **Grafana** visualizes PromQL (5xx %, p99 latency, memory vs limits) + LogQL, and `PrometheusRule` fires alerts.
