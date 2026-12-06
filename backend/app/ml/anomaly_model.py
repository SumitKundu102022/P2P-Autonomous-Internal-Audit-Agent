from sklearn.ensemble import IsolationForest
from app.ml.features import load_and_engineer_features, FEATURE_COLS
from app.ml.explain import compute_shap_reasons


def detect_ml_anomalies(contamination: float = 0.04) -> list[dict]:
    df = load_and_engineer_features()
    if df.empty:
        return []

    X = df[FEATURE_COLS].fillna(0)
    model = IsolationForest(contamination=contamination, random_state=42)
    df["anomaly_flag"] = model.fit_predict(X)

    raw_scores = -model.decision_function(X)
    df["ml_anomaly_score"] = (raw_scores - raw_scores.min()) / (
        raw_scores.max() - raw_scores.min() + 1e-9
    )

    flagged_df = df[df["anomaly_flag"] == -1]
    shap_map = compute_shap_reasons(
        model=model,
        X=X,
        row_indices=flagged_df.index.tolist(),
        feature_cols=FEATURE_COLS,
    )

    results = []
    for idx, row in flagged_df.iterrows():
        results.append({
            "invoice_id": int(row["invoice_id"]),
            "invoice_number": row["invoice_number"],
            "vendor_name": row["vendor_name"],
            "bank_account_number": row["bank_account_number"],
            "approver_name": row["approver_name"],
            "invoice_amount": round(float(row["invoice_amount"]), 2),
            "detection_source": "ML_ANOMALY",
            "control_gap_type": "Statistical / Behavioral Anomaly",
            "ml_anomaly_score": round(float(row["ml_anomaly_score"]), 4),
            "shap_top_reasons": shap_map.get(idx, {}),
        })

    return results
