# PromQL & LogQL Interview Query Reference

## 1. Pod Memory Usage vs Limits (% of Limit)
```promql
100 * (
  sum by (namespace, pod, container) (
    container_memory_working_set_bytes{container!="", image!=""}
  )
  /
  sum by (namespace, pod, container) (
    kube_pod_container_resource_limits{resource="memory"}
  )
)
```

## 2. 5xx Error Rate (%) and p99 Latency
```promql
# 5xx Error Rate (% over 5m)
100 * (
  sum by (service, namespace) (rate(http_requests_total{status=~"5.."}[5m]) or vector(0))
  /
  sum by (service, namespace) (rate(http_requests_total[5m]))
)

# p99 Request Latency (seconds)
histogram_quantile(
  0.99,
  sum by (le, service, namespace) (rate(http_request_duration_seconds_bucket[5m]))
)
```

## 3. Pre-Crash Logs of a Restarted / OOMKilled Pod (LogQL)
```logql
{namespace="lab-argocd", pod=~"bond-pricing-.*"}
```
Filter for errors/OOM:
```logql
{namespace="lab-argocd", pod=~"bond-pricing-.*"} |~ "(?i)(error|panic|oom|killed|exception|fatal)"
```
