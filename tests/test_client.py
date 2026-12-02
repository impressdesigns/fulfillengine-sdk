"""Testing the client."""

from datetime import date
from http import HTTPStatus
from typing import Any
from unittest.mock import MagicMock

import pytest

from fulfillengine_sdk import FulfillEngineError, FulfillEngineServices, RateLimitedError

ORDER = {
    "id": "ord-1",
    "accountId": "act-1",
    "campaignId": "cmp-1",
    "status": "in_progress",
    "isLocalFulfillmentOrder": False,
    "tags": ["rush"],
}
ORDER_FULL = {
    **ORDER,
    "orderItems": [
        {
            "id": f"itm-{number}",
            "orderItemGroupId": "grp-1",
            "accountId": "act-1",
            "campaignId": "cmp-1",
            "shipmentId": "shp-1",
            "skuDetails": {
                "sku": "sku-100",
                "catalogProductId": "DM132",
                "productName": "Example Tee",
                "options": {"size": "L", "color": "Black"},
                "vendorSKU": "V-100",
            },
        }
        for number in (1, 2)
    ],
    "shipments": [
        {
            "id": "shp-1",
            "orderId": "ord-1",
            "accountId": "act-1",
            "campaignId": "cmp-1",
            "status": "shipped",
            "shippingAddress": {"name": "Example Person", "city": "Springfield", "country": "US"},
            "shippingCarrier": "ups",
            "trackingNumber": "1Z999",
            "targetShipByDate": "2026-12-04",
            "warehouse": {"id": "wh-1", "country": "US"},
        },
    ],
}
PRICING = {
    "orderId": "ord-1",
    "accountId": "act-1",
    "totalAmount": 43.5,
    "pricingLineItems": [{"amount": 43.5, "lineItemType": "subtotal"}],
    "shipments": [
        {
            "id": "shp-1",
            "shippingAmount": 7.5,
            "shippedDate": "2026-12-02T15:04:05Z",
            "packages": [
                {
                    "weight": 1.2,
                    "packageItems": [
                        {
                            "orderItemGroupId": "grp-1",
                            "sku": "sku-100",
                            "quantity": 2,
                            "unitSubtotalAmount": 18.0,
                            "totalAmount": 36.0,
                            "vendorSKU": "V-100",
                        },
                    ],
                },
            ],
        },
    ],
}
EXPORT_URL = "https://files.example.com/export.csv?signature=abc"
EXPORT_CSV = (
    "﻿CatalogProductId,CatalogProductName,Brand,Category,Color,Size,SKU,GTIN,SanMarPartId,SSActivewear_SKU\r\n"
    "DM132,Example Tee,District,T-Shirts,Black,L,sku-100,00191265000000,1234567,\r\n"
    "BW6603,Example Polo,Example Brand,Polos,Navy,M,sku-200,,,B00760004\r\n"
)


def _build_client() -> FulfillEngineServices:
    """Build a client with a placeholder key."""
    return FulfillEngineServices(account_id="act-1", api_key="example-key", timeout=10.0)


def _response(payload: object, status_code: int = HTTPStatus.OK, headers: dict[str, str] | None = None) -> MagicMock:
    """Stand in for a response."""
    response = MagicMock()
    response.ok = status_code < HTTPStatus.BAD_REQUEST
    response.status_code = status_code
    response.headers = headers or {}
    response.json.return_value = payload
    return response


def _stub_request(
    client: FulfillEngineServices,
    monkeypatch: pytest.MonkeyPatch,
    response: MagicMock,
) -> list[tuple[str, str, Any]]:
    """Answer every request with ``response``, recording what was asked."""
    requests: list[tuple[str, str, Any]] = []

    def request(method: str, url: str, json: dict[str, Any] | None = None) -> MagicMock:
        requests.append((method, url, json))
        return response

    monkeypatch.setattr(client.client, "request", request)
    return requests


def test_key_is_sent_on_every_request() -> None:
    """The account's key rides in the header Fulfill Engine reads."""
    client = _build_client()

    assert client.client.headers["X-API-KEY"] == "example-key"


def test_query_orders_lists_open_orders(monkeypatch: pytest.MonkeyPatch) -> None:
    """With no custom id the query is empty and the listed orders are parsed."""
    client = _build_client()
    requests = _stub_request(client, monkeypatch, _response({"orders": [ORDER]}))

    orders = client.query_orders()

    assert requests == [("POST", "/api/accounts/act-1/orders/query", {})]
    assert [(order.id, order.campaign_id, order.status, order.tags) for order in orders] == [
        ("ord-1", "cmp-1", "in_progress", ["rush"]),
    ]


def test_query_orders_by_custom_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """A custom id narrows the query, and an answer with no orders is an empty list."""
    client = _build_client()
    requests = _stub_request(client, monkeypatch, _response({"orders": None}))

    assert client.query_orders(custom_id="PIL1015") == []
    assert requests[0][2] == {"customId": "PIL1015"}


def test_get_order_reads_items_and_shipments(monkeypatch: pytest.MonkeyPatch) -> None:
    """The full order carries one item per unit and its shipments."""
    client = _build_client()
    requests = _stub_request(client, monkeypatch, _response(ORDER_FULL))

    order = client.get_order("ord-1")

    assert requests == [("GET", "/api/accounts/act-1/orders/ord-1/full", None)]
    assert [item.order_item_group_id for item in order.order_items] == ["grp-1", "grp-1"]
    details = order.order_items[0].sku_details
    assert (details.sku, details.catalog_product_id, details.vendor_sku) == ("sku-100", "DM132", "V-100")
    assert details.options is not None
    assert details.options.size == "L"
    shipment = order.shipments[0]
    assert (shipment.status, shipment.tracking_number) == ("shipped", "1Z999")
    assert shipment.target_ship_by_date == date(2026, 12, 4)
    assert shipment.shipping_address is not None
    assert shipment.shipping_address.city == "Springfield"


def test_get_customer_pricing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pricing is read down to the item group's unit price."""
    client = _build_client()
    requests = _stub_request(client, monkeypatch, _response(PRICING))

    pricing = client.get_customer_pricing("ord-1")

    assert requests == [("GET", "/api/accounts/act-1/orders/ord-1/customer-pricing", None)]
    assert pricing.total_amount == pytest.approx(43.5)
    shipment = pricing.shipments[0]
    assert shipment.shipped_date is not None
    assert shipment.shipped_date.date() == date(2026, 12, 2)
    item = shipment.packages[0].package_items[0]
    assert (item.order_item_group_id, item.quantity, item.vendor_sku) == ("grp-1", 2, "V-100")
    assert item.unit_subtotal_amount == pytest.approx(18.0)


def test_refusal_raises_with_the_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused request raises the status and what Fulfill Engine said."""
    client = _build_client()
    refusal = {"errors": [{"errorCode": "Forbidden", "errorMessage": "Endpoint is not supported for this account"}]}
    _stub_request(client, monkeypatch, _response(refusal, HTTPStatus.FORBIDDEN))

    with pytest.raises(FulfillEngineError) as raised:
        client.test_authentication()

    assert raised.value.status_code == HTTPStatus.FORBIDDEN
    assert raised.value.messages == ["Endpoint is not supported for this account"]


def test_refusal_without_a_json_body_still_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """An error page that is not JSON raises with no messages."""
    client = _build_client()
    response = _response(None, HTTPStatus.BAD_GATEWAY)
    response.json.side_effect = ValueError("not json")
    _stub_request(client, monkeypatch, response)

    with pytest.raises(FulfillEngineError) as raised:
        client.test_authentication()

    assert raised.value.messages == []


@pytest.mark.parametrize(("header", "expected"), [("30", 30), (None, None)])
def test_rate_limit_carries_the_wait(monkeypatch: pytest.MonkeyPatch, header: str | None, expected: int | None) -> None:
    """A 429 raises ``RateLimitedError`` with the wait Fulfill Engine asked for, when it gave one."""
    client = _build_client()
    headers = {"Retry-After": header} if header else {}
    _stub_request(client, monkeypatch, _response({"errors": []}, HTTPStatus.TOO_MANY_REQUESTS, headers))

    with pytest.raises(RateLimitedError) as raised:
        client.query_orders()

    assert raised.value.retry_after == expected


def test_catalog_sku_export_url_is_unquoted(monkeypatch: pytest.MonkeyPatch) -> None:
    """The link arrives as a JSON string and is returned bare."""
    client = _build_client()
    response = _response(None)
    response.text = f'"{EXPORT_URL}"'
    requests = _stub_request(client, monkeypatch, response)

    assert client.get_catalog_sku_export_url() == EXPORT_URL
    assert requests == [("POST", "/api/accounts/act-1/catalogproducts/catalog_product_skus_csv", None)]


def test_catalog_skus_are_read_from_the_export(monkeypatch: pytest.MonkeyPatch) -> None:
    """The export is fetched from its link without the key, and blank cells read as missing."""
    client = _build_client()
    monkeypatch.setattr(client, "get_catalog_sku_export_url", lambda: EXPORT_URL)
    fetched: list[tuple[str, float]] = []

    def get(url: str, timeout: float) -> MagicMock:
        fetched.append((url, timeout))
        download = MagicMock()
        download.content = EXPORT_CSV.encode()
        return download

    monkeypatch.setattr("fulfillengine_sdk.client.niquests.get", get)

    skus = list(client.get_catalog_skus())

    assert fetched == [(EXPORT_URL, 10.0)]
    assert [(sku.sku, sku.catalog_product_id, sku.gtin, sku.sanmar_part_id, sku.ssactivewear_sku) for sku in skus] == [
        ("sku-100", "DM132", "00191265000000", "1234567", None),
        ("sku-200", "BW6603", None, None, "B00760004"),
    ]
