from __future__ import annotations

from datetime import datetime

from agents.shared import (
    age_days,
    days_since,
    generate_structured_recommendation,
    is_missing,
    money,
    utc_now,
)
from models import (
    MarketplaceDispute,
    MarketplaceListing,
    MarketplaceOrder,
    MarketplacePayout,
    MarketplaceSeller,
    OperatorBatchPayload,
    OperatorDigestResponse,
    OperatorIssue,
)


SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1}
CLOSED_TRACKING_STATUSES = {"delivered", "cancelled", "refunded", "returned"}
CLOSED_DISPUTE_STATUSES = {"closed", "resolved", "refunded", "denied"}


def generate_ops_digest(payload: OperatorBatchPayload) -> OperatorDigestResponse:
    run_at = payload.run_at or utc_now()
    issues: list[OperatorIssue] = []
    ignored: list[str] = []

    issues.extend(_stale_tracking_issues(payload.orders, run_at, ignored))
    issues.extend(_unresolved_dispute_issues(payload.disputes, run_at, ignored))
    issues.extend(_risky_seller_issues(payload.sellers, ignored))
    issues.extend(_listing_data_issues(payload.listings, ignored))
    issues.extend(_payout_anomaly_issues(payload.payouts, run_at, ignored))

    sorted_issues = sorted(
        issues,
        key=lambda issue: (SEVERITY_RANK.get(issue.severity, 0), len(issue.evidence)),
        reverse=True,
    )
    top_issues = sorted_issues[:10]
    highest_priority_item = top_issues[0] if top_issues else None

    recommendation_context = generate_structured_recommendation(
        {
            "issue_count": len(top_issues),
            "highest_priority_type": highest_priority_item.issue_type
            if highest_priority_item
            else None,
        }
    )

    return OperatorDigestResponse(
        digest_title=_digest_title(run_at, recommendation_context["issue_count"]),
        top_issues=top_issues,
        recommended_actions=[
            issue.recommended_action for issue in top_issues[:5]
        ]
        or ["No action recommended from this batch."],
        highest_priority_item=highest_priority_item,
        ignored_noisy_items=list(dict.fromkeys(ignored))[:10],
        trust_notes=_trust_notes(top_issues),
    )


def _stale_tracking_issues(
    orders: list[MarketplaceOrder], run_at: datetime, ignored: list[str]
) -> list[OperatorIssue]:
    issues = []
    for order in orders:
        order_id = order.order_id or "unknown_order"
        tracking = order.tracking_status
        status = (tracking.status or "").lower() if tracking else ""
        if status in CLOSED_TRACKING_STATUSES:
            ignored.append(f"{order_id}: tracking is already {status}.")
            continue

        last_update_days = days_since(tracking.last_update_at, run_at) if tracking else None
        order_age_days = days_since(order.created_at, run_at)
        promised_ship_age_days = days_since(order.promised_ship_by, run_at)
        missing_eta = bool(tracking and tracking.delivery_eta is None)
        stale = bool(last_update_days is not None and last_update_days >= 5)
        no_tracking_after_ship_by = bool(
            tracking is None and promised_ship_age_days is not None and promised_ship_age_days >= 1
        )

        if not (stale or missing_eta or no_tracking_after_ship_by):
            if last_update_days is not None and last_update_days <= 2:
                ignored.append(f"{order_id}: tracking updated within the last 2 days.")
            continue

        severity = "high" if (order.order_value or 0) >= 250 or stale else "medium"
        if order.dispute_status and order.dispute_status.lower() not in CLOSED_DISPUTE_STATUSES:
            severity = "high"

        evidence = []
        if stale:
            evidence.append(f"carrier scan is {last_update_days:.1f} days old")
        if missing_eta:
            evidence.append("delivery ETA is missing")
        if no_tracking_after_ship_by:
            evidence.append("ship-by date passed with no tracking record")
        if order.dispute_status:
            evidence.append(f"dispute status is {order.dispute_status}")
        if order.order_value is not None:
            evidence.append(f"order value is {money(order.order_value)}")

        issues.append(
            OperatorIssue(
                issue_type="stale_tracking",
                severity=severity,
                summary=f"{order_id} needs fulfillment review before buyer trust erodes.",
                affected_ids=_ids(order.order_id, order.seller_id, order.buyer_id),
                evidence=evidence,
                recommended_action=(
                    f"Have ops ask seller {order.seller_id or 'unknown seller'} for a "
                    f"carrier update on {order_id}; do not refund without review."
                ),
            )
        )
    return issues


def _unresolved_dispute_issues(
    disputes: list[MarketplaceDispute], run_at: datetime, ignored: list[str]
) -> list[OperatorIssue]:
    issues = []
    for dispute in disputes:
        status = (dispute.status or "").lower()
        dispute_id = dispute.dispute_id or "unknown_dispute"
        if status in CLOSED_DISPUTE_STATUSES:
            ignored.append(f"{dispute_id}: dispute is already {status}.")
            continue

        dispute_age = age_days(dispute.opened_at, dispute.age_days, run_at)
        if dispute_age is None or dispute_age < 2:
            ignored.append(f"{dispute_id}: dispute is too new for escalation.")
            continue

        severity = "high" if dispute_age >= 4 or (dispute.order_value or 0) >= 250 else "medium"
        issues.append(
            OperatorIssue(
                issue_type="unresolved_dispute",
                severity=severity,
                summary=f"{dispute_id} has been open for {dispute_age:.1f} days.",
                affected_ids=_ids(dispute.dispute_id, dispute.order_id, dispute.seller_id),
                evidence=[
                    f"status is {dispute.status or 'unknown'}",
                    f"category is {dispute.category or 'unknown'}",
                    f"order value is {money(dispute.order_value)}",
                ],
                recommended_action=(
                    f"Assign {dispute_id} to a human reviewer and collect any missing "
                    "buyer, seller, or carrier evidence before deciding the outcome."
                ),
            )
        )
    return issues


def _risky_seller_issues(
    sellers: list[MarketplaceSeller], ignored: list[str]
) -> list[OperatorIssue]:
    issues = []
    for seller in sellers:
        seller_id = seller.seller_id or "unknown_seller"
        open_disputes = seller.open_disputes or 0
        rating = seller.rating
        if open_disputes < 3 and not seller.payout_hold_reason:
            ignored.append(f"{seller_id}: seller risk below alert threshold.")
            continue

        high_rating_with_disputes = rating is not None and rating >= 4.7 and open_disputes >= 3
        low_rating_risk = rating is not None and rating < 4.3 and open_disputes >= 2
        if not (high_rating_with_disputes or low_rating_risk or seller.payout_hold_reason):
            ignored.append(f"{seller_id}: dispute count needs monitoring but not escalation.")
            continue

        severity = "high" if open_disputes >= 5 or seller.payout_hold_reason else "medium"
        evidence = [
            f"rating is {rating if rating is not None else 'unknown'}",
            f"open disputes: {open_disputes}",
            f"orders in 30d: {seller.orders_30d if seller.orders_30d is not None else 'unknown'}",
        ]
        if seller.payout_hold_reason:
            evidence.append(f"payout hold reason: {seller.payout_hold_reason}")

        issues.append(
            OperatorIssue(
                issue_type="risky_seller",
                severity=severity,
                summary=f"{seller.display_name or seller_id} has seller risk signals worth review.",
                affected_ids=_ids(seller.seller_id),
                evidence=evidence,
                recommended_action=(
                    f"Review recent disputes for {seller_id} and decide whether to message "
                    "the seller, hold payouts, or leave them alone."
                ),
            )
        )
    return issues


def _listing_data_issues(
    listings: list[MarketplaceListing], ignored: list[str]
) -> list[OperatorIssue]:
    issues = []
    for listing in listings:
        listing_id = listing.listing_id or "unknown_listing"
        if (listing.status or "").lower() not in {"active", "published"}:
            ignored.append(f"{listing_id}: listing is not live.")
            continue

        missing = []
        if is_missing(listing.title):
            missing.append("title")
        if is_missing(listing.description):
            missing.append("description")
        if is_missing(listing.category):
            missing.append("category")
        if listing.image_count is None or listing.image_count == 0:
            missing.append("images")
        if is_missing(listing.shipping_profile_id):
            missing.append("shipping_profile_id")

        if not missing:
            ignored.append(f"{listing_id}: listing data is complete.")
            continue

        severity = "medium" if len(missing) >= 2 else "low"
        issues.append(
            OperatorIssue(
                issue_type="missing_listing_data",
                severity=severity,
                summary=f"{listing_id} is live with incomplete buyer-facing data.",
                affected_ids=_ids(listing.listing_id, listing.seller_id),
                evidence=[f"missing fields: {', '.join(missing)}"],
                recommended_action=(
                    f"Ask seller {listing.seller_id or 'unknown seller'} to complete "
                    f"{listing_id} before sending more buyer traffic to it."
                ),
            )
        )
    return issues


def _payout_anomaly_issues(
    payouts: list[MarketplacePayout], run_at: datetime, ignored: list[str]
) -> list[OperatorIssue]:
    issues = []
    for payout in payouts:
        payout_id = payout.payout_id or "unknown_payout"
        mismatch = None
        if payout.expected_amount is not None and payout.actual_amount is not None:
            mismatch = round(payout.expected_amount - payout.actual_amount, 2)

        overdue_days = days_since(payout.scheduled_for, run_at)
        is_overdue = bool(
            overdue_days is not None
            and overdue_days >= 1
            and (payout.status or "").lower() in {"pending", "scheduled", "failed"}
        )
        has_mismatch = bool(mismatch is not None and abs(mismatch) >= 1.0)

        if not has_mismatch and not is_overdue:
            if mismatch is not None and abs(mismatch) < 1.0:
                ignored.append(f"{payout_id}: payout mismatch is under $1.00.")
            else:
                ignored.append(f"{payout_id}: payout has no material anomaly.")
            continue

        severity = "high" if is_overdue or abs(mismatch or 0) >= 25 else "medium"
        evidence = [
            f"expected {money(payout.expected_amount)}",
            f"actual {money(payout.actual_amount)}",
            f"status is {payout.status or 'unknown'}",
        ]
        if has_mismatch:
            evidence.append(f"mismatch is {money(abs(mismatch or 0))}")
        if is_overdue:
            evidence.append(f"scheduled payout is {overdue_days:.1f} days old")

        issues.append(
            OperatorIssue(
                issue_type="payout_anomaly",
                severity=severity,
                summary=f"{payout_id} needs finance/ops review before seller messaging.",
                affected_ids=_ids(payout.payout_id, payout.seller_id),
                evidence=evidence,
                recommended_action=(
                    f"Have ops compare {payout_id} against the marketplace ledger and "
                    "draft a seller explanation only after the mismatch is confirmed."
                ),
            )
        )
    return issues


def _digest_title(run_at: datetime, issue_count: int) -> str:
    date_text = run_at.date().isoformat()
    if issue_count == 0:
        return f"Lighthouse morning ops digest for {date_text}: no actionable alerts"
    return f"Lighthouse morning ops digest for {date_text}: {issue_count} actionable alerts"


def _trust_notes(top_issues: list[OperatorIssue]) -> list[str]:
    if not top_issues:
        return [
            "No alerts were generated because the batch did not cross the deterministic thresholds.",
            "The operator does not send messages, hold payouts, or issue refunds.",
        ]
    issue_types = ", ".join(sorted({issue.issue_type for issue in top_issues}))
    return [
        f"Alerts are grounded in order, seller, listing, payout, and dispute fields: {issue_types}.",
        "Every alert includes concrete IDs and evidence so a 3-person ops team can verify it quickly.",
        "Low-signal noise is suppressed when records are closed, recently updated, draft-only, or below payout thresholds.",
        "The operator recommends human review only; it does not call Stripe, Slack, Zendesk, or marketplace systems.",
    ]


def _ids(*values: str | None) -> list[str]:
    return [value for value in values if value]
