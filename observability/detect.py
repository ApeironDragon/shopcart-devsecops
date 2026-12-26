"""Reads ShopCart JSON logs on stdin and raises an alert when an attack pattern appears."""
import json
import sys
from collections import defaultdict, deque
from datetime import datetime, timedelta

# event: (how many, within this window, incident name)
RULES = {
    "suspicious_input": (3, timedelta(minutes=1), "Injection attempts"),
    "login_failed": (10, timedelta(minutes=5), "Login brute force"),
}
seen = defaultdict(deque)
last_alert = {}

for line in sys.stdin:
    try:
        entry = json.loads(line)
        count, window, name = RULES[entry["event"]]
        now = datetime.fromisoformat(entry["ts"])
    except (ValueError, KeyError, TypeError):
        continue
    hits = seen[entry["event"]]
    hits.append((now, entry["request_id"]))
    while hits and now - hits[0][0] > window:
        hits.popleft()
    if len(hits) < count or now - last_alert.get(name, now - window * 2) < window:
        continue
    last_alert[name] = now
    alert = {"alert": name, "ts": entry["ts"], "events": len(hits), "path": entry["path"],
             "request_ids": [rid for _, rid in hits][-3:]}
    print(f"\n*** ALERT: {name} ({len(hits)} events) -> follow docs/incident-response.md", flush=True)
    print(json.dumps(alert, indent=2), flush=True)
    with open("incidents.jsonl", "a") as f:
        f.write(json.dumps(alert) + "\n")
