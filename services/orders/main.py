import time
from prometheus_fastapi_instrumentator import Instrumentator
import os
import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI(title="orders")
Instrumentator(excluded_handlers=["/metrics", "/fault"]).instrument(app).expose(app)

FAULT = {"delay": 0.0}

@app.post("/fault")  # demo only
def fault(delay: float = 0):
    FAULT["delay"] = delay
    return FAULT
PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://127.0.0.1:8002")

@app.post("/order")
def order():
    time.sleep(FAULT["delay"])
    try:
        r = httpx.post(f"{PAYMENTS_URL}/pay", timeout=2)
        r.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(502, "payments call failed")
    return {"order": "created", "payment": r.json()}