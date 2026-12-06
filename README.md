# P2P Autonomous Internal Audit & Financial Risk Agent

An enterprise-grade **Procure-to-Pay (P2P) Internal Audit & Risk Intelligence Platform** that automates **100% transaction testing** by combining deterministic PostgreSQL control rules, explainable Isolation Forest / SHAP anomaly detection, and a PII-redacted, policy-grounded LangGraph RAG agent.

---

## Business Use Case & Problem Statement

Traditional Procure-to-Pay internal audits rely on manual spreadsheet sampling of 5–10% of invoices, leaving organizations exposed to control bypasses, duplicate disbursements, unauthorized vendor approvals, and policy non-compliance.

This platform addresses those risks for Finance, Procurement, and Internal Audit teams by:
- **Testing 100% of P2P transactions** instead of small samples to surface financial exposure immediately.
- **Detecting both rule-based and behavioral anomalies**, including Segregation of Duties (SoD) conflicts, No-PO high-value invoices, and out-of-hours / statistical spend spikes.
- **Explaining every ML flag transparently** using SHAP feature attributions so auditors can justify findings without black-box guesswork.
- **Grounding executive audit memos in corporate policy** (`procurement_policy.md` and `COSO_Controls.md`) via Retrieval-Augmented Generation (RAG) with strict PII redaction and Pydantic schema validation.
- **Maintaining an AI governance audit trail** (model used, PII redaction status, retrieved policy chunks, schema validation, latency, and timestamp) and generating audit-ready PDF memos.

---

## Solution Architecture & Pipeline

```text
PostgreSQL ERP Data (employees, vendors, purchase_orders, invoices)
   │
   ├──► 1. Deterministic SQL Controls (SoD Violations, No-PO > ₹25,000)
   │
   ├──► 2. ML Anomaly Engine (Isolation Forest + SHAP TreeExplainer)
   │         └─ Features: invoice_amount, amount_zscore, is_no_po, is_weekend, is_after_hours
   │
   ▼
Merged Flagged Invoices (skips already-audited invoice_id records to prevent duplicates)
   │
   ▼
3. LangGraph Audit Agent (mask_pii ──► retrieve_policy ──► assess_risk)
   ├─ mask_pii: Redacts bank accounts, approver/creator names, emails
   ├─ retrieve_policy: Top-3 policy clauses from ChromaDB (p2p_policies)
   └─ assess_risk: Gemini structured output (AuditAssessment) with multi-model fallback
   │
   ▼
PostgreSQL Persistence (audit_findings + agent_audit_logs)
   │
   ▼
React + TypeScript Dashboard (Autonomous Neural Dark UI) & fpdf2 PDF Export
```

---

## Key Features

- **Idempotent Full Audit Execution (`POST /audit/run`):** Combines SQL control flags and ML anomalies, skips `invoice_id` values already recorded in `audit_findings` to prevent duplicate entries and unnecessary LLM calls, and rolls back cleanly on API quota or model errors.
- **AI Governance & Guardrails:**
  - `mask_pii` redacts sensitive fields (`bank_account_number`, `approver_name`, `creator_name`, `vendor_contact_email`, plus regex matching for account numbers and emails) before inference.
  - `AuditAssessment` enforces `risk_severity` (`HIGH` / `MEDIUM` / `LOW`), `control_gap_type`, `policy_citation`, `executive_memo`, and 1–4 `remediation_steps`.
  - Multi-model Gemini resilience automatically fails over across configured models (`GEMINI_MODEL` -> `GEMINI_FALLBACK_MODEL` / default fallback chain) on `ResourceExhausted`, `NotFound`, or incomplete structured outputs.
- **Interactive Audit Dashboard:**
  - **Live Progress Indicator:** Circular SVG percentage ring, animated stage icons, shimmering progress bar, and pipeline stage pills (`SQL Controls`, `ML & SHAP`, `PII & RAG Policy`, `AI Assessment`).
  - **KPI Summary Cards:** Total Financial Exposure, Total Control Gaps, High-Severity Flags, and PII-Redacted AI Runs.
  - **Risk & Control Matrix (RCM):** Live search bar (invoice, vendor, control gap, source, severity, amount) paired with a severity filter and slide-over finding drawer.
  - **AI Governance & Audit Logs:** Descending log table displaying Finding #, Date, Time, Model, PII Redacted, Schema Valid, Grounded Chunks, and Latency.
  - **One-Click PDF Export:** Generates formatted executive internal audit memos via `fpdf2`.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend API** | Python 3.11+, FastAPI `0.115.0`, Uvicorn `0.30.6`, Pydantic `2.9.2`, `python-dotenv` |
| **Database** | PostgreSQL, `psycopg2-binary` `2.9.9` |
| **ML & Explainability** | `pandas` `2.2.3`, `scikit-learn` `1.5.2` (Isolation Forest), `shap` `0.46.0` (`TreeExplainer`), `faker` `30.1.0` |
| **Agentic AI & RAG** | `langgraph` `0.2.34`, `langchain-google-genai` `2.0.1`, `langchain-chroma` `0.1.4`, `chromadb` `0.5.11`, `langchain-text-splitters` |
| **PDF Reporting** | `fpdf2` `2.7.9` |
| **Frontend UI** | React `18.3.1`, TypeScript `5.6.3`, Vite `5.4.9`, Tailwind CSS `3.4.14`, Axios `1.7.7`, Lucide React `0.453.0` |

---

## Project Structure

```text
p2p-risk-audit-agent/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── data/
│   │   └── policies/
│   │       ├── COSO_Controls.md
│   │       └── procurement_policy.md
│   └── app/
│       ├── config.py                  # Loads .env (DATABASE_URL, GOOGLE_API_KEY)
│       ├── main.py                    # FastAPI app, SQL controls, /audit endpoints
│       ├── agent/
│       │   ├── audit_graph.py         # LangGraph 3-node workflow & Gemini fallback chain
│       │   ├── guardrails.py          # PII masking & AuditAssessment Pydantic schema
│       │   └── rag_ingest.py          # Policy chunking & ChromaDB embedding ingestion
│       ├── db/
│       │   ├── schema.sql             # ERP, audit_findings, and agent_audit_logs tables
│       │   ├── seed_data.py           # Synthetic P2P dataset + 4 injected anomalies
│       │   └── control_queries.sql    # Reference SQL control queries
│       ├── ml/
│       │   ├── features.py            # SQL load & behavioral feature engineering
│       │   ├── anomaly_model.py       # Isolation Forest scoring
│       │   └── explain.py             # SHAP TreeExplainer top drivers
│       └── reports/
│           └── pdf_exporter.py        # Executive audit memo PDF generator
└── frontend/
    ├── index.html
    ├── package.json
    ├── tailwind.config.js
    └── src/
        ├── App.tsx                    # Main dashboard shell, tabs & audit orchestration
        ├── index.css                  # Autonomous Neural Dark theme & animations
        └── components/
            ├── AuditStatusIndicator.tsx
            ├── AuditLogView.tsx
            ├── FindingDrawer.tsx
            ├── KpiCards.tsx
            └── RiskMatrixTable.tsx
```

---

## Configuration

`backend/app/config.py` loads environment variables from `.env` in the repository root (`p2p-risk-audit-agent/.env`) or `backend/.env` (with explicit shell environment variables taking precedence).

Copy `.env.example` to `.env` (or `backend/.env`) and configure:

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/p2p_audit
GOOGLE_API_KEY=your_google_api_key_here

# Optional: Gemini primary and fallback models
GEMINI_MODEL=gemini-4-hydrogen
GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite
```

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DATABASE_URL` | Yes (or uses default) | `postgresql://postgres:postgres@localhost:5432/p2p_audit` | PostgreSQL connection string |
| `GOOGLE_API_KEY` | Yes | — | Google Gemini API key for embeddings (`models/gemini-embedding-001`) and LLM inference |
| `GEMINI_MODEL` | No | `gemini-4-hydrogen` | Primary Gemini model tried first in `assess_risk_node` |
| `GEMINI_FALLBACK_MODEL` | No | `gemini-3.5-flash-lite` | Comma-separated fallback model(s) used on quota exhaustion, unavailability, or schema parse failure |
| `ALLOWED_ORIGINS` | No | `*` | Comma-separated CORS origins allowed by FastAPI (e.g., `https://your-app.vercel.app,http://localhost:5173`) |
| `VITE_API_BASE_URL` | No (Frontend) | `http://127.0.0.1:8000` | Backend API base URL injected at build time on Vercel |

---

## Quick Start

### 1. Backend Setup

```bash
cd backend
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Initialize PostgreSQL & Seed Synthetic P2P Data

```bash
createdb p2p_audit
psql -d p2p_audit -f app/db/schema.sql
python -m app.db.seed_data
```

### 3. Ingest Policy Documents into ChromaDB

```bash
python -c "from app.agent.rag_ingest import ingest_policies; ingest_policies()"
```

### 4. Start the Backend API Server

```bash
uvicorn app.main:app --reload
```

The API will run at `http://127.0.0.1:8000`.

### 5. Start the Frontend Dashboard

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser and click **Run Full Audit**.

---

## Deployment (Vercel + Render / Docker)

- **Frontend (Vercel):** Set Root Directory to `frontend`, Build Command `npm run build`, Output Directory `dist`, and environment variable `VITE_API_BASE_URL=https://<your-backend-url>`.
- **Backend (Render Blueprint via `render.yaml`):** Uses `rootDir: backend`, `GET /health` check, and automatic ChromaDB policy ingestion on startup if the collection is empty. Configure `DATABASE_URL` (e.g., Neon or Render Postgres), `GOOGLE_API_KEY`, and `ALLOWED_ORIGINS=https://<your-app>.vercel.app`.
- **Backend (Docker):** Build and run from `backend/Dockerfile` (`docker build -t p2p-audit-backend ./backend`).

---

## API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check endpoint returning `{"status": "ok"}` |
| `POST` | `/audit/run` | Runs SQL controls + Isolation Forest/SHAP + LangGraph RAG on un-audited flagged invoices; returns `{"status": "completed", "findings_processed": <int>, "skipped_existing": <int>}` |
| `GET` | `/audit/findings` | Returns all persisted findings joined with invoice, vendor, and `agent_audit_logs` metadata ordered by `created_at DESC, finding_id DESC` |
| `GET` | `/audit/report/{finding_id}/pdf` | Streams an `application/pdf` executive audit memo for the specified finding |
