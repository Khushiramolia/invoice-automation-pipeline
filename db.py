import os
from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, DateTime, func
from sqlalchemy.orm import declarative_base, sessionmaker

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///local.db"))
Session = sessionmaker(engine)
Base = declarative_base()

class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True)
    path = Column(String)
    file_hash = Column(String, index=True)
    status = Column(String, default="processing")
    vendor = Column(String)
    invoice_number = Column(String)
    date = Column(String)
    total = Column(Float)
    category = Column(String)
    data = Column(JSON)
    issues = Column(JSON, default=list)
    seconds = Column(Float)
    created = Column(DateTime, server_default=func.now())

def row(i):
    return {c.name: getattr(i, c.name) for c in i.__table__.columns}
