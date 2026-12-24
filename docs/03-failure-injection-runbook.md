# 03 — Intentional Failure Injection & Live Debugging Runbook

All 4 production failure scenarios below are designed to be tested safely against `bond-pricing` in `lab-helm`.

---

## 1. `OOMKilled` (Exit Code 137)

**Cause:** Container memory usage exceeds `resources.limits.memory`, triggering the Linux kernel OOM killer (`SIGKILL` / exit code `137`).

**Inject:**
```bash
helm upgrade bond-pricing ./charts/bond-pricing -n lab-helm \
  --set resources.limits.memory=16Mi --set resources.requests.memory=8Mi \
  --set 'customCommand=["sh","-c","head -c 50m /dev/zero | tail"]'
```
**Observe:**
- `kubectl get pods -n lab-helm` → `STATUS: OOMKilled` or `CrashLoopBackOff`
- `kubectl describe pod <pod> -n lab-helm` → `Last State: Terminated, Reason: OOMKilled, Exit Code: 137`
- **PromQL:** `kube_pod_container_status_last_terminated_reason{reason="OOMKilled", namespace="lab-helm"}`
- **Loki:** `{namespace="lab-helm", pod=~"bond-pricing-.*"}` (retains pre-crash logs even after pod eviction)

**Fix:**
```bash
helm rollback bond-pricing <PREVIOUS_HEALTHY_REV> -n lab-helm --wait
```

---

## 2. `CrashLoopBackOff` (Bad Startup Command / Missing Env)

**Cause:** Application process exits immediately with non-zero code (e.g. exit code `1` or `127`), causing kubelet to back off (`10s, 20s, 40s...`).

**Inject:**
```bash
helm upgrade bond-pricing ./charts/bond-pricing -n lab-helm \
  --set 'customCommand=["sh","-c","echo FATAL: missing DB_HOST; exit 1"]'
```
**Observe:**
- `kubectl get pods -n lab-helm` → `STATUS: CrashLoopBackOff`, `RESTARTS` incrementing
- `kubectl logs <pod> -n lab-helm --previous` → `FATAL: missing DB_HOST`
- **Loki:** `{namespace="lab-helm"} |= "FATAL"`

**Fix:**
```bash
helm rollback bond-pricing <PREVIOUS_HEALTHY_REV> -n lab-helm --wait
```

---

## 3. Broken `readinessProbe` (Safe Rolling Update Stall)

**Cause:** New `v2` pod starts (`Running`), but `readinessProbe` points to a non-existent path (`/nonexistent`), returning `404`. Because `maxUnavailable: 0` is configured, Kubernetes **halts the rollout** and keeps all `v1` pods serving live traffic!

**Inject:**
```bash
helm upgrade bond-pricing ./charts/bond-pricing -n lab-helm \
  --set readinessProbe.path=/nonexistent --set appVersionLabel=v2-bad
```
**Observe:**
- `kubectl get pods -n lab-helm` → Old `v1` pods remain `1/1 Running` (serving traffic); new `v2-bad` pod stays `0/1 Running`.
- `kubectl describe pod <new-pod> -n lab-helm` → `Warning Unhealthy: Readiness probe failed: HTTP probe failed with statuscode: 404`
- **Zero downtime** for users!

**Fix:**
```bash
helm rollback bond-pricing <PREVIOUS_HEALTHY_REV> -n lab-helm --wait
```

---

## 4. `ImagePullBackOff`

**Cause:** Container image tag does not exist or registry credentials are missing.

**Inject:**
```bash
helm upgrade bond-pricing ./charts/bond-pricing -n lab-helm \
  --set image.tag=nonexistent-tag-999
```
**Observe:**
- `kubectl get pods -n lab-helm` → `STATUS: ErrImagePull` → `ImagePullBackOff`
- `kubectl describe pod <pod> -n lab-helm` → `Failed to pull image "nginx:nonexistent-tag-999": not found`
- Because of `maxUnavailable: 0`, existing `v1` pods stay `1/1 Running`!

**Fix:**
```bash
helm rollback bond-pricing <PREVIOUS_HEALTHY_REV> -n lab-helm --wait
```
