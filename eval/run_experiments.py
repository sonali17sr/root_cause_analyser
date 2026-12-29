import csv, random, re, subprocess, sys, time
import httpx

ROUNDS = 8  # 1 for a trial run, 8 for the real one
PORTS = {"orders": 8001, "payments": 8002, "inventory": 8003}
FAULTS = [("delay", s) for s in PORTS] + [("crash", s) for s in PORTS] + [("errors", "inventory")]

def set_fault(kind, service, on):
    if kind == "crash":
        action = "stop" if on else "start"
        subprocess.run(["docker", "compose", action, service], check=True)
        return
    params = {}
    if on:
        params = {"delay": 1} if kind == "delay" else {"error_rate": 0.5}
    httpx.post(f"http://127.0.0.1:{PORTS[service]}/fault", params=params).raise_for_status()

def read_block(proc):
    lines = []
    while True:
        line = proc.stdout.readline()
        if not line:
            sys.exit("Detector stopped unexpectedly")
        if line.strip() == "---":
            return lines
        lines.append(line.strip())

def simple_guess(lines):
    """Comparison method: blame the most errors, then the slowest."""
    scores = {}
    for line in lines:
        m = re.match(r"ALERT (\w+): (.*)", line)
        if m:
            e = re.search(r"errors (\d+)%", m[2])
            t = re.search(r"slow ([\d.]+)s", m[2])
            scores[m[1]] = (int(e[1]) if e else 0, float(t[1]) if t else 0)
    return max(scores, key=scores.get) if scores else "none"

trials = FAULTS * ROUNDS
random.shuffle(trials)
rows = []
for i, (kind, service) in enumerate(trials, 1):
    print(f"[{i}/{len(trials)}] {kind} on {service}")
    time.sleep(45)  # let the system recover
    proc = subprocess.Popen([sys.executable, "-u", "analyser/detector.py"],
                            stdout=subprocess.PIPE, text=True)
    try:
        while "Watching" not in proc.stdout.readline():
            if proc.poll() is not None:
                sys.exit("Detector failed to start")
        false_alarm = any("ALERT" in l for _ in range(4) for l in read_block(proc))
        set_fault(kind, service, True)
        start, cause, guess, detect = time.time(), "none", "none", ""
        while time.time() - start < 60:
            lines = read_block(proc)
            found = [l for l in lines if l.startswith("ROOT CAUSE")]
            if found:
                cause = found[0].split()[2]
                guess = simple_guess(lines)
                detect = detect or round(time.time() - start)
    finally:
        proc.kill()
        set_fault(kind, service, False)
    print(f"    ranker={cause} simple={guess}")
    rows.append([kind, service, cause, guess, detect, false_alarm])
    with open("eval/results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["fault", "actual", "ranker", "simple", "detect_seconds", "false_alarm"])
        w.writerows(rows)

n = len(rows)
print(f"Ranker accuracy: {sum(r[1] == r[2] for r in rows)}/{n}")
print(f"Simple method:   {sum(r[1] == r[3] for r in rows)}/{n}")
print(f"False alarms:    {sum(r[5] for r in rows)}/{n}")