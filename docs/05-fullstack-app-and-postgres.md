# 05 — Full-Stack Java Spring Boot App + PostgreSQL StatefulSet + JFrog Artifactory

## Architecture Diagram

```mermaid
flowchart LR
    CI["Maven Build (JDK 17 + JUnit Tests)<br/>-> Multi-Stage Thin JRE Image"] -->|Push| Artifactory["JFrog Artifactory<br/>artifactory.internal.fixedincome.local"]
    Artifactory -->|Pull via imagePullSecret| AppPods["Deployment: bond-pricing (2 Replicas)<br/>Spring Boot 3 + JPA + Actuator<br/>initContainer: pg_isready"]
    User[Browser / API Client] -->|HTTP :80 / NodePort :30800| AppSvc[Service: bond-pricing]
    AppSvc --> AppPods
    Secret["Secret: bond-pricing-db-secret<br/>POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB"] -.->|env / secretKeyRef| AppPods
    Secret -.->|envFrom| DBPod
    AppPods -->|TCP :5432| DBSvc[Service: bond-pricing-db]
    DBSvc --> DBPod["StatefulSet: bond-pricing-db-0<br/>postgres:16-alpine"]
    DBPod -->|Mount /var/lib/postgresql/data| PVC["PVC: pgdata-bond-pricing-db-0<br/>(local-path 1Gi)"]
```

---

## Key Design & Interview Points

1. **Multi-Stage Dockerfile (JDK Build → Thin JRE Runtime):**
   - **Stage 1 (`maven:3.9-eclipse-temurin-17`):** Compiles Java 17 code, runs **JUnit 5 unit tests** (`mvn -B test` / `mvn -B clean package`), and produces the fat JAR.
   - **Stage 2 (`eclipse-temurin:17-jre-jammy`):** Copies **only the JAR** into a thin JRE-only image (multi-arch `amd64` + `arm64`, no JDK/Maven), runs as non-root `appuser`, and sets `-XX:MaxRAMPercentage=75.0` so the JVM respects Kubernetes memory limits.
2. **JFrog Artifactory Integration:**
   - CI pushes immutable images to `artifactory.internal.fixedincome.local/docker-local/bond-pricing:<sha>`.
   - Kubernetes pulls from Artifactory using `imagePullSecrets`.
3. **PostgreSQL `StatefulSet` + `Secret` + `PVC`:**
   - Stable pod identity (`bond-pricing-db-0`) + persistent storage (`pgdata-bond-pricing-db-0`).
   - Credentials injected via Kubernetes `Secret` (`secretKeyRef`), never hardcoded.
   - `initContainer` (`pg_isready`) + deep `/healthz` (`SELECT 1`) probe prevent startup race conditions.
