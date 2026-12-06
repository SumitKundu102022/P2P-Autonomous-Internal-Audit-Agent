import logging
import os
import time
from typing import TypedDict, List, Dict, Any, Optional
from google.api_core.exceptions import NotFound, ResourceExhausted
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import ValidationError

from .guardrails import AuditAssessment, mask_pii
from .rag_ingest import get_policy_vectorstore

logger = logging.getLogger(__name__)


class AuditState(TypedDict):
    raw_finding: Dict[str, Any]
    masked_finding: Dict[str, Any]
    pii_redacted: bool
    policy_context: str
    retrieved_chunk_ids: List[str]
    assessment: Optional[AuditAssessment]
    governance_log: Dict[str, Any]


MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen").strip() or "gemini-4-hydrogen"
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite").strip()
_fallback_models = [m.strip() for m in FALLBACK_MODEL.split(",") if m.strip()]
_default_fallbacks = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
]
MODEL_CANDIDATES = list(dict.fromkeys([MODEL_NAME, *_fallback_models, *_default_fallbacks]))
QUOTA_COOLDOWN_SECONDS = 600

_structured_llm_cache: Dict[str, Any] = {}
_quota_cooldown_until: Dict[str, float] = {}


def _get_structured_llm(model_name: str):
    if model_name not in _structured_llm_cache:
        client = ChatGoogleGenerativeAI(model=model_name, temperature=0.1)
        _structured_llm_cache[model_name] = client.with_structured_output(AuditAssessment)
    return _structured_llm_cache[model_name]


def mask_pii_node(state: AuditState) -> Dict[str, Any]:
    masked, pii_found = mask_pii(state["raw_finding"])
    return {"masked_finding": masked, "pii_redacted": pii_found}


def retrieve_policy_node(state: AuditState) -> Dict[str, Any]:
    vectorstore = get_policy_vectorstore()
    finding = state["masked_finding"]

    query = (
        f"Procurement policy and internal controls for {finding.get('control_gap_type')} "
        f"involving amount {finding.get('invoice_amount')} and {finding.get('detection_source')}"
    )
    docs = vectorstore.similarity_search(query, k=3)

    context_blocks = [
        f"[{d.metadata.get('chunk_id')}] ({d.metadata.get('source')}): {d.page_content}"
        for d in docs
    ]
    chunk_ids = [d.metadata.get("chunk_id", "unknown") for d in docs]

    return {
        "policy_context": "\n\n".join(context_blocks),
        "retrieved_chunk_ids": chunk_ids,
    }


def assess_risk_node(state: AuditState) -> Dict[str, Any]:
    start_time = time.perf_counter()

    system_prompt = (
        "You are a Senior Big 4 Risk Consulting Internal Auditor specializing in Procure-to-Pay (P2P). "
        "Analyze the flagged transaction using ONLY the provided SQL/ML evidence and retrieved company policies. "
        "Cite exact policy sections. Do not invent facts or policy numbers. "
        "You MUST populate every required output field: risk_severity (HIGH, MEDIUM, or LOW), "
        "control_gap_type, policy_citation, executive_memo, and 2 to 4 concrete remediation_steps."
    )
    user_prompt = (
        f"### Flagged Transaction Evidence (PII Masked)\n{state['masked_finding']}\n\n"
        f"### Retrieved Company Policy Clauses\n{state['policy_context']}"
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    now = time.monotonic()
    candidates = [m for m in MODEL_CANDIDATES if _quota_cooldown_until.get(m, 0) <= now]
    if not candidates:
        candidates = MODEL_CANDIDATES

    assessment: Optional[AuditAssessment] = None
    used_model = candidates[0]
    last_error: Optional[Exception] = None

    for candidate in candidates:
        try:
            assessment = _get_structured_llm(candidate).invoke(messages)
            used_model = candidate
            break
        except (ResourceExhausted, NotFound) as exc:
            _quota_cooldown_until[candidate] = time.monotonic() + QUOTA_COOLDOWN_SECONDS
            last_error = exc
            logger.warning(
                "Gemini model '%s' unavailable (%s); switching to fallback model if available.",
                candidate,
                type(exc).__name__,
            )
        except (ValidationError, OutputParserException) as exc:
            last_error = exc
            logger.warning(
                "Gemini model '%s' returned incomplete structured output (%s); trying next model.",
                candidate,
                type(exc).__name__,
            )

    if assessment is None:
        assert last_error is not None
        raise last_error

    latency_ms = int((time.perf_counter() - start_time) * 1000)
    governance_log = {
        "pii_redacted": state["pii_redacted"],
        "model_name": used_model,
        "retrieved_chunk_ids": state["retrieved_chunk_ids"],
        "schema_validation_passed": True,
        "latency_ms": latency_ms,
    }

    return {"assessment": assessment, "governance_log": governance_log}


def build_audit_agent():
    builder = StateGraph(AuditState)
    builder.add_node("mask_pii", mask_pii_node)
    builder.add_node("retrieve_policy", retrieve_policy_node)
    builder.add_node("assess_risk", assess_risk_node)

    builder.add_edge(START, "mask_pii")
    builder.add_edge("mask_pii", "retrieve_policy")
    builder.add_edge("retrieve_policy", "assess_risk")
    builder.add_edge("assess_risk", END)

    return builder.compile()
