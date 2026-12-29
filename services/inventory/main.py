import os
import random
import time
from contextlib import asynccontextmanager
import psycopg
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator

DB_URL = os.getenv("DB_URL", "postgresql://postgres:devpass@127.0.0.1:5433/postgres")
FAULT = {"delay": 0.0, "error_rate": 0.0}

@asynccontextmanager
async def lifespan(app):
    with psycopg.connect(DB_URL) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS reservations (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT now())""")
    yield

app = FastAPI(title="inventory", lifespan=lifespan)
Instrumentator(excluded_handlers=["/metrics", "/fault"]).instrument(app).expose(app)

@app.post("/fault")  # demo only, never put this in a real app
def fault(delay: float = 0, error_rate: float = 0):
    FAULT.update(delay=delay, error_rate=error_rate)
    return FAULT

@app.post("/reserve")
def reserve():
    time.sleep(FAULT["delay"])
    if random.random() < FAULT["error_rate"]:
        raise HTTPException(500, "injected fault")
    with psycopg.connect(DB_URL, connect_timeout=2) as conn:
        row = conn.execute(
            "INSERT INTO reservations DEFAULT VALUES RETURNING id"
        ).fetchone()
    return {"reserved": True, "reservation_id": row[0]}