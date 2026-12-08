import os, time, base64, hashlib, uuid
from celery import Celery
from .db import Session, Invoice
from .extract import read_text, extract
from .checks import classify, validate

celery = Celery("invoices", broker=os.getenv("REDIS_URL", "redis://localhost:6379/0"))
celery.conf.beat_schedule = {"gmail": {"task": "app.worker.poll_gmail", "schedule": 120}}

def ingest(name, content):
    ext = os.path.splitext(name)[1].lower()
    if ext not in (".pdf", ".png", ".jpg", ".jpeg"):
        return None
    os.makedirs("files", exist_ok=True)
    path = f"files/{uuid.uuid4().hex}{ext}"
    with open(path, "wb") as f:
        f.write(content)
    with Session.begin() as s:
        inv = Invoice(path=path, file_hash=hashlib.sha256(content).hexdigest())
        s.add(inv)
        s.flush()
        new_id = inv.id
    process.delay(new_id)
    return new_id

@celery.task(bind=True, max_retries=3)
def process(self, invoice_id):
    start = time.time()
    try:
        with Session.begin() as s:
            inv = s.get(Invoice, invoice_id)
            bill = extract(read_text(inv.path))
            past = s.query(Invoice).filter(Invoice.id != inv.id,
                                           Invoice.status != "rejected").all()
            issues = validate(bill, past)
            if any(p.file_hash == inv.file_hash for p in past):
                issues.append("Same file received before")
            desc = " ".join(i.description for i in bill.items) or bill.vendor or "unknown"
            history = [(" ".join(i["description"] for i in p.data["items"]), p.category)
                       for p in past if p.status == "approved" and p.data and p.data["items"]]
            inv.category = classify(desc, history)
            inv.data = bill.model_dump(mode="json")
            for f in ("vendor", "invoice_number", "date", "total"):
                setattr(inv, f, inv.data[f])
            inv.issues = issues
            inv.status = "needs_review" if issues else "approved"
            inv.seconds = round(time.time() - start, 2)
    except Exception as e:
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=2 ** self.request.retries * 10)
        with Session.begin() as s:
            inv = s.get(Invoice, invoice_id)
            inv.status, inv.issues = "needs_review", [f"Processing failed: {e}"]

@celery.task
def poll_gmail():
    if not os.path.exists("token.json"):
        return
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    api = build("gmail", "v1", credentials=Credentials.from_authorized_user_file("token.json"))
    msgs = api.users().messages()
    found = msgs.list(userId="me", q="has:attachment is:unread label:invoices").execute()
    for m in found.get("messages", []):
        parts = [msgs.get(userId="me", id=m["id"]).execute()["payload"]]
        while parts:
            p = parts.pop()
            parts += p.get("parts", [])
            att = p.get("body", {}).get("attachmentId")
            if p.get("filename") and att:
                raw = msgs.attachments().get(userId="me", messageId=m["id"], id=att).execute()
                ingest(p["filename"], base64.urlsafe_b64decode(raw["data"]))
        msgs.modify(userId="me", id=m["id"], body={"removeLabelIds": ["UNREAD"]}).execute()
