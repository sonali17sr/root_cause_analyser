import json
import time
from datetime import datetime
from html import escape

import httpx
import pandas as pd
import streamlit as st

PROM = "http://127.0.0.1:9091/api/v1/query_range"
LATENCY = ('sum by (job) (rate(http_request_duration_seconds_sum[30s]))'
           ' / sum by (job) (rate(http_request_duration_seconds_count[30s]))')
SERVICES = ["orders", "payments", "inventory"]  # in request order
COLORS = {"orders": "#7AA2FF", "payments": "#C79BFF", "inventory": "#4FD1C5"}

st.set_page_config(page_title="Root Cause Analyser", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&display=swap');
.stApp, .stApp h1, .stApp h3, .stApp p {font-family:'IBM Plex Sans',sans-serif}
.verdict {padding:4px 0 4px 18px;border-left:6px solid var(--c);margin:8px 0 28px}
.verdict b {display:block;font-size:2rem;line-height:1.2}
.verdict span {color:#9AABC4}
.chain {display:flex;align-items:stretch;flex-wrap:wrap;gap:8px}
.node {flex:1;min-width:190px;padding:18px;border:2px solid var(--c);border-radius:10px}
.node.root {background:#3A1822}
.node h4 {margin:0;padding:0;font-size:1.25rem}
.node em {color:var(--c);font-style:normal;font-weight:600}
.node p {margin:8px 0 0;color:#9AABC4;font-size:.9rem}
.link {align-self:center;color:#5C6F8C;font-size:.85rem}
</style>""", unsafe_allow_html=True)


def load_state():
    try:
        with open("analyser/state.json") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return None
    return state if time.time() - state["time"] < 20 else None


def node(service, state, cause):
    if state is None:
        color, status, detail = "#5C6F8C", "Unknown", "No data from the detector"
    elif service == cause:
        color, status, detail = "#FF5C72", "Root cause", state["evidence"][service]
    elif service in state["evidence"]:
        color, status, detail = "#FFB454", "Affected", state["evidence"][service]
    else:
        color, status, detail = "#3DD68C", "Healthy", "No alerts"
    css = "node root" if service == cause else "node"
    return (f'<div class="{css}" style="--c:{color}"><h4>{service.title()}</h4>'
            f'<em>{status}</em><p>{escape(detail)}</p></div>')


def response_times():
    now = time.time()
    try:
        reply = httpx.get(PROM, timeout=3, params={
            "query": LATENCY, "start": now - 300, "end": now, "step": 5})
        data = reply.json()["data"]["result"]
    except (httpx.HTTPError, ValueError, KeyError):
        st.info("Can't reach Prometheus. Run: docker compose up -d")
        return
    if not data:
        st.info("No requests yet. Run: python load/traffic.py")
        return
    frame = pd.DataFrame({d["metric"]["job"]: pd.Series(
        {datetime.fromtimestamp(t): float(v) for t, v in d["values"]})
        for d in data}).reindex(columns=SERVICES)
    st.line_chart(frame, color=[COLORS[s] for s in SERVICES], y_label="seconds")


st.title("Root Cause Analyser")


@st.fragment(run_every=5)
def live():
    state = load_state()
    ranked = state["ranked"] if state else []
    cause = ranked[0][1] if ranked else None

    if state is None:
        color, title, note = "#5C6F8C", "Waiting for the detector", "Run: python analyser/detector.py"
    elif cause:
        color, title = "#FF5C72", f"{cause.title()} is the likely root cause"
        note = "; ".join(ranked[0][2]).capitalize()
    else:
        color, title, note = "#3DD68C", "All services are healthy", "Watching for failures"
    st.markdown(f'<div class="verdict" style="--c:{color}"><b>{title}</b>'
                f'<span>{escape(note)}</span></div>', unsafe_allow_html=True)

    chain = '<div class="link">calls</div>'.join(node(s, state, cause) for s in SERVICES)
    st.markdown(f'<div class="chain">{chain}</div>', unsafe_allow_html=True)

    log = st.session_state.setdefault("log", [])
    if state:
        event = f"{cause.title()} named as root cause" if cause else "All clear"
        if (log and log[0]["Event"] != event) or (not log and cause):
            log.insert(0, {"Time": datetime.now().strftime("%H:%M:%S"), "Event": event})

    left, right = st.columns([2, 1], gap="large")
    with left:
        st.subheader("Response time")
        response_times()
    with right:
        st.subheader("Timeline")
        if log:
            st.dataframe(log[:10], hide_index=True)
        else:
            st.caption("No incidents since you opened this page.")


live()