import time
import httpx

URL = "http://127.0.0.1:8001/order"

while True:
    start = time.time()
    try:
        status = httpx.post(URL, timeout=5).status_code
    except httpx.HTTPError as e:
        status = type(e).__name__
    took = (time.time() - start) * 1000
    print(f"status={status} time={took:.0f}ms")
    time.sleep(0.2)