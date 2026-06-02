from fastapi import FastAPI

from agents.dispute_handler import analyze_dispute
from agents.operator import generate_ops_digest
from agents.support_lead import triage_support_ticket
from mock_data import (
    mock_dispute_payload,
    mock_operator_batch_payload,
    mock_support_ticket_payload,
)
from models import (
    DisputeAnalysisResponse,
    DisputePayload,
    OperatorBatchPayload,
    OperatorDigestResponse,
    SupportTicketPayload,
    SupportTriageResponse,
)

app = FastAPI(
    title="Lighthouse Week-1 Prototype",
    description="Human-in-the-loop marketplace ops agents for disputes, support, and morning digests.",
    version="0.1.0",
)


@app.get("/")
async def root():
    return {
        "name": "Lighthouse Week-1 Prototype",
        "message": "Deterministic AI-agent-style workflows for messy marketplace operations.",
        "agents": ["Dispute Handler", "Support Lead", "Operator"],
        "human_in_the_loop": True,
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/mock/dispute", response_model=DisputePayload)
async def get_mock_dispute():
    return mock_dispute_payload()


@app.get("/mock/support-ticket", response_model=SupportTicketPayload)
async def get_mock_support_ticket():
    return mock_support_ticket_payload()


@app.get("/mock/operator-batch", response_model=OperatorBatchPayload)
async def get_mock_operator_batch():
    return mock_operator_batch_payload()


@app.post(
    "/agents/dispute-handler/analyze",
    response_model=DisputeAnalysisResponse,
)
async def dispute_handler_analyze(payload: DisputePayload):
    return analyze_dispute(payload)


@app.post(
    "/agents/support-lead/triage",
    response_model=SupportTriageResponse,
)
async def support_lead_triage(payload: SupportTicketPayload):
    return triage_support_ticket(payload)


@app.post(
    "/agents/operator/digest",
    response_model=OperatorDigestResponse,
)
async def operator_digest(payload: OperatorBatchPayload):
    return generate_ops_digest(payload)
