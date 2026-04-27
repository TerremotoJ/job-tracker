# 💼 AI-Powered Job Application Tracker

An automated, AI-driven pipeline that connects to your Gmail, extracts job application events (applications, interviews, rejections, offers) using local LLMs, and visualizes your job search journey in a beautifully designed Streamlit dashboard.

## ✨ Features

- **📩 Automated Email Ingestion**: Connects securely to the Gmail API to fetch job-related emails.
- **🤖 Local AI Extraction**: Utilizes local LLMs (via Ollama and Qwen2.5) to parse unstructured email bodies and extract structured data (Company, Position, Status).
- **⚙️ Data Pipeline & Grouping**: Intelligently groups multiple emails belonging to the same application thread, preventing duplicates.
- **📊 Interactive Dashboard**: A sleek Streamlit dashboard using custom CSS and Plotly for deep insights into your application conversion rates, timelines, and response times.
- **🔒 Privacy First**: All LLM processing happens locally. Sensitive data (emails, tokens) are excluded from version control.

## 📂 Project Structure

```text
├── ai/                 # AI extraction logic and LLM prompts
├── config/             # Environment configs and OAuth tokens
├── db/                 # SQLite database and initialization scripts
├── exports/            # Utility scripts to export DB to CSV
├── gmail/              # Gmail API integration and fetching scripts
├── processing/         # Data pipeline to process and aggregate events
├── .env.example        # Environment variables template
├── dashboard.py        # Streamlit web application
└── requirements.txt    # Python dependencies
```

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.9+
- [Ollama](https://ollama.ai/) installed locally with the `qwen2.5:7b-instruct` model pulled (`ollama run qwen2.5:7b-instruct`).
- A Google Cloud Project with the Gmail API enabled and OAuth 2.0 Client credentials.

### 2. Installation

Clone the repository and install dependencies:
```bash
git clone https://github.com/yourusername/job-tracker.git
cd job-tracker
pip install -r requirements.txt
```

### 3. Configuration
1. Copy the environment template:
   ```bash
   cp .env.example .env
   ```
2. Fill in your `.env` file with your Google Cloud credentials.

### 4. Running the Pipeline
Run the data ingestion and processing pipeline in order:

```bash
# 1. Fetch recent emails from Gmail
python -m gmail.fetch_emails

# 2. Process raw emails with local AI to extract events
python -m processing.process_emails

# 3. Aggregate individual events into unified applications
python -m processing.process_applications
```

### 5. Launch the Dashboard
Start the interactive Streamlit dashboard:
```bash
streamlit run dashboard.py
```

## 🛠️ Technology Stack
- **Backend/Pipeline**: Python, SQLite3
- **AI/LLM**: Ollama, Qwen2.5 (Local Execution)
- **APIs**: Google Gmail API
- **Frontend/Data Viz**: Streamlit, Plotly, Pandas

