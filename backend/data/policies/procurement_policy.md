# Corporate Procurement & Internal Controls Policy (P2P-2026)

## Section 2.1: Segregation of Duties (SoD)
No single employee shall control more than one incompatible function in the Procure-to-Pay lifecycle. Specifically:
- An employee who creates or modifies a vendor master record is strictly prohibited from approving Purchase Orders (POs) or invoices for that vendor.
- An employee who creates a Purchase Order cannot approve the same PO or its corresponding invoice.
Violations constitute a **HIGH** risk control failure under COSO Principle 10.

## Section 3.2: Duplicate Payment Prevention
Accounts Payable must validate invoice numbers, vendor IDs, and invoice amounts before settlement. Any identical amount billed by the same vendor within a 7-day window must be frozen and investigated for duplicate billing or altered invoice suffixes (e.g., INV-101 vs INV-101A).

## Section 3.4: Approval Thresholds & Split Purchases
- Buyers: up to ₹25,000
- Finance Managers: up to ₹50,000
- Vice Presidents (VP): up to ₹5,00,000
Intentionally splitting a single procurement requirement into multiple smaller invoices within a 7-day rolling window to stay below an approver's limit is strictly prohibited and classified as a **HIGH** risk threshold-evasion violation.

## Section 4.1: Purchase Order Requirement (No-PO Policy)
All non-utility vendor invoices exceeding ₹25,000 must reference a pre-approved Purchase Order (`po_id`). Invoices submitted without a valid PO above this threshold bypass budgetary controls and must be flagged for **MEDIUM** to **HIGH** risk review.

## Section 5.3: Anomalous Posting & After-Hours Controls
Invoices posted outside standard business hours (Mon–Fri, 08:00–20:00) or deviating significantly from a vendor's historical billing mean must undergo secondary review by Internal Audit prior to payout.
