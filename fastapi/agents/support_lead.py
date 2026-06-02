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
from models import SupportTicketPayload, SupportTriageResponse


PAYOUT_TERMS = ["payout", "pay out", "paid out", "deposit", "bank", "payot", "paout"]
LATE_DELIVERY_TERMS = [
    "late",
    "where is",
    "tracking",
    "delivery",
    "delivry",
    "not arrived",
    "not recived",
]
REFUND_TERMS = ["refund", "refnd", "money back", "chargeback", "credited"]
ACCOUNT_TERMS = ["account", "login", "logn", "locked", "suspended", "verify", "password"]
LISTING_TERMS = ["listing", "photo", "image", "description", "category", "publish"]


REQUIRED_FIELDS = {
    "payout_question": [
        "customer_id",
        "customer_role",
        "payout_id",
        "payout_expected_amount",
        "payout_received_amount",
        "payout_scheduled_for",
    ],
    "late_delivery": [
        "customer_id",
        "order_id",
        "tracking_status.status",
        "tracking_status.last_update_at",
        "tracking_status.delivery_eta",
    ],
    "refund_status": ["customer_id", "order_id", "refund_status", "order_value"],
    "account_issue": ["customer_id", "customer_role", "account_status"],
    "listing_problem": [
        "customer_id",
        "listing_id",
        "listing_title",
        "listing_status",
        "listing_image_count",
        "listing_has_shipping_profile",
    ],
    "general_support": ["customer_id", "message"],
}


def triage_support_ticket(payload: SupportTicketPayload) -> SupportTriageResponse:
    category = _category_for(payload)
    required_fields = REQUIRED_FIELDS[category]
    missing_information = [
        field for field in required_fields if _field_is_missing(payload, field)
    ]
    payout_mismatch = _payout_mismatch(payload)
    tracking_stale = _tracking_stale(payload)
    priority = _priority_for(payload, category, payout_mismatch, tracking_stale)
    human_required = bool(missing_information) or priority in {"urgent", "high"}
    if category in {"account_issue", "payout_question"}:
        human_required = True

    recommendation_context = generate_structured_recommendation(
        {
            "category": category,
            "priority": priority,
            "missing_information": missing_information,
            "payout_mismatch": payout_mismatch,
            "tracking_stale": tracking_stale,
        }
    )

    return SupportTriageResponse(
        ticket_category=recommendation_context["category"],
        priority=recommendation_context["priority"],
        internal_summary=_internal_summary(payload, category, payout_mismatch, tracking_stale),
        drafted_support_reply=_support_reply(payload, category, missing_information),
        required_source_fields=required_fields,
        missing_information=missing_information,
        confidence_score=confidence_score(
            0.86,
            len(missing_information),
            conflict_penalty=0.08 if payout_mismatch else 0.0,
        ),
        human_approval_required=human_required,
    )


def _category_for(payload: SupportTicketPayload) -> str:
    text = normalize_text(payload.subject, payload.message)
    if contains_any(text, PAYOUT_TERMS):
        return "payout_question"
    if contains_any(text, LATE_DELIVERY_TERMS):
        return "late_delivery"
    if contains_any(text, REFUND_TERMS):
        return "refund_status"
    if contains_any(text, ACCOUNT_TERMS):
        return "account_issue"
    if contains_any(text, LISTING_TERMS):
        return "listing_problem"
    return "general_support"


def _field_is_missing(payload: SupportTicketPayload, field_path: str) -> bool:
    value = payload
    for part in field_path.split("."):
        value = getattr(value, part, None)
        if value is None:
            return True
    return is_missing(value)


def _payout_mismatch(payload: SupportTicketPayload) -> bool:
    if payload.payout_expected_amount is None or payload.payout_received_amount is None:
        return False
    return abs(payload.payout_expected_amount - payload.payout_received_amount) >= 1.0


def _tracking_stale(payload: SupportTicketPayload) -> bool:
    tracking = payload.tracking_status
    if tracking is None or tracking.last_update_at is None:
        return False
    status = (tracking.status or "").lower()
    return status not in {"delivered", "cancelled", "refunded"} and (
        days_since(tracking.last_update_at) or 0
    ) >= 5


def _priority_for(
    payload: SupportTicketPayload,
    category: str,
    payout_mismatch: bool,
    tracking_stale: bool,
) -> str:
    text = normalize_text(payload.subject, payload.message, payload.account_status)
    if category == "account_issue" and contains_any(text, ["locked", "suspended", "verify"]):
        return "urgent"
    if category == "payout_question" and payout_mismatch:
        return "high"
    if category == "late_delivery" and (tracking_stale or (payload.order_value or 0) >= 250):
        return "high"
    if category in {"payout_question", "refund_status", "listing_problem"}:
        return "normal"
    return "low"


def _internal_summary(
    payload: SupportTicketPayload,
    category: str,
    payout_mismatch: bool,
    tracking_stale: bool,
) -> str:
    ticket_id = payload.ticket_id or "unknown ticket"
    role = payload.customer_role or "unknown role"
    details = [f"{ticket_id} from {role} categorized as {category}"]
    if payload.order_id:
        details.append(f"order {payload.order_id} is {money(payload.order_value)}")
    if payload.payout_id:
        details.append(f"payout {payload.payout_id} is in question")
    if payout_mismatch:
        details.append(
            f"expected {money(payload.payout_expected_amount)} but saw {money(payload.payout_received_amount)}"
        )
    if tracking_stale:
        details.append("tracking has been stale for at least 5 days")
    return "; ".join(details) + "."


def _support_reply(
    payload: SupportTicketPayload,
    category: str,
    missing_information: list[str],
) -> str:
    greeting = "Thanks for reaching out."
    if category == "payout_question":
        body = (
            "I am checking the payout record, scheduled date, and expected amount so "
            "our team can explain the difference clearly."
        )
    elif category == "late_delivery":
        body = (
            "I am reviewing the tracking history and seller fulfillment details. "
            "If anything is missing, we will ask the seller for a carrier update."
        )
    elif category == "refund_status":
        body = (
            "I am checking the refund status against the order record so we can give "
            "you an accurate timeline."
        )
    elif category == "account_issue":
        body = (
            "I am routing this for account review. For security, our team may need "
            "to verify account ownership before making changes."
        )
    elif category == "listing_problem":
        body = (
            "I am reviewing the listing fields, images, category, and shipping setup "
            "so we can identify what is blocking the listing."
        )
    else:
        body = "I am gathering the relevant marketplace records for a support reviewer."

    if missing_information:
        missing = ", ".join(missing_information)
        return f"{greeting} {body} We still need: {missing}."
    return f"{greeting} {body} A teammate will review this before any response is sent."
