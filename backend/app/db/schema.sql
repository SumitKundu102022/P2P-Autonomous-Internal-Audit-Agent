-- 1. Core ERP Tables
CREATE TABLE employees (
    emp_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    department VARCHAR(50) NOT NULL,
    role VARCHAR(50) NOT NULL,
    approval_limit NUMERIC(12, 2) NOT NULL
);

CREATE TABLE vendors (
    vendor_id SERIAL PRIMARY KEY,
    vendor_name VARCHAR(120) NOT NULL,
    category VARCHAR(60) NOT NULL,
    bank_account_number VARCHAR(50) NOT NULL,
    created_by INT REFERENCES employees(emp_id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_approved BOOLEAN DEFAULT TRUE
);

CREATE TABLE purchase_orders (
    po_id SERIAL PRIMARY KEY,
    vendor_id INT REFERENCES vendors(vendor_id),
    created_by INT REFERENCES employees(emp_id),
    approved_by INT REFERENCES employees(emp_id),
    po_amount NUMERIC(12, 2) NOT NULL,
    po_date DATE NOT NULL
);

CREATE TABLE invoices (
    invoice_id SERIAL PRIMARY KEY,
    invoice_number VARCHAR(50) NOT NULL,
    po_id INT REFERENCES purchase_orders(po_id),
    vendor_id INT REFERENCES vendors(vendor_id),
    invoice_amount NUMERIC(12, 2) NOT NULL,
    invoice_date DATE NOT NULL,
    submitted_at TIMESTAMP NOT NULL,
    approved_by INT REFERENCES employees(emp_id),
    status VARCHAR(20) DEFAULT 'PENDING'
);

-- 2. Audit Findings & Risk Control Matrix (RCM) Table
CREATE TABLE audit_findings (
    finding_id SERIAL PRIMARY KEY,
    invoice_id INT REFERENCES invoices(invoice_id),
    detection_source VARCHAR(20) NOT NULL,
    control_gap_type VARCHAR(100) NOT NULL,
    ml_anomaly_score NUMERIC(5, 4),
    shap_top_reasons JSONB,
    risk_severity VARCHAR(10) NOT NULL,
    policy_citation TEXT NOT NULL,
    executive_memo TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. AI Governance & Model Control Log
CREATE TABLE agent_audit_logs (
    log_id SERIAL PRIMARY KEY,
    finding_id INT REFERENCES audit_findings(finding_id),
    pii_redacted BOOLEAN DEFAULT TRUE,
    model_name VARCHAR(50) NOT NULL,
    retrieved_chunk_ids TEXT[],
    schema_validation_passed BOOLEAN DEFAULT TRUE,
    latency_ms INT,
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
