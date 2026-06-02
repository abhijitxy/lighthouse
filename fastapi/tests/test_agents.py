from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from agents.dispute_handler import analyze_dispute
from agents.operator import generate_ops_digest
from agents.support_lead import triage_support_ticket
from models import (
    DisputePayload,
    MarketplaceOrder,
    OperatorBatchPayload,
    SupportTicketPayload,
    TrackingStatus,
)


def test_stale_tracking_produces_high_priority_operator_alert():
    batch = OperatorBatchPayload(
        run_at=datetime(2026, 6, 1, 9, 0, tzinfo=timezone.utc),
        orders=[
            MarketplaceOrder(
                order_id="ORD-STUCK",
                buyer_id="BUY-1",
                seller_id="SEL-1",
                order_value=510.0,
                created_at=datetime(2026, 5, 20, tzinfo=timezone.utc),
                tracking_status=TrackingStatus(
                    carrier="UPS",
                    tracking_number="1Z-STUCK",
                    status="in_transit",
                    last_update_at=datetime(2026, 5, 23, tzinfo=timezone.utc),
                    delivery_eta=None,
                ),
            )
        ],
    )

    digest = generate_ops_digest(batch)

    assert digest.highest_priority_item is not None
    assert digest.highest_priority_item.issue_type == "stale_tracking"
    assert digest.highest_priority_item.severity == "high"


def test_dispute_with_missing_tracking_proof_requires_human_review():
    payload = DisputePayload(
        order_id="ORD-PROOF",
        buyer_id="BUY-2",
        seller_id="SEL-2",
        order_value=320.0,
        buyer_message="Tracking says delivered but I never received the package.",
        seller_message="This was delivered to the front door.",
        tracking_status=TrackingStatus(
            carrier="FedEx",
            tracking_number="FEDEX-PROOF",
            status="delivered",
            last_update_at=datetime(2026, 5, 30, tzinfo=timezone.utc),
            delivered_at=datetime(2026, 5, 30, tzinfo=timezone.utc),
            proof_of_delivery_url=None,
        ),
        buyer_refund_count_90d=1,
        seller_rating=4.8,
        seller_open_disputes=1,
    )

    result = analyze_dispute(payload)

    assert "tracking_status.proof_of_delivery_url" in result.fields_needing_human_review
    assert "buyer_seller_message_conflict" in result.fields_needing_human_review
    assert result.risk_level in {"medium", "high"}


def test_support_ticket_missing_payout_fields_requires_human_approval():
    payload = SupportTicketPayload(
        ticket_id="TCK-PAYOUT",
        customer_id="SEL-3",
        customer_role="seller",
        subject="Payout is wrong",
        message="My payout did not match what I expected.",
        payout_id=None,
        payout_expected_amount=None,
        payout_received_amount=210.0,
    )

    result = triage_support_ticket(payload)

    assert result.ticket_category == "payout_question"
    assert result.human_approval_required is True
    assert "payout_id" in result.missing_information
    assert "payout_expected_amount" in result.missing_information
