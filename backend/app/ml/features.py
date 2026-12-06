import psycopg2
import pandas as pd
from app.config import DATABASE_URL

FEATURE_COLS = [
    "invoice_amount",
    "amount_zscore",
    "is_no_po",
    "is_weekend",
    "is_after_hours",
]


def load_and_engineer_features() -> pd.DataFrame:
    conn = psycopg2.connect(DATABASE_URL)
    query = """
        SELECT
            i.invoice_id,
            i.invoice_number,
            i.vendor_id,
            v.vendor_name,
            v.bank_account_number,
            i.invoice_amount::float AS invoice_amount,
            i.po_id,
            i.submitted_at,
            e.full_name AS approver_name
        FROM invoices i
        JOIN vendors v ON i.vendor_id = v.vendor_id
        JOIN employees e ON i.approved_by = e.emp_id;
    """
    df = pd.read_sql(query, conn)
    conn.close()

    if df.empty:
        return df

    vendor_stats = df.groupby("vendor_id")["invoice_amount"].agg(["mean", "std"]).reset_index()
    vendor_stats["std"] = vendor_stats["std"].fillna(1.0).replace(0, 1.0)
    df = df.merge(vendor_stats, on="vendor_id", how="left")

    ts = pd.to_datetime(df["submitted_at"])
    df["amount_zscore"] = (df["invoice_amount"] - df["mean"]) / df["std"]
    df["is_no_po"] = df["po_id"].isna().astype(int)
    df["is_weekend"] = ts.dt.dayofweek.isin([5, 6]).astype(int)
    df["is_after_hours"] = ((ts.dt.hour < 8) | (ts.dt.hour > 20)).astype(int)

    return df
