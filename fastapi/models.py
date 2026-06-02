from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TrackingStatus(BaseModel):
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    status: Optional[str] = None
    last_update_at: Optional[datetime] = None
    delivery_eta: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    proof_of_delivery_url: Optional[str] = None


class DisputePayload(BaseModel):
    dispute_id: Optional[str] = None
    order_id: Optional[str] = None
    buyer_id: Optional[str] = None
    seller_id: Optional[str] = None
    order_value: Optional[float] = Field(default=None, ge=0)
    buyer_message: Optional[str] = None
    seller_message: Optional[str] = None
    tracking_status: Optional[TrackingStatus] = None
    buyer_refund_count_90d: Optional[int] = Field(default=None, ge=0)
    buyer_orders_90d: Optional[int] = Field(default=None, ge=0)
    seller_rating: Optional[float] = Field(default=None, ge=0, le=5)
    seller_open_disputes: Optional[int] = Field(default=None, ge=0)
    submitted_at: Optional[datetime] = None


class DisputeAnalysisResponse(BaseModel):
    dispute_category: str
    short_summary: str
    risk_level: str
    recommended_next_action: str
    buyer_draft_message: str
    seller_draft_message: str
    confidence_score: float
    fields_needing_human_review: list[str]


class SupportTicketPayload(BaseModel):
    ticket_id: Optional[str] = None
    customer_id: Optional[str] = None
    customer_role: Optional[str] = None
    subject: Optional[str] = None
    message: Optional[str] = None
    channel: Optional[str] = None
    created_at: Optional[datetime] = None
    order_id: Optional[str] = None
    buyer_id: Optional[str] = None
    seller_id: Optional[str] = None
    order_value: Optional[float] = Field(default=None, ge=0)
    tracking_status: Optional[TrackingStatus] = None
    refund_status: Optional[str] = None
    payout_id: Optional[str] = None
    payout_expected_amount: Optional[float] = Field(default=None, ge=0)
    payout_received_amount: Optional[float] = Field(default=None, ge=0)
    payout_scheduled_for: Optional[datetime] = None
    account_status: Optional[str] = None
    listing_id: Optional[str] = None
    listing_title: Optional[str] = None
    listing_status: Optional[str] = None
    listing_image_count: Optional[int] = Field(default=None, ge=0)
    listing_has_shipping_profile: Optional[bool] = None


class SupportTriageResponse(BaseModel):
    ticket_category: str
    priority: str
    internal_summary: str
    drafted_support_reply: str
    required_source_fields: list[str]
    missing_information: list[str]
    confidence_score: float
    human_approval_required: bool


class MarketplaceOrder(BaseModel):
    order_id: Optional[str] = None
    buyer_id: Optional[str] = None
    seller_id: Optional[str] = None
    order_value: Optional[float] = Field(default=None, ge=0)
    created_at: Optional[datetime] = None
    promised_ship_by: Optional[datetime] = None
    tracking_status: Optional[TrackingStatus] = None
    dispute_status: Optional[str] = None
    buyer_message: Optional[str] = None


class MarketplaceSeller(BaseModel):
    seller_id: Optional[str] = None
    display_name: Optional[str] = None
    rating: Optional[float] = Field(default=None, ge=0, le=5)
    open_disputes: Optional[int] = Field(default=None, ge=0)
    orders_30d: Optional[int] = Field(default=None, ge=0)
    payout_hold_reason: Optional[str] = None


class MarketplaceListing(BaseModel):
    listing_id: Optional[str] = None
    seller_id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = Field(default=None, ge=0)
    image_count: Optional[int] = Field(default=None, ge=0)
    shipping_profile_id: Optional[str] = None
    status: Optional[str] = None


class MarketplacePayout(BaseModel):
    payout_id: Optional[str] = None
    seller_id: Optional[str] = None
    expected_amount: Optional[float] = Field(default=None, ge=0)
    actual_amount: Optional[float] = Field(default=None, ge=0)
    scheduled_for: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    status: Optional[str] = None


class MarketplaceDispute(BaseModel):
    dispute_id: Optional[str] = None
    order_id: Optional[str] = None
    seller_id: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    opened_at: Optional[datetime] = None
    age_days: Optional[int] = Field(default=None, ge=0)
    order_value: Optional[float] = Field(default=None, ge=0)


class OperatorBatchPayload(BaseModel):
    run_at: Optional[datetime] = None
    orders: list[MarketplaceOrder] = Field(default_factory=list)
    sellers: list[MarketplaceSeller] = Field(default_factory=list)
    listings: list[MarketplaceListing] = Field(default_factory=list)
    payouts: list[MarketplacePayout] = Field(default_factory=list)
    disputes: list[MarketplaceDispute] = Field(default_factory=list)


class OperatorIssue(BaseModel):
    issue_type: str
    severity: str
    summary: str
    affected_ids: list[str]
    evidence: list[str]
    recommended_action: str
    requires_human_review: bool = True


class OperatorDigestResponse(BaseModel):
    digest_title: str
    top_issues: list[OperatorIssue]
    recommended_actions: list[str]
    highest_priority_item: Optional[OperatorIssue]
    ignored_noisy_items: list[str]
    trust_notes: list[str]
