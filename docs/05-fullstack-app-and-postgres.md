# 05 — Full-Stack Bond Pricing App + PostgreSQL StatefulSet Deployment

## Architecture Diagram

```mermaid
flowchart LR
    User[Browser / API Client] -->|HTTP :80 / NodePort :30800| AppSvc[Service: bond-pricing]
    AppSvc --> AppPods["Deployment: bond-pricing (2 Replicas)<br/>FastAPI + psycopg2<br/>initContainer: pg_isready"]
    Secret["Secret: bond-pricing-db-secret<br/>POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB"] -.->|env / secretKeyRef| AppPods
    Secret -.->|envFrom| DBPod
    AppPods -->|TCP :5432| DBSvc[Service: bond-pricing-db]
    DBSvc --> DBPod["StatefulSet: bond-pricing-db-0<br/>postgres:16-alpine"]
    DBPod -->|Mount /var/lib/postgresql/data| PVC["PVC: pgdata-bond-pricing-db-0<br/>(local-path 1Gi)"]
```

---

## Key Kubernetes Design Decisions (Interview Points)

1. **Why `StatefulSet` for PostgreSQL instead of `Deployment`?**
   - Provides a **stable pod identity** (`bond-pricing-db-0`) and a **dedicated PersistentVolumeClaim** (`pgdata-bond-pricing-db-0`) that survives pod restarts/rescheduling.
2. **Why `Secret` (`secretKeyRef` / `envFrom`) for DB Credentials?**
   - Credentials are never hardcoded in `Deployment` YAML or container images. In production, this `Secret` is populated by **External Secrets Operator (AWS Secrets Manager / OCI Vault)** or **Sealed Secrets**, never committed as plaintext in Git.
3. **Why an `initContainer` (`pg_isready`) + Deep `/healthz` Probe?**
   - Prevents `CrashLoopBackOff` on cold cluster boot by waiting until PostgreSQL is accepting TCP connections.
   - `/healthz` executes `SELECT 1` against PostgreSQL — if the DB goes down, Kubernetes marks the app pod `NotReady` (`503`) and stops routing traffic to it.

---

## Step-by-Step Build & Deploy Commands

```bash
# 1. Build the FastAPI + psycopg2 container image (on VM)
cd app/
docker build -t bond-pricing:v1 .

# 2. Import the image into k3s containerd (so k3s can run it without an external registry)
docker save bond-pricing:v1 | sudo k3s ctr images import -

# 3. Deploy with Helm (overriding DB password via CLI, never committing real secrets)
helm upgrade --install bond-pricing ./charts/bond-pricing \
  -n lab-helm --create-namespace \
  --set db.password="StrongLabPass#2026" \
  --set service.type=NodePort \
  --set service.nodePort=30800 \
  --wait

# 4. Verify pods, StatefulSet, PVC, and Secret
kubectl get pods,sts,pvc,secret -n lab-helm

# 5. Test the API & PostgreSQL persistence
curl -s http://127.0.0.1:30800/healthz
curl -s http://127.0.0.1:30800/api/bonds
curl -s -X POST http://127.0.0.1:30800/api/bonds \
  -H "Content-Type: application/json" \
  -d '{"isin":"DE0001102580","issuer":"German Bund 10Y","coupon_pct":2.60,"yield_pct":2.42,"price":101.550}'
```
