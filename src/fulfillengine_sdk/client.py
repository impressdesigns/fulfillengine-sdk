"""Fulfill Engine API client."""

import csv
import io
from http import HTTPStatus
from typing import TYPE_CHECKING, Any

import niquests
from niquests import Response, Session

from .exceptions import FulfillEngineError, RateLimitedError
from .models import CatalogSku, CustomerPricing, Order, OrderFull

if TYPE_CHECKING:
    from collections.abc import Iterator

BASE_URL = "https://api.fulfillengine.com"


class FulfillEngineServices:
    """One Fulfill Engine account. A key belongs to one account, so a client does too."""

    def __init__(self, account_id: str, api_key: str, timeout: float, base_url: str = BASE_URL) -> None:
        """Initialize the FulfillEngineServices class."""
        self.account_id = account_id
        self._timeout = timeout
        self.client = Session(base_url=base_url, timeout=timeout)
        self.client.headers["X-API-KEY"] = api_key

    def _make_request(self, method: str, path: str, json: dict[str, Any] | None = None) -> Response:
        """Make a request for this account, raising what Fulfill Engine refuses."""
        response = self.client.request(method, f"/api/accounts/{self.account_id}{path}", json=json)
        if response.ok:
            return response
        try:
            errors = response.json().get("errors") or []
            messages = [str(error.get("errorMessage") or error.get("errorCode")) for error in errors]
        except ValueError, AttributeError:
            messages = []
        if response.status_code == HTTPStatus.TOO_MANY_REQUESTS:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitedError(messages, int(retry_after) if retry_after and retry_after.isdigit() else None)
        raise FulfillEngineError(response.status_code or 0, messages)

    def test_authentication(self) -> None:
        """Check the key against the account, raising ``FulfillEngineError`` when it is refused."""
        self._make_request("GET", "/authentication-test")

    def query_orders(self, custom_id: str | None = None) -> list[Order]:
        """List the account's orders that are not finished, or those carrying ``custom_id``.

        With no ``custom_id`` Fulfill Engine answers with the orders still open: one that is
        fulfilled or cancelled is no longer listed, and is read by id with ``get_order``.
        """
        body = {"customId": custom_id} if custom_id is not None else {}
        response = self._make_request("POST", "/orders/query", json=body)
        return [Order.model_validate(order) for order in response.json().get("orders") or []]

    def get_order(self, order_id: str) -> OrderFull:
        """Read an order with its items and shipments."""
        response = self._make_request("GET", f"/orders/{order_id}/full")
        return OrderFull.model_validate(response.json())

    def get_customer_pricing(self, order_id: str) -> CustomerPricing:
        """Read what the customer paid for an order, by shipment, package and item group."""
        response = self._make_request("GET", f"/orders/{order_id}/customer-pricing")
        return CustomerPricing.model_validate(response.json())

    def get_catalog_sku_export_url(self) -> str:
        """Ask for the catalog SKU export and return the short-lived link to its CSV."""
        response = self._make_request("POST", "/catalogproducts/catalog_product_skus_csv")
        return (response.text or "").strip().strip('"')

    def get_catalog_skus(self) -> Iterator[CatalogSku]:
        """Yield every SKU of the catalog export. It is a few hundred thousand rows."""
        # The link is to file storage, not to the API: it is fetched without the key.
        response = niquests.get(self.get_catalog_sku_export_url(), timeout=self._timeout)
        response.raise_for_status()
        text = (response.content or b"").decode("utf-8-sig")
        for row in csv.DictReader(io.StringIO(text)):
            yield CatalogSku.model_validate({key: value.strip() or None for key, value in row.items() if key})
