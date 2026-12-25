"""Platform-agnostic domain models shared by every adapter.

All platform adapters must translate their raw payloads into these models.
Nothing above the adapter layer is allowed to know about platform-specific
field names such as ASIN or product_id.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

Market = Literal["US", "UK", "DE", "JP"]
Currency = Literal["CNY", "USD", "EUR"]
Channel = Literal["amazon", "tiktok_shop", "shopify"]
Locale = Literal["en-US", "en-GB", "de-DE", "ja-JP"]


class _DomainModel(BaseModel):
    """Shared constraints for every domain model."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_id: str


class Product(_DomainModel):
    sku: str
    title: str
    category: str
    cost: Decimal
    currency: Currency = "CNY"
    weight_g: int = Field(gt=0)
    market: Market = "US"
    status: Literal["draft", "active", "archived"] = "draft"


class Listing(_DomainModel):
    listing_id: str
    sku: str
    channel: Channel
    locale: Locale
    title: str
    bullets: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    price: Decimal
    currency: Currency = "USD"
    version: int = Field(ge=1, default=1)


class Order(_DomainModel):
    order_id: str
    sku: str
    quantity: int = Field(gt=0)
    unit_price: Decimal
    currency: Currency
    market: Market
    ordered_at: AwareDatetime
    status: Literal["pending", "paid", "shipped", "refunded"]


class Inventory(_DomainModel):
    sku: str
    warehouse: str
    on_hand: int = Field(ge=0)
    inbound: int = Field(ge=0)
    sales_7d: int = Field(ge=0)


class Review(_DomainModel):
    review_id: str
    sku: str
    locale: Locale
    rating: int = Field(ge=1, le=5)
    content: str
    pain_tags: list[str] = Field(default_factory=list)
    created_at: AwareDatetime


class AdMetric(_DomainModel):
    sku: str
    campaign_id: str
    dt: date
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    spend: Decimal = Field(ge=0)
    orders: int = Field(ge=0)
    currency: Currency


class Ticket(_DomainModel):
    ticket_id: str
    locale: Locale
    intent: Literal["logistics", "return", "product", "payment", "other"]
    content: str
    resolution: str | None = None
    handled_by: Literal["agent", "human"] = "human"


__all__ = [
    "AdMetric",
    "Channel",
    "Currency",
    "Inventory",
    "Listing",
    "Locale",
    "Market",
    "Order",
    "Product",
    "Review",
    "Ticket",
]
