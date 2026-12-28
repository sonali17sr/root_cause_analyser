from fastapi import FastAPI

app = FastAPI(title="inventory")

@app.post("/reserve")
def reserve():
    return {"reserved": True}