# ATS Resume Reviewer Agent

AI-powered ATS resume review and improvement system using **LLaMA 3.3** via **Groq**.

---

## Architecture

```
Frontend (React + Tailwind)
      ↓
Backend API (FastAPI)
      ↓
Agent Layer (Parser → ATS Scorer → Improvement → Rewriter)
      ↓
LLM (LLaMA 3.3 via Groq)
      ↓
Database (SQLite)
```

## Features

| Mode | Input | Output |
|------|-------|--------|
| ATS Check | Resume PDF | Score 0–100, section breakdown, XAI reasons, keyword analysis |
| Improve Resume | Resume PDF + JD | Suggestions, rewritten sections, keyword alignment |

---

## Quick Start

### 1. Get a Groq API Key
Sign up at [console.groq.com](https://console.groq.com) — free tier available.

### 2. Configure Backend
```bash
cd backend
copy .env.example .env
# Edit .env and set GROQ_API_KEY=your_key_here
```

### 3. Start Everything (Windows)
Double-click `start_all.bat` — opens backend and frontend in separate terminals.

**Or manually:**

**Backend:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### 4. Open the App
- **App:** http://localhost:5173
- **API Docs:** http://localhost:8000/docs

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/resume/upload` | Upload PDF resume |
| `GET`  | `/api/v1/resume/{id}` | Get parsed resume |
| `POST` | `/api/v1/ats/score` | Run ATS scoring |
| `GET`  | `/api/v1/ats/{id}/latest` | Get latest ATS result |
| `POST` | `/api/v1/improve/suggest` | Get improvement suggestions |
| `POST` | `/api/v1/improve/rewrite` | Rewrite resume sections |
| `POST` | `/api/v1/improve/full` | Full pipeline (suggest + rewrite) |

---

## Agent Design

| Agent | Responsibility |
|-------|---------------|
| **Parser Agent** | PDF extraction → section detection → structured JSON |
| **ATS Scorer Agent** | Rule-based + LLM scoring with XAI explanations |
| **Improvement Agent** | Identify weak points, generate targeted suggestions |
| **Rewriter Agent** | Rewrite content aligned with JD — no hallucination |

---

## Engineering Principles
- Modular design with clear separation of concerns
- Explainability (XAI) — every score has a WHY
- No hallucination policy — AI never fabricates experience
- Deterministic rule-based scoring + LLM qualitative adjustment
- SQLite database for persistence (easily swap to PostgreSQL)

---

## Running Tests
```bash
cd backend
venv\Scripts\activate
pip install pytest
pytest tests/ -v
```
