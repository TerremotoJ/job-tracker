# Job Application Tracker

A Python tool that reads my job-search emails from Gmail, uses a local LLM (Qwen2.5 on Ollama) to pull out the company, role and stage of each application, and tracks every application in SQLite with a small Streamlit dashboard.

Email text is processed on my own machine: nothing is sent to a hosted AI service.

## How it works

1. **Fetch** (`gmail/fetch_emails.py`): reads emails through the Gmail API with the read-only scope, for one or two accounts, and stores them in SQLite. Emails already stored are skipped.
2. **Extract** (`processing/process_emails.py`): sends each new email to Qwen2.5 on Ollama, which returns JSON with company, position, work type and event type (application, interview, rejection, offer) in English or Portuguese. An email is only marked as processed once the model has answered, so failures are retried on the next run.
3. **Group** (`processing/process_applications.py`): groups the events into applications by company and position. A gap of 45 days or more starts a new application, so a reapplication is tracked separately. Each application keeps its latest status.
4. **Dashboard** (`dashboard.py`): shows totals by status, a status chart, applications over time, time to last contact and a table of every application.

All scripts share one database, `db/database.sqlite`.

## Project structure

```text
├── ai/                 # Prompt and extraction call to the local model
├── db/                 # Database location and schema
├── exports/            # Exports every table to CSV
├── gmail/              # Gmail API fetching
├── group_csv/          # Experiment: LLM-judged grouping over a CSV export
├── processing/         # Extraction and grouping steps
├── .env.example        # Environment variables template
├── dashboard.py        # Streamlit dashboard
└── requirements.txt
```

## Getting started

### Prerequisites
- Python 3.10+
- [Ollama](https://ollama.com/) running locally with the model pulled: `ollama pull qwen2.5:7b-instruct`
- A Google Cloud project with the Gmail API enabled and an OAuth 2.0 client (desktop app)

### Install
```bash
git clone https://github.com/TerremotoJ/job-tracker.git
cd job-tracker
pip install -r requirements.txt
cp .env.example .env
```
Fill in `.env` with your OAuth client details. The second account is optional.

### Run
From the repository root:
```bash
python -m db.init_db
python -m gmail.fetch_emails
python -m processing.process_emails
python -m processing.process_applications
streamlit run dashboard.py
```

To export every table to `exports/`:
```bash
python -m exports.export_csv
```

## Privacy

- OAuth credentials live in `.env`, and the OAuth tokens, CSV exports and the database are excluded from git.
- The Gmail scope is read-only, so the tool cannot change or send mail.
- Database writes use parameterised queries.
