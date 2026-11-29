
# SentinelFlow 🛡️

**An AI-powered cybersecurity investigation agent that analyzes suspicious messages, emails, and URLs.**

SentinelFlow is a defensive cybersecurity assistant designed to help users investigate potentially malicious content. It combines AI-powered planning with specialized analysis tools to collect evidence, assess risks, and generate structured investigation reports.

## ✨ Features

- **AI-Powered Investigation:** Uses Google Gemini to plan and coordinate investigations.
- **Multi-Tool Analysis:** Combines text, email, URL, and domain analysis tools.
- **Threat Intelligence:** Supports VirusTotal and URLhaus lookups for additional threat context.
- **Risk Assessment:** Generates risk scores, classifications, findings, and recommendations.
- **Investigation History:** Stores investigation records and reports using SQLite.
- **Interactive Dashboard:** View investigations, analytics, system information, and reports.
- **Audit Logging:** Records tool execution activity for traceability.
- **Safety Controls:** Restricts tool execution to approved defensive operations.

## 🧰 Tech Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| AI | Google Gemini API |
| Database | SQLite |
| Validation | Pydantic |
| HTTP Requests | HTTPX |
| Testing | Pytest |

## 🏗️ Project Structure

```text
SentinelFlow/
│
├── backend/
│   ├── agent/          # Agent planning and execution
│   ├── ai/             # Gemini integration
│   ├── analysis/       # Investigation report generation
│   ├── config/         # Application settings
│   ├── database/       # SQLite persistence
│   ├── security/       # Execution guard and audit logging
│   ├── tools/          # Specialized analysis tools
│   └── main.py         # FastAPI application
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── tests/              # Automated tests
├── data/               # Local database (generated)
├── .env.example        # Environment variable template
├── .gitignore
└── requirements.txt
```

## ⚙️ Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/snajai-arch/SentinelFlow.git
cd SentinelFlow
```

### 2. Create a virtual environment

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Add your API keys where required:

- Google Gemini API key
- VirusTotal API key (optional)
- URLhaus configuration, if required by the application

**Never commit your `.env` file or expose API keys publicly.**

### 5. Start the application

```bash
python -m uvicorn backend.main:app --reload
```

Open the dashboard:

**http://127.0.0.1:8000/**

API documentation:

**http://127.0.0.1:8000/docs**

Health check:

**http://127.0.0.1:8000/api/health**

## 🧪 Running Tests

Run the automated test suite:

```bash
python -m pytest -q
```

## 🔍 How It Works

1. The user submits suspicious text, an email, or a URL.
2. The AI planner determines which approved analysis tools are relevant.
3. SentinelFlow executes the selected tools and collects evidence.
4. The investigation engine evaluates the collected results.
5. A structured report presents the risk assessment, findings, and recommendations.
6. Investigation results and relevant activity are stored for later review.

## 🔐 Security & Responsible Use

SentinelFlow is designed for **defensive cybersecurity analysis**.

- User-submitted content is treated as untrusted input.
- Tool execution is restricted to approved operations.
- Threat intelligence integrations perform lookups rather than submitting samples.
- Investigation activity is recorded for traceability.
- Findings should be treated as indicators, not definitive proof of malicious activity.

SentinelFlow is a decision-support tool and should not replace professional security review.

## 🚧 Project Status

SentinelFlow is an active hackathon project. Features, reliability, and user experience are being improved continuously.

## 👥 Team NEXORA

Built for the **Agentware 72-Hour Hackathon**.

---

*Making suspicious digital interactions easier to investigate.*
