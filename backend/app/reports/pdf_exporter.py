from io import BytesIO
from fpdf import FPDF


def _clean_text(text: str) -> str:
    return str(text).replace("₹", "INR ").encode("latin-1", "replace").decode("latin-1")


def generate_audit_memo_pdf(finding: dict) -> BytesIO:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "EXECUTIVE INTERNAL AUDIT MEMO (PROCURE-TO-PAY)", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(
        0,
        6,
        f"Finding ID: #{finding['finding_id']}  |  Severity: {finding['risk_severity']}  |  Source: {finding['detection_source']}",
        ln=True,
    )
    pdf.ln(4)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Transaction Overview", ln=True)
    pdf.set_font("Helvetica", "", 10)
    details = [
        f"Invoice Number: {finding['invoice_number']}",
        f"Vendor: {finding['vendor_name']}",
        f"Amount: INR {float(finding['invoice_amount']):,.2f}",
        f"Control Gap: {finding['control_gap_type']}",
        f"ML Anomaly Score: {finding.get('ml_anomaly_score') or 'N/A'}",
    ]
    for line in details:
        pdf.cell(0, 6, _clean_text(line), ln=True)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Violated Policy & Control Standard (RAG Grounded)", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, _clean_text(finding["policy_citation"]))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. Executive Risk Assessment & Remediation", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, _clean_text(finding["executive_memo"]))
    pdf.ln(4)

    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(90, 90, 90)
    gov_line = (
        f"AI Governance Trail | Model: {finding.get('model_name', 'N/A')} | "
        f"PII Redacted: {finding.get('pii_redacted', True)} | "
        f"Grounded Chunks: {', '.join(finding.get('retrieved_chunk_ids') or [])}"
    )
    pdf.multi_cell(0, 5, _clean_text(gov_line))

    buffer = BytesIO()
    pdf.output(buffer)
    buffer.seek(0)
    return buffer
