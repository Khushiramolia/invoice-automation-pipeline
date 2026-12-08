# Invoice Processing Pipeline
Email/upload → OCR → LLM extraction → rules + ML checks → auto-approve or human review.

## Run
1. Optional: `cp .env.example .env` and add an API key. Without one, only the sample layout is read.
2. `docker compose up --build`
3. Dashboard: http://localhost:8501 · API docs: http://localhost:8000/docs

## Gmail (optional)
Enable the Gmail API in Google Cloud, save the desktop OAuth file as `credentials.json`,
run `pip install google-auth-oauthlib` then `python gmail_auth.py`.
Label bill emails `invoices`; unread ones are fetched every 2 minutes.

## Evaluate
`docker compose run --rm worker python evaluate.py`

## Limits
No login (local use only). Anomaly detection starts after 20 approved bills.
Invoice text is sent to the LLM provider, so use sample data for demos.

