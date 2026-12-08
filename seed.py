import os, time, requests
from app.samples import SAMPLES, generate, make_pdf

API = os.getenv("API_URL", "http://localhost:8000")
for _ in range(60):
    try:
        existing = requests.get(f"{API}/invoices", timeout=5).json()
        break
    except requests.RequestException:
        time.sleep(2)
else:
    raise SystemExit("API not reachable")
if not existing:
    for n, s in enumerate(SAMPLES + generate(), 1):
        requests.post(f"{API}/invoices", files={"file": (f"{n}.pdf", make_pdf(s))}).raise_for_status()
