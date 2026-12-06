import json
import logging
import os
from contextlib import asynccontextmanager
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from google.api_core.exceptions import NotFound, ResourceExhausted

from app.config import DATABASE_URL
from app.ml.anomaly_model import detect_ml_anomalies
from app.agent.audit_graph import MODEL_CANDIDATES, build_audit_agent
from app.agent.rag_ingest import ensure_policies_ingested
from app.reports.pdf_exporter import generate_audit_memo_pdf

logger = logging.getLogger(__name__)


def _parse_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "*").strip()
    if not raw or raw == "*":
        return ["*"]
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        ensure_policies_ingested()
    except Exception as exc:
        logger.warning("Skipping automatic policy ingestion on startup: %s", exc)
    yield


app = FastAPI(title="P2P Autonomous Internal Audit & Risk Agent", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_allowed_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)

audit_agent = build_audit_agent()


@app.get("/health")
def health_check():
    return {"status": "ok"}


def run_sql_controls() -> list[dict]:
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    cur = conn.cursor()

    queries = [
        """
        SELECT i.invoice_id, i.invoice_number, v.vendor_name, v.bank_account_number,
               i.invoice_amount::float, e.full_name AS approver_name,
               'SoD Violation' AS control_gap_type, 'SQL_RULE' AS detection_source
        FROM invoices i
        JOIN vendors v ON i.vendor_id = v.vendor_id
        LEFT JOIN purchase_orders po ON i.po_id = po.po_id
        JOIN employees e ON i.approved_by = e.emp_id
        WHERE v.created_by = i.approved_by OR po.created_by = i.approved_by;
        """,
        """
        SELECT i.invoice_id, i.invoice_number, v.vendor_name, v.bank_account_number,
               i.invoice_amount::float, e.full_name AS approver_name,
               'No-PO High-Value Invoice' AS control_gap_type, 'SQL_RULE' AS detection_source
        FROM invoices i
        JOIN vendors v ON i.vendor_id = v.vendor_id
        JOIN employees e ON i.approved_by = e.emp_id
        WHERE i.po_id IS NULL AND i.invoice_amount > 25000.00;
        """,
    ]

    flags = []
    for q in queries:
        cur.execute(q)
        flags.extend([dict(row) for row in cur.fetchall()])

    cur.close()
    conn.close()
    return flags


@app.post("/audit/run")
def run_full_audit():
    sql_flags = run_sql_controls()
    ml_flags = detect_ml_anomalies(contamination=0.04)

    merged: dict[int, dict] = {}
    for flag in sql_flags:
        merged[flag["invoice_id"]] = flag

    for flag in ml_flags:
        inv_id = flag["invoice_id"]
        if inv_id in merged:
            merged[inv_id]["detection_source"] = "BOTH"
            merged[inv_id]["ml_anomaly_score"] = flag["ml_anomaly_score"]
            merged[inv_id]["shap_top_reasons"] = flag["shap_top_reasons"]
        else:
            merged[inv_id] = flag

    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    processed_count = 0
    skipped_count = 0

    try:
        cur.execute("SELECT DISTINCT invoice_id FROM audit_findings WHERE invoice_id IS NOT NULL;")
        existing_invoice_ids = {row[0] for row in cur.fetchall()}

        for inv_id, payload in merged.items():
            if inv_id in existing_invoice_ids:
                skipped_count += 1
                continue

            result = audit_agent.invoke({"raw_finding": payload})
            assessment = result["assessment"]
            gov_log = result["governance_log"]

            cur.execute(
                """
                INSERT INTO audit_findings (
                    invoice_id, detection_source, control_gap_type,
                    ml_anomaly_score, shap_top_reasons, risk_severity,
                    policy_citation, executive_memo
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING finding_id
                """,
                (
                    inv_id,
                    payload["detection_source"][:20],
                    assessment.control_gap_type[:100],
                    payload.get("ml_anomaly_score"),
                    json.dumps(payload.get("shap_top_reasons", {})),
                    assessment.risk_severity[:10],
                    assessment.policy_citation,
                    assessment.executive_memo,
                ),
            )
            finding_id = cur.fetchone()[0]

            cur.execute(
                """
                INSERT INTO agent_audit_logs (
                    finding_id, pii_redacted, model_name,
                    retrieved_chunk_ids, schema_validation_passed, latency_ms
                ) VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    finding_id,
                    gov_log["pii_redacted"],
                    gov_log["model_name"],
                    gov_log["retrieved_chunk_ids"],
                    gov_log["schema_validation_passed"],
                    gov_log["latency_ms"],
                ),
            )
            processed_count += 1

        conn.commit()
    except (ResourceExhausted, NotFound) as exc:
        conn.rollback()
        tried = ", ".join(MODEL_CANDIDATES)
        status_code = 429 if isinstance(exc, ResourceExhausted) else 503
        raise HTTPException(
            status_code=status_code,
            detail=(
                f"Gemini API failed for all configured models ({tried}): {exc.message}. "
                "Update GEMINI_MODEL / GEMINI_FALLBACK_MODEL in .env or wait for quota reset."
            ),
        ) from exc
    finally:
        cur.close()
        conn.close()

    return {
        "status": "completed",
        "findings_processed": processed_count,
        "skipped_existing": skipped_count,
    }


@app.get("/audit/findings")
def get_audit_findings():
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT f.*, i.invoice_number, i.invoice_amount::float, v.vendor_name,
               l.pii_redacted, l.model_name, l.retrieved_chunk_ids,
               l.schema_validation_passed, l.latency_ms, l.logged_at
        FROM audit_findings f
        JOIN invoices i ON f.invoice_id = i.invoice_id
        JOIN vendors v ON i.vendor_id = v.vendor_id
        LEFT JOIN agent_audit_logs l ON f.finding_id = l.finding_id
        ORDER BY f.created_at DESC, f.finding_id DESC;
        """
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return {"findings": rows}


@app.get("/audit/report/{finding_id}/pdf")
def export_finding_pdf(finding_id: int):
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT f.*, i.invoice_number, i.invoice_amount::float, v.vendor_name,
               l.pii_redacted, l.model_name, l.retrieved_chunk_ids
        FROM audit_findings f
        JOIN invoices i ON f.invoice_id = i.invoice_id
        JOIN vendors v ON i.vendor_id = v.vendor_id
        LEFT JOIN agent_audit_logs l ON f.finding_id = l.finding_id
        WHERE f.finding_id = %s;
        """,
        (finding_id,),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Finding not found")

    pdf_buffer = generate_audit_memo_pdf(dict(row))
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Audit_Memo_{finding_id}.pdf"},
    )
