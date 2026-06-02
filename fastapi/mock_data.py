from __future__ import annotations

from datetime import datetime, timezone

from models import (
    DisputePayload,
    MarketplaceDispute,
    MarketplaceListing,
    MarketplaceOrder,
    MarketplacePayout,
    MarketplaceSeller,
    OperatorBatchPayload,
    SupportTicketPayload,
    TrackingStatus,
)


def mock_dispute_payload() -> DisputePayload:
    return DisputePayload(
        dispute_id="DSP-9007",
        order_id="ORD-48192",
        buyer_id="BUY-1442",
        seller_id="SEL-220",
        order_value=742.0,
        buyer_message=(
            "I still havent got this camera kit. Tracking says label made but no "
            "package. This is the 2nd week and I need my money back."
        ),
        seller_message=(
            "Order was shippd same day. Buyer keeps saying items dont arrive. "
            "We dropped it at carrier counter."
        ),
        tracking_status=TrackingStatus(
            carrier="UPS",
            tracking_number="1Z999-MOCK-48192",
            status="in_transit",
            last_update_at=datetime(2026, 5, 23, 15, 45, tzinfo=timezone.utc),
            delivery_eta=None,
            proof_of_delivery_url=None,
        ),
        buyer_refund_count_90d=4,
        buyer_orders_90d=9,
        seller_rating=4.82,
        seller_open_disputes=5,
        submitted_at=datetime(2026, 6, 1, 9, 10, tzinfo=timezone.utc),
    )


def mock_support_ticket_payload() -> SupportTicketPayload:
    return SupportTicketPayload(
        ticket_id="TCK-31877",
        customer_id="SEL-220",
        customer_role="seller",
        subject="Payot is wrong again",
        message=(
            "My payout for the camera kit batch is short and support never told me why. "
            "Can someone check the depsoit?"
        ),
        channel="email",
        created_at=datetime(2026, 6, 1, 8, 40, tzinfo=timezone.utc),
        payout_id="PO-7718",
        payout_expected_amount=1280.5,
        payout_received_amount=None,
        payout_scheduled_for=datetime(2026, 5, 31, 12, 0, tzinfo=timezone.utc),
        account_status="active",
    )


def mock_operator_batch_payload() -> OperatorBatchPayload:
    return OperatorBatchPayload(
        run_at=datetime(2026, 6, 1, 9, 0, tzinfo=timezone.utc),
        orders=[
            MarketplaceOrder(
                order_id="ORD-48192",
                buyer_id="BUY-1442",
                seller_id="SEL-220",
                order_value=742.0,
                created_at=datetime(2026, 5, 20, 10, 0, tzinfo=timezone.utc),
                promised_ship_by=datetime(2026, 5, 21, 17, 0, tzinfo=timezone.utc),
                tracking_status=TrackingStatus(
                    carrier="UPS",
                    tracking_number="1Z999-MOCK-48192",
                    status="in_transit",
                    last_update_at=datetime(2026, 5, 23, 15, 45, tzinfo=timezone.utc),
                    delivery_eta=None,
                ),
                dispute_status="open",
                buyer_message="not recived and no ETA",
            ),
            MarketplaceOrder(
                order_id="ORD-48193",
                buyer_id="BUY-901",
                seller_id="SEL-221",
                order_value=38.0,
                created_at=datetime(2026, 5, 30, 11, 0, tzinfo=timezone.utc),
                promised_ship_by=datetime(2026, 6, 2, 17, 0, tzinfo=timezone.utc),
                tracking_status=TrackingStatus(
                    carrier="USPS",
                    tracking_number="9400-MOCK-48193",
                    status="pre_transit",
                    last_update_at=datetime(2026, 5, 31, 13, 20, tzinfo=timezone.utc),
                    delivery_eta=datetime(2026, 6, 4, 18, 0, tzinfo=timezone.utc),
                ),
            ),
            MarketplaceOrder(
                order_id="ORD-48194",
                buyer_id="BUY-902",
                seller_id="SEL-222",
                order_value=64.0,
                created_at=datetime(2026, 5, 28, 12, 0, tzinfo=timezone.utc),
                tracking_status=TrackingStatus(
                    carrier="FedEx",
                    tracking_number="7722-MOCK-48194",
                    status="delivered",
                    last_update_at=datetime(2026, 5, 30, 16, 0, tzinfo=timezone.utc),
                    delivered_at=datetime(2026, 5, 30, 16, 0, tzinfo=timezone.utc),
                    proof_of_delivery_url="https://example.test/proof/ORD-48194",
                ),
            ),
        ],
        sellers=[
            MarketplaceSeller(
                seller_id="SEL-220",
                display_name="Northstar Camera Supply",
                rating=4.82,
                open_disputes=5,
                orders_30d=71,
                payout_hold_reason=None,
            ),
            MarketplaceSeller(
                seller_id="SEL-330",
                display_name="Everyday Home Goods",
                rating=4.91,
                open_disputes=1,
                orders_30d=29,
            ),
            MarketplaceSeller(
                seller_id="SEL-447",
                display_name="Outlet Watches",
                rating=4.1,
                open_disputes=3,
                orders_30d=18,
                payout_hold_reason="bank account mismatch",
            ),
        ],
        listings=[
            MarketplaceListing(
                listing_id="LST-7701",
                seller_id="SEL-220",
                title="Used Sony camera bundle",
                description="",
                category=None,
                price=742.0,
                image_count=0,
                shipping_profile_id=None,
                status="active",
            ),
            MarketplaceListing(
                listing_id="LST-7702",
                seller_id="SEL-330",
                title="Ceramic bowl set",
                description="Four bowls, light shelf wear.",
                category="Home",
                price=42.0,
                image_count=4,
                shipping_profile_id="SHIP-44",
                status="active",
            ),
            MarketplaceListing(
                listing_id="LST-7703",
                seller_id="SEL-447",
                title=None,
                description=None,
                category="Watches",
                price=310.0,
                image_count=1,
                shipping_profile_id="SHIP-90",
                status="draft",
            ),
        ],
        payouts=[
            MarketplacePayout(
                payout_id="PO-7718",
                seller_id="SEL-220",
                expected_amount=1280.5,
                actual_amount=1105.5,
                scheduled_for=datetime(2026, 5, 31, 12, 0, tzinfo=timezone.utc),
                status="paid",
            ),
            MarketplacePayout(
                payout_id="PO-7719",
                seller_id="SEL-330",
                expected_amount=211.25,
                actual_amount=211.0,
                scheduled_for=datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc),
                status="scheduled",
            ),
            MarketplacePayout(
                payout_id="PO-7720",
                seller_id="SEL-447",
                expected_amount=590.0,
                actual_amount=None,
                scheduled_for=datetime(2026, 5, 29, 12, 0, tzinfo=timezone.utc),
                status="pending",
            ),
        ],
        disputes=[
            MarketplaceDispute(
                dispute_id="DSP-9007",
                order_id="ORD-48192",
                seller_id="SEL-220",
                category="delivery_not_received",
                status="open",
                opened_at=datetime(2026, 5, 27, 10, 30, tzinfo=timezone.utc),
                order_value=742.0,
            ),
            MarketplaceDispute(
                dispute_id="DSP-9003",
                order_id="ORD-48170",
                seller_id="SEL-330",
                category="refund_status",
                status="resolved",
                age_days=6,
                order_value=38.0,
            ),
        ],
    )
