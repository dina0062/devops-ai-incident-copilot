# CrashLoopBackOff Runbook

## Symptoms
- Pod restarting repeatedly (`CrashLoopBackOff`) or exiting with code `137` (`OOMKilled`).

## Diagnostic Steps
1. Inspect pod events and previous logs: `kubectl describe pod <pod>` and `kubectl logs <pod> --previous`.
2. Check memory limits vs. actual working-set memory usage.
3. Review recent deployments or payload spikes before the first restart.
