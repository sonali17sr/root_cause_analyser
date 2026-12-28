from prometheus_fastapi_instrumentator import Instrumentator
import os
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI

DB_URL = os.getenv("DB_URL", "postgresql://postgres:devpass@127.0.0.1:5433/postgres")

@asynccontextmanager
async def lifespan(app):
    with psycopg.connect(DB_URL) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS reservations (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT now())""")
    yield

app = FastAPI(title="inventory", lifespan=lifespan)
Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(app)
@app.post("/reserve")
def reserve():
    with psycopg.connect(DB_URL, connect_timeout=2) as conn:
        row = conn.execute(
            "INSERT INTO reservations DEFAULT VALUES RETURNING id"
        ).fetchone()
    return {"reserved": True, "reservation_id": row[0]}