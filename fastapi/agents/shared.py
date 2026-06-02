from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional


def normalize_text(*parts: Optional[str]) -> str:
    return " ".join(part for part in parts if part).lower()


def contains_any(text: str, terms: list[str]) -> bool:
    return any(term in text for term in terms)


def is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    return False


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def to_aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def days_since(value: Optional[datetime], now: Optional[datetime] = None) -> Optional[float]:
    if value is None:
        return None
    reference = to_aware(now) if now else utc_now()
    return (reference - to_aware(value)).total_seconds() / 86400


def age_days(
    opened_at: Optional[datetime],
    explicit_age_days: Optional[int],
    now: Optional[datetime] = None,
) -> Optional[float]:
    if explicit_age_days is not None:
        return float(explicit_age_days)
    return days_since(opened_at, now)


def money(value: Optional[float]) -> str:
    if value is None:
        return "unknown value"
    return f"${value:,.2f}"


def confidence_score(base: float, missing_count: int, conflict_penalty: float = 0.0) -> float:
    return round(clamp(base - (missing_count * 0.07) - conflict_penalty, 0.35, 0.95), 2)


def generate_structured_recommendation(context: dict[str, Any]) -> dict[str, Any]:
    # Future LLM call sits here. Week 1 keeps this deterministic so the demo
    # needs no API key and every recommendation can be traced to explicit rules.
    return context
