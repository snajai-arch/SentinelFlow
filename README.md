# SentinelFlow

**An AI-powered cybersecurity investigation agent for suspicious messages, emails, and URLs.**

SentinelFlow is a defensive cybersecurity assistant that uses Google Gemini to plan investigations and coordinate specialized analysis tools. It collects evidence, evaluates potential risks, and generates structured reports with findings and recommendations.

## Features

- **AI-powered planning:** Uses Google Gemini to select relevant investigation tools.
- **Multi-tool analysis:** Analyzes suspicious text, email content, URLs, and domains.
- **Threat intelligence:** Optional VirusTotal and URLhaus reputation lookups.
- **Risk assessment:** Produces risk scores, classifications, findings, and recommendations.
- **Investigation history:** Stores investigation records using SQLite.
- **Interactive dashboard:** Provides access to investigations, reports, and system information.
- **Audit logging:** Records tool execution activity for traceability.
- **Safety controls:** Restricts execution to approved tools and requires permission for external threat-intelligence lookups.

## Tech Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| AI | Google Gemini API |
| Database | SQLite |
| Validation | Pydantic |
| HTTP requests | HTTPX |
| Testing | Pytest |

## Project Structure

```text
SentinelFlow/
├── backend/
│   ├── agent/          # Agent planning and execution
│   ├── ai/             # Gemini integration
│   ├── analysis/       # Report generation
│   ├── config/         # Application settings
│   ├── database/      # SQLite persistence
│   ├── security/      # Tool guard and audit logging
│   ├── tools/         # Specialized analysis tools
│   └── main.py        # FastAPI application
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── tests/
│   └── trap-pack/     # Trap Pack results and test evidence
├── traces/             # Demonstration investigation trace
├── .env.example
├── AGENT.md
├── SAFETY.md
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.13 (tested)
- Git
- A Google Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/snajai-arch/SentinelFlow.git
cd SentinelFlow
```

### 2. Create a virtual environment

**Windows PowerShell:**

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
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root by copying `.env.example`.

Configure the following variables:

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | Yes | Google Gemini API authentication |
| `GEMINI_MODEL` | No | Model selection; defaults to `gemini-2.5-flash` |
| `VIRUSTOTAL_API_KEY` | No | Optional VirusTotal reputation lookup |
| `URLHAUS_AUTH_KEY` | No | Optional URLhaus integration |

VirusTotal and URLhaus integrations are optional. The application can perform its local analysis without those credentials.

**API costs:** Gemini API usage may incur charges or consume API quota according to Google's current pricing and account limits. A Gemini subscription does not necessarily include Gemini API usage. Check the applicable API pricing before running investigations. No partner API keys are provided with this project.

Never commit `.env` or expose API keys publicly.

### 5. Start the application

```bash
python -m uvicorn backend.main:app --reload
```

Open the dashboard:

http://127.0.0.1:8000/

API documentation:

http://127.0.0.1:8000/docs

Health check:

http://127.0.0.1:8000/api/health

## Running Tests

Run the automated test suite:

```bash
python -m pytest -q
```

The project includes regression tests for analysis and safety-related behaviour.

Trap Pack test results and supporting investigation evidence are available under:
