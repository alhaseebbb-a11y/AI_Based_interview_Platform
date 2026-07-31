# AI-Powered Interview & Evaluation Platform

An end-to-end AI technical interview screening and candidate evaluation platform featuring FastAPI clean architecture, Next.js App Router 3D spatial UI, WebRTC media proctoring, and LLM automated answer scoring.

---

## 🤖 LLM Provider Architecture (Local Ollama & Production Paid API)

The platform enforces the use of real LLMs in all environments. **Mock LLM services have been completely removed.**

```text
                  +--------------------------------+
                  |           LLMService           |
                  |  (Domain Interface Contract)   |
                  +---------------+----------------+
                                  |
            +---------------------+---------------------+
            |                                           |
            v                                           v
+-----------------------+                   +-----------------------+
|    OllamaLLMService   |                   |    Paid LLM API       |
|  (Local Dev & Test)   |                   | (Production OpenAI /  |
|  http://localhost:11434|                   |      Anthropic)       |
+-----------------------+                   +-----------------------+
```

### Supported Providers

1. **Local Development & Testing (`LLM_PROVIDER=ollama`)**
   Uses a locally running [Ollama](https://ollama.com) instance with models such as `llama3`, `mistral`, or `qwen2.5`.
2. **Production Deployment (`LLM_PROVIDER=api`)**
   Uses a paid API provider (OpenAI `gpt-4o` or Anthropic `claude-3-5-sonnet`) configured securely via environment variables.

---

## 🛠️ Local Ollama Setup & Configuration

### 1. Install & Start Ollama
Download Ollama from [ollama.com/download](https://ollama.com/download) and start the local service:

```bash
ollama serve
```

### 2. Download the Model
Pull the desired model (e.g. `llama3`):

```bash
ollama pull llama3
```

### 3. Local Environment Variables (.env)
Set the following in your `.env` file:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
```

---

## 🚀 Production LLM API Configuration

For production deployment using OpenAI or Anthropic:

```env
LLM_PROVIDER=api
LLM_API_KEY=your-production-api-key-here
LLM_MODEL=gpt-4o
LLM_API_PROVIDER=openai
```

> **Note:** Never commit production API keys to source control. Always set `LLM_API_KEY` via environment secrets.

---

## ⚠️ Error Handling & Fault Tolerance

If an LLM service is unreachable or unconfigured:
* **Ollama Offline / Model Missing**: Fails clearly with `503 Service Unavailable` or a descriptive `RuntimeError` rather than returning fake mock data.
* **Paid API Key Invalid / Missing**: Fails with an explicit validation error on startup/request.

---

## 🚀 Quick Start Guide

### Option 1: Run with Docker Compose (Recommended)

To launch the entire platform in containers:

```bash
# 1. Clone & prepare environment
cp .env.example .env

# 2. Start all services
docker compose up -d
```

- **Frontend Application**: `http://localhost:3000`
- **Recruiter Command Center**: `http://localhost:3000/recruiter`
- **FastAPI Documentation**: `http://localhost:8000/docs`

---

### Option 2: Native Local Development Setup

#### 1. Backend Setup (FastAPI & Python 3.11+)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Start FastAPI server
python -m uvicorn ai_interview_platform.main:app --reload --app-dir src
```

* Backend runs at: `http://localhost:8000`

#### 2. Frontend Setup (Next.js 16 & React 19)

```powershell
cd frontend
npm install
npm run dev
```

* Frontend runs at: `http://localhost:3000`

---

## 🧪 Running Unit Tests

To run the backend unit test suite:

```powershell
cd backend
.\.venv\Scripts\python -m pytest tests/test_ollama_llm.py tests/test_candidate_use_cases.py tests/test_evaluation_use_cases.py tests/test_health.py tests/test_proctoring_use_cases.py
```
