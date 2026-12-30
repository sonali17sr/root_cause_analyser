import json
import time
import httpx
import pandas as pd
import streamlit as st

PROM = "http://127.0.0.1:9091/api/v1/query_range"
LATENCY = ('sum by (job) (rate(http_request_duration_seconds_sum[30s]))'
           ' / sum by (job) (rate(http_request_duration_seconds_count[30s]))')

st.title("Root Cause Analyser")

@st.fragment(run_every=5)
def live():
    try:
        with open("analyser/state.json") as f:
            state = json.load(f)
    except (OSError, ValueError):
        st.info("Waiting for the detector...")
        return

    if time.time() - state["time"] > 20:
        st.warning("Detector is not sending updates.")
    elif not state["ranked"]:
        st.success("No alerts")
    else:
        st.error(f"Root cause: {state['ranked'][0][1]}")
        for score, service, reasons in state["ranked"]:
            st.write(f"**{service}** (score {score}): {state['evidence'][service]}")
            st.caption("; ".join(reasons))

    now = time.time()
    data = httpx.get(PROM, params={"query": LATENCY, "start": now - 300,
                                   "end": now, "step": 5}).json()["data"]["result"]
    series = {d["metric"]["job"]: pd.Series(
        {pd.to_datetime(t, unit="s"): float(v) for t, v in d["values"]})
        for d in data}
    st.subheader("Response time in seconds (last 5 minutes, UTC)")
    st.line_chart(pd.DataFrame(series))

live()