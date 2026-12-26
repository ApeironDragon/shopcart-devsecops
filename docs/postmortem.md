# Post-mortem: replayed injection + brute-force incident

## Timeline (2026-12-26)
| Time | Event |
| --- | --- |
| T+0   | Attack replayed (injection probes + 12 login attempts) |
| T+~2s | Detector raised "Injection attempts" and "Login brute force" alerts |
| T+... | Attacker requests identified by request_id in the logs |
| T+... | App isolated (allow-app-ingress NetworkPolicy deleted) |
| T+... | Signing key rotated |
| T+... | Access restored, app healthy, replayed attack returns no data |

## What worked
- Structured logs with request_id made the attacker's requests easy to isolate.
- Network segmentation let us cut the app off without touching the database.

## What to improve
- The detector is pattern-based and can be evaded with encoding or a slow attack.
- /metrics is public in this lab; in production it would be internal only.
- Alerting is console-only; a real deployment needs a SIEM or paging.
