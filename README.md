# Finance AI Manager v2.0 — Web Application

Full-stack personal finance platform migrated from Tkinter desktop to **React + FastAPI**.

## Architecture

```
React Frontend (Vite + Tailwind + Recharts)
        ↓ HTTP / SSE
FastAPI Backend (backend/)
        ↓
ServiceContainer → AnalyticsService / MLService / AIAssistantService
        ↓
SQLite Database (data/finance.db)
```

**Preserved business logic:** `app/services/`, `app/ml/`, `app/ai/`, `app/repositories/`, `app/database/`, `app/models/`

**Removed:** Tkinter UI (`app/ui/`, `app/widgets/`, `app/themes/`, `app/charts/`)

## Quick Start

### Backend

```bash
pip install -r requirements.txt
python main.py
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
npm install
npm run dev
# UI: http://localhost:5173
```

## API Endpoints

| Group | Endpoints |
|-------|-----------|
| Transactions | `GET/POST /api/transactions`, `PUT/DELETE /api/transactions/{id}` |
| Categories | `GET/POST /api/categories`, `PUT/DELETE /api/categories/{id}` |
| Budgets | `GET/POST /api/budgets`, `PUT/DELETE /api/budgets/{id}` |
| Analytics | `GET /api/analytics/dashboard`, `/cashflow`, `/categories`, `/budget` |
| ML | `GET /api/ml/report`, `/forecast`, `/anomalies`, `/categorization` |
| AI | `POST /api/ai/chat` (SSE streaming), `GET /api/ai/health-score` |
| Reports | `GET /api/reports/csv`, `/excel`, `/pdf` |

## Environment

Copy `.env.example` to `.env` and set:

```
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://api.avalai.ir/v1
```

## Tests

```bash
python -m pytest tests/ -q
```

## Project Structure

```
finance/
├── app/              # Core business logic (preserved)
├── backend/          # FastAPI API layer
│   ├── main.py
│   ├── api/          # Route handlers
│   └── schemas.py    # Pydantic models
├── frontend/         # React SPA
│   └── src/
│       ├── pages/    # Dashboard, Transactions, AI, etc.
│       └── api/      # Axios client
├── config/           # App settings JSON
├── data/             # SQLite DB, exports, logs
└── tests/            # Service layer tests
```
