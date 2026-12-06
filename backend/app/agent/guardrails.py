import re
from typing import Literal, List, Dict, Any
from pydantic import BaseModel, Field, field_validator


class AuditAssessment(BaseModel):
    risk_severity: Literal["HIGH", "MEDIUM", "LOW"] = Field(
        ..., description="Overall risk rating based on financial exposure and policy breach."
    )
    control_gap_type: str = Field(
        ..., description="Standardized control gap label (e.g., Split Purchase, SoD Violation, Price Anomaly)."
    )
    policy_citation: str = Field(
        ..., description="Exact section and clause from the retrieved Procurement Policy."
    )
    executive_memo: str = Field(
        ..., description="Plain-English summary for non-technical leadership explaining what happened and the exposure."
    )
    remediation_steps: List[str] = Field(
        ...,
        min_length=1,
        max_length=4,
        description="2 to 4 concrete, actionable next steps for the audit team.",
    )

    @field_validator("remediation_steps", mode="before")
    @classmethod
    def clamp_remediation_steps(cls, v: Any) -> Any:
        if isinstance(v, list):
            cleaned = [step for step in v if isinstance(step, str) and step.strip()]
            return cleaned[:4]
        return v


def mask_pii(payload: Dict[str, Any]) -> tuple[Dict[str, Any], bool]:
    masked = payload.copy()
    pii_found = False

    for key in ["bank_account_number", "approver_name", "creator_name", "vendor_contact_email"]:
        if key in masked and masked[key]:
            masked[key] = f"[REDACTED_{key.upper()}]"
            pii_found = True

    for k, v in masked.items():
        if isinstance(v, str):
            new_v = re.sub(r"\b\d{9,18}\b", "[REDACTED_ACCOUNT_NO]", v)
            new_v = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[REDACTED_EMAIL]", new_v)
            if new_v != v:
                masked[k] = new_v
                pii_found = True

    return masked, pii_found
