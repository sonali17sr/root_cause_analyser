import os
import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI(title="payments")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://127.0.0.1:8003")

@app.post("/pay")
def pay():
    try:
        r = httpx.post(f"{INVENTORY_URL}/reserve", timeout=2)
        r.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(502, "inventory call failed")
    return {"paid": True, "inventory": r.json()}