from __future__ import annotations

from agents.shared import (
    confidence_score,
    contains_any,
    days_since,
    generate_structured_recommendation,
    is_missing,
    money,
    normalize_text,
)
from models import DisputeAnalysisResponse, DisputePayload


DELIVERY_TERMS = [
    "not arrived",
    "didn't arrive",
    "didnt arrive",
    "havent got",
    "haven't got",
    "late",
    "lost",
    "missing",
    "no package",
    "never received",
    "not recived",
    "wheres my",
]
DAMAGED_TERMS = ["damaged", "broken", "cracked", "scratched", "smashed"]
NOT_AS_DESCRIBED_TERMS = [
    "not as described",
    "wrong item",
    "fake",
    "counterfeit",
    "different color",
    "doesn't match",
    "doesnt match",
]
DELIVERED_TERMS = ["delivered", "signed", "front door", "mailroom", "proof"]


def analyze_dispute(payload: DisputePayload) -> DisputeAnalysisResponse:
    buyer_text = normalize_text(payload.buyer_message)
    seller_text = normalize_text(payload.seller_message)
    all_text = normalize_text(payload.buyer_message, payload.seller_message)
    tracking = payload.tracking_status
    tracking_status = (tracking.status or "").lower() if tracking else ""

    missing_fields = _missing_fields(payload)
    buyer_says_not_received = contains_any(buyer_text, DELIVERY_TERMS)
    seller_says_delivered = contains_any(seller_text, DELIVERED_TERMS)
    delivered_by_tracking = tracking_status == "delivered" or bool(
        tracking and tracking.delivered_at
    )
    stale_tracking_days = days_since(tracking.last_update_at) if tracking else None
    tracking_is_stale = bool(
        stale_tracking_days is not None
        and stale_tracking_days >= 5
        and tracking_status not in {"delivered", "cancelled", "refunded"}
    )
    messages_conflict = buyer_says_not_received and (
        seller_says_delivered or delivered_by_tracking
    )

    review_fields = list(missing_fields)
    if messages_conflict:
        review_fields.append("buyer_seller_message_conflict")
    if seller_says_delivered and not delivered_by_tracking:
        review_fields.append("seller_delivery_claim_without_carrier_match")
    if buyer_says_not_received and delivered_by_tracking and (
        not tracking or is_missing(tracking.proof_of_delivery_url)
    ):
        review_fields.append("tracking_status.proof_of_delivery_url")

    category = _category_for(all_text, buyer_says_not_received, tracking_is_stale)
    risk_level = _risk_level(
        payload,
        missing_fields=missing_fields,
        messages_conflict=messages_conflict,
        tracking_is_stale=tracking_is_stale,
        buyer_says_not_received=buyer_says_not_received,
        delivered_by_tracking=delivered_by_tracking,
    )

    recommendation_context = generate_structured_recommendation(
        {
            "category": category,
            "risk_level": risk_level,
            "missing_fields": missing_fields,
            "messages_conflict": messages_conflict,
            "tracking_is_stale": tracking_is_stale,
        }
    )

    review_fields = list(dict.fromkeys(review_fields))
    return DisputeAnalysisResponse(
        dispute_category=recommendation_context["category"],
        short_summary=_summary(payload, recommendation_context["category"], tracking_is_stale),
        risk_level=recommendation_context["risk_level"],
        recommended_next_action=_next_action(
            recommendation_context["risk_level"],
            recommendation_context["category"],
            review_fields,
            tracking_is_stale,
            messages_conflict,
        ),
        buyer_draft_message=_buyer_draft(payload, recommendation_context["category"]),
        seller_draft_message=_seller_draft(payload, recommendation_context["category"]),
        confidence_score=confidence_score(
            0.88,
            len(missing_fields),
            conflict_penalty=0.1 if messages_conflict else 0.0,
        ),
        fields_needing_human_review=review_fields,
    )


def _missing_fields(payload: DisputePayload) -> list[str]:
    missing = []
    if is_missing(payload.order_id):
        missing.append("order_id")
    if is_missing(payload.buyer_message):
        missing.append("buyer_message")
    if is_missing(payload.seller_message):
        missing.append("seller_message")
    if payload.order_value is None:
        missing.append("order_value")
    if payload.buyer_refund_count_90d is None:
        missing.append("buyer_refund_count_90d")
    if payload.seller_rating is None:
        missing.append("seller_rating")

    tracking = payload.tracking_status
    if tracking is None:
        missing.extend(
            [
                "tracking_status",
                "tracking_status.status",
                "tracking_status.last_update_at",
                "tracking_status.delivery_eta",
            ]
        )
        return missing

    if is_missing(tracking.status):
        missing.append("tracking_status.status")
    if tracking.last_update_at is None:
        missing.append("tracking_status.last_update_at")
    if tracking.delivery_eta is None and (tracking.status or "").lower() != "delivered":
        missing.append("tracking_status.delivery_eta")
    if (tracking.status or "").lower() == "delivered" and is_missing(
        tracking.proof_of_delivery_url
    ):
        missing.append("tracking_status.proof_of_delivery_url")
    return missing


def _category_for(all_text: str, buyer_says_not_received: bool, tracking_is_stale: bool) -> str:
    if contains_any(all_text, DAMAGED_TERMS):
        return "damaged_item"
    if contains_any(all_text, NOT_AS_DESCRIBED_TERMS):
        return "item_not_as_described"
    if buyer_says_not_received or tracking_is_stale:
        return "delivery_not_received"
    if contains_any(all_text, ["refund", "chargeback", "money back"]):
        return "refund_request"
    return "general_order_dispute"


def _risk_level(
    payload: DisputePayload,
    missing_fields: list[str],
    messages_conflict: bool,
    tracking_is_stale: bool,
    buyer_says_not_received: bool,
    delivered_by_tracking: bool,
) -> str:
    score = 0.2
    if payload.order_value and payload.order_value >= 250:
        score += 0.15
    if payload.order_value and payload.order_value >= 600:
        score += 0.1
    if payload.buyer_refund_count_90d and payload.buyer_refund_count_90d >= 3:
        score += 0.13
    if payload.seller_rating is not None and payload.seller_rating < 4.3:
        score += 0.15
    if payload.seller_open_disputes and payload.seller_open_disputes >= 3:
        score += 0.12
    if any(field.startswith("tracking_status") for field in missing_fields):
        score += 0.12
    if tracking_is_stale:
        score += 0.18
    if messages_conflict:
        score += 0.18
    if buyer_says_not_received and delivered_by_tracking:
        score += 0.1

    if score >= 0.72:
        return "high"
    if score >= 0.42:
        return "medium"
    return "low"


def _summary(payload: DisputePayload, category: str, tracking_is_stale: bool) -> str:
    order_id = payload.order_id or "unknown order"
    buyer_note = _clip(payload.buyer_message)
    seller_note = _clip(payload.seller_message)
    tracking = payload.tracking_status
    tracking_phrase = "no tracking record provided"
    if tracking:
        tracking_phrase = f"tracking is {tracking.status or 'unknown'}"
        if tracking_is_stale:
            tracking_phrase += " and has not updated for at least 5 days"
    return (
        f"{order_id} ({money(payload.order_value)}) is categorized as {category}. "
        f"Buyer says: {buyer_note}. Seller says: {seller_note}. {tracking_phrase}."
    )


def _next_action(
    risk_level: str,
    category: str,
    review_fields: list[str],
    tracking_is_stale: bool,
    messages_conflict: bool,
) -> str:
    if risk_level == "high":
        return (
            "Queue for ops review before any customer-facing action. Ask for the "
            "missing proof, compare the carrier record with both messages, and only "
            "then decide whether to refund, replace, or deny."
        )
    if messages_conflict:
        return (
            "Ask the seller for shipment evidence and ask the buyer for delivery "
            "address confirmation; a human should reconcile the conflicting accounts."
        )
    if tracking_is_stale:
        return (
            "Ask the seller for a carrier scan update and give the buyer a clear "
            "review window while ops checks whether the package is lost."
        )
    if category in {"damaged_item", "item_not_as_described"}:
        return "Request buyer photos and seller response, then send to an ops reviewer."
    if review_fields:
        return "Collect the missing fields before making a refund recommendation."
    return "Send both draft messages for human approval and monitor for new evidence."


def _buyer_draft(payload: DisputePayload, category: str) -> str:
    order_id = payload.order_id or "your order"
    if category == "delivery_not_received":
        return (
            f"Thanks for flagging this. We are reviewing {order_id} against the "
            "carrier record and the seller's shipment details. Please confirm your "
            "delivery address and share any delivery notice or photo you received."
        )
    if category in {"damaged_item", "item_not_as_described"}:
        return (
            f"Thanks for the details on {order_id}. Please upload clear photos and "
            "keep the item and packaging available while our ops team reviews the case."
        )
    return (
        f"Thanks for contacting us about {order_id}. We are gathering the order, "
        "seller, and tracking details so a reviewer can make the right call."
    )


def _seller_draft(payload: DisputePayload, category: str) -> str:
    order_id = payload.order_id or "this order"
    if category == "delivery_not_received":
        return (
            f"The buyer opened a delivery dispute for {order_id}. Please send the "
            "carrier receipt, tracking proof, delivery photo if available, and any "
            "message history that helps verify fulfillment."
        )
    if category in {"damaged_item", "item_not_as_described"}:
        return (
            f"The buyer reported an item issue for {order_id}. Please reply with the "
            "listing condition details, packing notes, and any photos taken before shipping."
        )
    return (
        f"We are reviewing a dispute on {order_id}. Please provide any order, shipment, "
        "or customer-message context that should be considered by ops."
    )


def _clip(value: str | None, limit: int = 120) -> str:
    if is_missing(value):
        return "no message provided"
    compact = " ".join(str(value).split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."
