-- CONTROL TEST 1: DUPLICATE INVOICES
WITH invoice_matches AS (
    SELECT
        i.invoice_id,
        i.invoice_number,
        i.vendor_id,
        v.vendor_name,
        i.invoice_amount,
        i.invoice_date,
        COUNT(*) OVER (
            PARTITION BY i.vendor_id, i.invoice_amount
            ORDER BY i.invoice_date
            RANGE BETWEEN INTERVAL '7 days' PRECEDING AND INTERVAL '7 days' FOLLOWING
        ) AS match_count
    FROM invoices i
    JOIN vendors v ON i.vendor_id = v.vendor_id
)
SELECT
    invoice_id,
    invoice_number,
    vendor_name,
    invoice_amount,
    invoice_date,
    'Duplicate Invoice' AS control_gap_type,
    'SQL_RULE' AS detection_source
FROM invoice_matches
WHERE match_count > 1
ORDER BY vendor_name, invoice_date;

-- CONTROL TEST 2: SPLIT PURCHASES
WITH rolling_vendor_spend AS (
    SELECT
        i.invoice_id,
        i.invoice_number,
        i.vendor_id,
        v.vendor_name,
        i.invoice_amount,
        i.invoice_date,
        e.full_name AS approver_name,
        e.approval_limit,
        COUNT(*) OVER (
            PARTITION BY i.vendor_id, i.approved_by
            ORDER BY i.invoice_date
            RANGE BETWEEN INTERVAL '7 days' PRECEDING AND CURRENT ROW
        ) AS rolling_7d_count,
        SUM(i.invoice_amount) OVER (
            PARTITION BY i.vendor_id, i.approved_by
            ORDER BY i.invoice_date
            RANGE BETWEEN INTERVAL '7 days' PRECEDING AND CURRENT ROW
        ) AS rolling_7d_total
    FROM invoices i
    JOIN vendors v ON i.vendor_id = v.vendor_id
    JOIN employees e ON i.approved_by = e.emp_id
    WHERE i.invoice_amount BETWEEN (e.approval_limit * 0.80) AND e.approval_limit
)
SELECT
    invoice_id,
    invoice_number,
    vendor_name,
    approver_name,
    invoice_amount,
    rolling_7d_count,
    rolling_7d_total,
    approval_limit,
    'Split Purchase' AS control_gap_type,
    'SQL_RULE' AS detection_source
FROM rolling_vendor_spend
WHERE rolling_7d_count >= 2
  AND rolling_7d_total > approval_limit
ORDER BY rolling_7d_total DESC;

-- CONTROL TEST 3: SEGREGATION OF DUTIES (SoD) VIOLATIONS
SELECT
    i.invoice_id,
    i.invoice_number,
    v.vendor_name,
    i.invoice_amount,
    e.full_name AS violating_employee,
    CASE
        WHEN v.created_by = i.approved_by THEN 'SoD Violation: Vendor Creator Approved Invoice'
        WHEN po.created_by = i.approved_by THEN 'SoD Violation: PO Creator Approved Invoice'
    END AS control_gap_type,
    'SQL_RULE' AS detection_source
FROM invoices i
JOIN vendors v ON i.vendor_id = v.vendor_id
LEFT JOIN purchase_orders po ON i.po_id = po.po_id
JOIN employees e ON i.approved_by = e.emp_id
WHERE v.created_by = i.approved_by
   OR po.created_by = i.approved_by;

-- CONTROL TEST 4: HIGH-VALUE NO-PO INVOICES
SELECT
    i.invoice_id,
    i.invoice_number,
    v.vendor_name,
    i.invoice_amount,
    i.invoice_date,
    'No-PO High-Value Invoice' AS control_gap_type,
    'SQL_RULE' AS detection_source
FROM invoices i
JOIN vendors v ON i.vendor_id = v.vendor_id
WHERE i.po_id IS NULL
  AND i.invoice_amount > 25000.00;
