DEPENDS_ON = {"orders": ["payments"], "payments": ["inventory"], "inventory": []}

def rank(alerts, first_bad):
    earliest = min(first_bad[s] for s in alerts)
    results = []
    for s in alerts:
        score, reasons = 0, []
        if not any(d in alerts for d in DEPENDS_ON[s]):
            score += 3
            reasons.append("its dependencies look healthy")
        if first_bad[s] == earliest:
            score += 2
            reasons.append("among the first to fail")
        if any(s in DEPENDS_ON[other] for other in alerts):
            score += 1
            reasons.append("a service depending on it is failing")
        results.append((score, s, reasons))
    return sorted(results, reverse=True)