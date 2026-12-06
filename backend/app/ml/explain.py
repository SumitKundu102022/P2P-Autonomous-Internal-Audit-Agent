import shap
import pandas as pd
from sklearn.ensemble import IsolationForest


def compute_shap_reasons(
    model: IsolationForest,
    X: pd.DataFrame,
    row_indices: list[int],
    feature_cols: list[str],
    top_k: int = 3,
) -> dict[int, dict[str, float]]:
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X)

    explanations: dict[int, dict[str, float]] = {}
    for idx in row_indices:
        row_shap = shap_values[idx]
        ranked = sorted(zip(feature_cols, row_shap), key=lambda pair: pair[1])[:top_k]
        explanations[idx] = {feat: round(float(val), 4) for feat, val in ranked}

    return explanations
