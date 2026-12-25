"""Model contract tests for T1.2.

These tests verify that the declarations in adapters/models.py actually hold:
extra fields are rejected, money stays Decimal, enums and bounds are enforced,
timestamps carry a timezone, and every model can round-trip.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from crosspilot.adapters.models import (
    AdMetric,
    Inventory,
    Listing,
    Order,
    Product,
    Review,
    Ticket,
)

AWARE_DT = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
NAIVE_DT = datetime(2026, 1, 1, 12, 0)


def _product_payload(**overrides: Any) -> dict[str, Any]:
    """A valid baseline payload; each test overrides only what it cares about."""
    data: dict[str, Any] = {
        "sku": "SKU-1",
        "title": "Desk Lamp",
        "category": "Lighting",
        "cost": Decimal("19.99"),
        "weight_g": 800,
        "source_id": "csv:row:1",
    }
    data.update(overrides)
    return data


def _product(**overrides: Any) -> Product:
    return Product(**_product_payload(**overrides))


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (Product, _product_payload()),
        (
            Listing,
            {
                "listing_id": "L-1",
                "sku": "SKU-1",
                "channel": "amazon",
                "locale": "en-US",
                "title": "Desk Lamp",
                "price": Decimal("29.99"),
                "source_id": "csv:row:2",
            },
        ),
        (
            Order,
            {
                "order_id": "O-1",
                "sku": "SKU-1",
                "quantity": 2,
                "unit_price": Decimal("29.99"),
                "currency": "USD",
                "market": "US",
                "ordered_at": AWARE_DT,
                "status": "paid",
                "source_id": "csv:row:3",
            },
        ),
        (
            Inventory,
            {
                "sku": "SKU-1",
                "warehouse": "US-WEST",
                "on_hand": 120,
                "inbound": 50,
                "sales_7d": 30,
                "source_id": "csv:row:4",
            },
        ),
        (
            Review,
            {
                "review_id": "R-1",
                "sku": "SKU-1",
                "locale": "en-US",
                "rating": 2,
                "content": "Too dim",
                "created_at": AWARE_DT,
                "source_id": "csv:row:5",
            },
        ),
        (
            AdMetric,
            {
                "sku": "SKU-1",
                "campaign_id": "C-1",
                "dt": "2026-01-01",
                "impressions": 1000,
                "clicks": 40,
                "spend": Decimal("12.50"),
                "orders": 3,
                "currency": "USD",
                "source_id": "csv:row:6",
            },
        ),
        (
            Ticket,
            {
                "ticket_id": "T-1",
                "locale": "en-US",
                "intent": "logistics",
                "content": "Where is my order?",
                "source_id": "csv:row:7",
            },
        ),
    ],
)
def test_roundtrip(model: type[BaseModel], payload: dict[str, Any]) -> None:
    instance = model(**payload)
    dumped = instance.model_dump()
    assert dumped["source_id"] == payload["source_id"]
    assert model(**dumped) == instance


def test_money_stays_decimal() -> None:
    p = _product(cost=Decimal("0.1"))
    assert p.cost + Decimal("0.2") == Decimal("0.3")
    assert isinstance(p.model_dump()["cost"], Decimal)


def test_source_id_required() -> None:
    with pytest.raises(ValidationError) as exc:
        _product(source_id=None)
    payload = _product_payload()
    del payload["source_id"]
    with pytest.raises(ValidationError) as exc2:
        Product(**payload)
    assert exc.value.errors()[0]["type"] == "string_type"
    assert exc2.value.errors()[0]["type"] == "missing"


def test_extra_field_forbidden() -> None:
    with pytest.raises(ValidationError) as exc:
        _product(asin="B0XXXX")
    assert exc.value.errors()[0]["type"] == "extra_forbidden"


@pytest.mark.parametrize(
    ("model", "payload", "error_type"),
    [
        (Product, _product_payload(market="USA"), "literal_error"),
        (
            Listing,
            {
                "listing_id": "L-1",
                "sku": "SKU-1",
                "channel": "amazonn",
                "locale": "en-US",
                "title": "T",
                "price": Decimal("9"),
                "source_id": "x",
            },
            "literal_error",
        ),
        (
            Ticket,
            {
                "ticket_id": "T",
                "locale": "en-US",
                "intent": "refund",
                "content": "c",
                "source_id": "x",
            },
            "literal_error",
        ),
        (Product, _product_payload(weight_g=0), "greater_than"),
        (
            Inventory,
            {
                "sku": "S",
                "warehouse": "W",
                "on_hand": -1,
                "inbound": 0,
                "sales_7d": 0,
                "source_id": "x",
            },
            "greater_than_equal",
        ),
        (
            Review,
            {
                "review_id": "R",
                "sku": "S",
                "locale": "en-US",
                "rating": 6,
                "content": "c",
                "created_at": AWARE_DT,
                "source_id": "x",
            },
            "less_than_equal",
        ),
    ],
)
def test_invalid_values_are_rejected(
    model: type[BaseModel], payload: dict[str, Any], error_type: str
) -> None:
    with pytest.raises(ValidationError) as exc:
        model(**payload)
    assert exc.value.errors()[0]["type"] == error_type


def test_naive_datetime_rejected() -> None:
    payload = {
        "order_id": "O-1",
        "sku": "SKU-1",
        "quantity": 1,
        "unit_price": Decimal("9.99"),
        "currency": "USD",
        "market": "US",
        "ordered_at": NAIVE_DT,
        "status": "paid",
        "source_id": "csv:row:3",
    }
    with pytest.raises(ValidationError) as exc:
        Order(**payload)
    assert exc.value.errors()[0]["type"] == "timezone_aware"


def test_list_default_is_not_shared() -> None:
    base = {
        "listing_id": "L-1",
        "sku": "SKU-1",
        "channel": "amazon",
        "locale": "en-US",
        "title": "T",
        "price": Decimal("9"),
        "source_id": "x",
    }
    a = Listing(**base)
    b = Listing(**base)
    a.bullets.append("bright")
    assert b.bullets == []


def test_whitespace_is_stripped() -> None:
    assert _product(sku="  SKU-1  ").sku == "SKU-1"


def test_schema_exports_source_id_and_enum() -> None:
    schema = Product.model_json_schema()
    assert "source_id" in schema["properties"]
    assert "source_id" in schema["required"]
    assert schema["properties"]["market"]["enum"] == ["US", "UK", "DE", "JP"]
    assert schema["additionalProperties"] is False
