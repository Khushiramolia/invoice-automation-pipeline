from fastapi import FastAPI, UploadFile, HTTPException
from pydantic import BaseModel
from .db import Base, engine, Session, Invoice, row
from .worker import ingest

Base.metadata.create_all(engine)
app = FastAPI(title="Invoice Pipeline")

class Review(BaseModel):
    status: str
    vendor: str | None
    invoice_number: str | None
    date: str | None
    total: float | None
    category: str | None

@app.post("/invoices")
def upload(file: UploadFile):
    new_id = ingest(file.filename, file.file.read())
    if new_id is None:
        raise HTTPException(400, "Use PDF, PNG or JPG")
    return {"id": new_id}

@app.get("/invoices")
def listing():
    with Session() as s:
        return [row(i) for i in s.query(Invoice).order_by(Invoice.id.desc())]

@app.put("/invoices/{invoice_id}")
def review(invoice_id: int, r: Review):
    with Session.begin() as s:
        inv = s.get(Invoice, invoice_id)
        if not inv:
            raise HTTPException(404)
        for k, v in r.model_dump().items():
            setattr(inv, k, v)
    return {"ok": True}
