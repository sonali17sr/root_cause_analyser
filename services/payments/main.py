import os
import time
import httpx
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="payments")
Instrumentator(excluded_handlers=["/metrics", "/fault"]).instrument(app).expose(app)

INVENTORY_URL = os.getenv("INVENTORY_URL", "http://127.0.0.1:8003")
FAULT = {"delay": 0.0}

@app.post("/fault")  # demo only
def fault(delay: float = 0):
    FAULT["delay"] = delay
    return FAULT

@app.post("/pay")
def pay():
    time.sleep(FAULT["delay"])
    try:
        r = httpx.post(f"{INVENTORY_URL}/reserve", timeout=2)
        r.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(502, "inventory call failed")
    return {"paid": True, "inventory": r.json()}