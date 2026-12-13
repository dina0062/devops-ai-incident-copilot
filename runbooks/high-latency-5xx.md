# High Latency & 5xx Runbook

## Symptoms
- Elevated HTTP 5xx error rate or p95/p99 latency spike on the service.

## Diagnostic Steps
1. Check status code distribution and upstream dependency errors/timeouts.
2. Compare metrics against the most recent release SHA or config change.
3. Verify database connections, thread pools, and downstream rate limits.
