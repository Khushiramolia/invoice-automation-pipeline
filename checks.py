from difflib import SequenceMatcher
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

WORDS = {"Furniture": "chair,desk,table,sofa,cupboard,bookshelf,cabinet,bench,stool,wardrobe",
         "Electronics": "laptop,monitor,printer,router,keyboard,mouse,webcam,headset,charger,projector",
         "Stationery": "notebook,paper,pens,stapler,markers,envelopes,folder,pencil,register,glue",
         "Utilities": "internet,broadband,electricity,water charges,phone charges,gas,recharge,power,fibre,telephone"}
SEED = {c: w.split(",") for c, w in WORDS.items()}

def classify(text, history):
    """history: approved (text, category) pairs, so corrections improve the model."""
    pairs = [(t, c) for c, ts in SEED.items() for t in ts] + history
    x, y = zip(*pairs)
    model = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)),
                          LogisticRegression(C=10))
    return model.fit(x, y).predict([text])[0]

def similar(a, b):
    return SequenceMatcher(None, (a or "").lower(), (b or "").lower()).ratio()

def validate(bill, past):
    issues = [f"Missing {f}" for f in ("vendor", "invoice_number", "date", "total")
              if getattr(bill, f) is None]
    if None not in (bill.subtotal, bill.total):
        if abs(bill.subtotal + (bill.tax or 0) - bill.total) > 1:
            issues.append("Subtotal + tax does not match total")
    if bill.items and bill.subtotal is not None:
        if abs(sum(i.amount for i in bill.items) - bill.subtotal) > 1:
            issues.append("Items do not add up to subtotal")
    for p in past:
        if similar(p.vendor, bill.vendor) > 0.85 and p.invoice_number == bill.invoice_number:
            issues.append(f"Possible duplicate of #{p.id}")
            break
    totals = [p.total for p in past if p.status == "approved" and p.total is not None]
    if len(totals) >= 20 and bill.total is not None:
        forest = IsolationForest(contamination=0.05, random_state=0)
        forest.fit(pd.DataFrame({"total": totals}))
        if forest.predict(pd.DataFrame({"total": [bill.total]}))[0] == -1:
            issues.append("Unusual amount compared with history")
    return issues
