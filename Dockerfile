FROM python:3.12-slim
RUN apt-get update && apt-get install -y tesseract-ocr
WORKDIR /srv
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
