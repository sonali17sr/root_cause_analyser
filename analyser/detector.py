import json
import math
import statistics
import time
import httpx
from ranker import rank
PROM = "http://127.0.0.1:9091/api/v1/query"
SERVICES = ["orders", "payments", "inventory"]

ERRORS = ('sum by (job) (rate(http_requests_total{status="5xx"}[30s]))'
          ' / sum by (job) (rate(http_requests_total[30s]))')
LATENCY = ('sum by (job) (rate(http_request_duration_seconds_sum[30s]))'
           ' / sum by (job) (rate(http_request_duration_seconds_count[30s]))')

def query(q):
    while True:
        try:
            reply = httpx.get(PROM, params={"query": q}, timeout=3)
            data = reply.json()["data"]["result"]
            break
        except (httpx.HTTPError, ValueError, KeyError):
            print("Can't reach Prometheus, retrying in 5s...", flush=True)
            time.sleep(5)
    values = {d["metric"]["job"]: float(d["value"][1]) for d in data}
    return {k: v for k, v in values.items() if not math.isnan(v)}
def too_high(value, history, min_change):
    limit = max(3 * statistics.stdev(history), min_change)
    return value - statistics.mean(history) > limit

print("Learning normal behaviour for 1 minute...")
baseline = {s: [] for s in SERVICES}
for _ in range(12):
    latency = query(LATENCY)
    for s in SERVICES:
        baseline[s].append(latency.get(s, 0))
    time.sleep(5)

print("Watching. Break something now.")
bad_count = {s: 0 for s in SERVICES}
first_bad = {}
while True:
    up, errors, latency = query("up"), query(ERRORS), query(LATENCY)
    alerts, evidence = [], {}
    for s in SERVICES:
        problems = []
        if up.get(s, 0) == 0:
            problems.append("down")
        if errors.get(s, 0) > 0.05:
            problems.append(f"errors {errors[s]:.0%}")
        if too_high(latency.get(s, 0), baseline[s], 0.2):
            problems.append(f"slow {latency[s]:.2f}s")

        if problems:
            bad_count[s] += 1
            first_bad.setdefault(s, time.time())
        else:
            bad_count[s] = 0
            first_bad.pop(s, None)

        if bad_count[s] >= 3:
            alerts.append(s)
            evidence[s] = ", ".join(problems)
            print(f"ALERT {s}: {evidence[s]}")

    ranked = rank(alerts, first_bad) if alerts else []
    if ranked:
        score, cause, reasons = ranked[0]
        print(f"ROOT CAUSE: {cause} (score {score}): {'; '.join(reasons)}")

    with open("analyser/state.json", "w") as f:
        json.dump({"time": time.time(), "evidence": evidence, "ranked": ranked}, f)
    print("---", flush=True)
    time.sleep(5)