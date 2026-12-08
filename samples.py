"""Synthetic bills, plus an offline parser for their fixed layout."""
import io, random, re
from reportlab.pdfgen import canvas

KEYS = ["Vendor", "Invoice", "Date", "Item", "Subtotal", "Tax", "Total"]
SAMPLES = [("Sharma Furniture", "101", "2026-10-05", "office chair", 10000, 1800, 11800),
           ("Metro Electronics", "E-55", "2026-10-19", "laptop", 50000, 9000, 59000),
           ("City Stationers", "S-9", "2026-11-02", "notebook paper", 800, 144, 944),
           ("Net Services", "N-31", "2026-11-15", "internet broadband", 1000, 180, 1180),
           ("Sharma Furniture", "101", "2026-10-05", "office chair", 10000, 1800, 11800),
           ("Metro Electronics", "E-60", "2026-12-01", "printer", 9000, 1620, 12000)]

def make_pdf(values):
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for n, (k, v) in enumerate(zip(KEYS, values)):
        c.drawString(72, 780 - 24 * n, f"{k}: {v}")
    c.save()
    return buf.getvalue()

def parse(text):
    d = dict(re.findall(r"^(\w+): (.+)$", text, re.M))
    items = [{"description": d["Item"], "amount": d["Subtotal"]}] if "Item" in d and "Subtotal" in d else []
    return {"vendor": d.get("Vendor"), "invoice_number": d.get("Invoice"), "date": d.get("Date"),
            "items": items, "subtotal": d.get("Subtotal"), "tax": d.get("Tax"), "total": d.get("Total")}

CATALOG = {
    "Sharma Furniture": (["office chair", "wooden desk", "sofa", "cupboard", "bookshelf"], 2000, 20000),
    "Metro Electronics": (["laptop", "monitor", "printer", "router", "keyboard"], 1000, 60000),
    "City Stationers": (["notebook paper", "pens", "stapler", "markers", "envelopes"], 100, 2000),
    "Net Services": (["internet broadband", "electricity bill", "water charges", "phone charges"], 500, 5000)}

def generate(count=194, seed=7):
    rng = random.Random(seed)
    out = []
    for n in range(count):
        vendor = rng.choice(list(CATALOG))
        items, low, high = CATALOG[vendor]
        sub = rng.randrange(low, high, 50)
        tax = round(sub * 0.18)
        total = sub + tax + (500 if n % 20 == 19 else 0)  # deliberate wrong total
        date = f"2026-{rng.randint(1, 11):02d}-{rng.randint(1, 28):02d}"
        bill = (vendor, f"G-{1000 + n}", date, rng.choice(items), sub, tax, total)
        out.append(out[-7] if n % 25 == 24 else bill)  # deliberate duplicate
    return out
