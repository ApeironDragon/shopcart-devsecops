# Incident response plan

The detector raises an alert that points here. Phases: detect, contain,
eradicate, recover, learn.

| Phase | What we do on ShopCart | Command / action |
| --- | --- | --- |
| 1. Detect | Read the alert, find the attacker's requests by their IDs | `kubectl -n shopcart logs deploy/shopcart-app \| grep <request_id>` |
| 2. Contain | Save the logs, then cut external access to the app | `kubectl -n shopcart logs deploy/shopcart-app > incident.log` then `kubectl -n shopcart delete networkpolicy allow-app-ingress` |
| 3. Eradicate | Deploy the fixed version and rotate the signing key | `bash scripts/deploy.sh` then `bash scripts/rotate-jwt.sh` |
| 4. Recover | Confirm the app is healthy and the attack now fails | `curl localhost:8080/health`, then replay the attack and see errors only |
| 5. Learn | Write what was slow or missing | `docs/postmortem.md` with the timeline |

With real users, a confirmed database read also means forcing password resets
and notifying affected customers.
