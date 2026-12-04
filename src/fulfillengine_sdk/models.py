"""Fulfill Engine API models."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel as PydanticBaseModel
from pydantic import ConfigDict, Field
from pydantic.alias_generators import to_camel

OrderStatus = Literal["confirmed", "in_progress", "partially_fulfilled", "fulfilled", "canceled"]
ShipmentStatus = Literal["confirmed", "shipped", "canceled"]


class _BaseModel(PydanticBaseModel):
    """Base model: the API's camelCase names are read into snake_case fields."""

    model_config = ConfigDict(strict=True, alias_generator=to_camel, populate_by_name=True)


class Address(_BaseModel):
    """Where a shipment goes. A pickup carries a name and a country only."""

    name: str | None = None
    name_line2: str | None = None
    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    country: str | None = None
    phone: str | None = None


class Warehouse(_BaseModel):
    """The warehouse a shipment leaves from."""

    id: str | None = None
    country: str | None = None
    postal_code: str | None = None


class Shipment(_BaseModel):
    """One shipment of an order."""

    id: str
    order_id: str
    account_id: str
    campaign_id: str
    status: ShipmentStatus
    #: The id the store gave the shipment; an order placed through Shopify carries Shopify's.
    custom_id: str | None = None
    shipping_address: Address | None = None
    return_to_address: Address | None = None
    shipping_tier: str | None = None
    campaign_shipping_method: str | None = None
    shipping_carrier: str | None = None
    tracking_number: str | None = None
    tracking_url: str | None = None
    target_ship_by_date: date | None = Field(default=None, strict=False)
    confirmation_email_address: str | None = None
    warehouse: Warehouse | None = None


class SkuOptions(_BaseModel):
    """The size and colour a SKU is."""

    size: str | None = None
    color: str | None = None


class SkuDetails(_BaseModel):
    """What an order item is.

    ``sku`` is Fulfill Engine's own id for one colour and size, and ``catalog_product_id`` the
    brand's style number for a catalog product.
    """

    sku: str
    catalog_product_id: str | None = None
    product_name: str | None = None
    variant_name: str | None = None
    options: SkuOptions | None = None
    customization_sku: str | None = Field(default=None, alias="customizationSKU")
    vendor_sku: str | None = Field(default=None, alias="vendorSKU")


class OrderItem(_BaseModel):
    """One unit of an order. Units ordered together share an ``order_item_group_id``."""

    id: str
    order_item_group_id: str
    account_id: str
    campaign_id: str
    sku_details: SkuDetails
    shipment_id: str | None = None
    campaign_product_id: str | None = None
    design_id: str | None = None
    purchase_order_id: str | None = None


class Order(_BaseModel):
    """An order, as the order query lists it."""

    id: str
    account_id: str
    #: The store the order was placed in. Fulfill Engine's API calls a store a campaign.
    campaign_id: str
    status: OrderStatus
    custom_id: str | None = None
    is_local_fulfillment_order: bool | None = None
    tags: list[str] = Field(default_factory=list)


class OrderFull(Order):
    """An order with its items and shipments."""

    order_items: list[OrderItem] = Field(default_factory=list)
    shipments: list[Shipment] = Field(default_factory=list)


class PricingLineItem(_BaseModel):
    """One priced row: a subtotal, a tax, a decorated item."""

    amount: float
    line_item_type: str
    description: str | None = None
    quantity: int | None = None


class PricedItem(_BaseModel):
    """What the customer paid for one order item group."""

    order_item_group_id: str
    sku: str
    quantity: int
    unit_subtotal_amount: float
    total_amount: float
    discount_amount: float = 0.0
    description: str | None = None
    catalog_product_id: str | None = None
    vendor_style: str | None = None
    vendor_sku: str | None = Field(default=None, alias="vendorSKU")
    color: str | None = None
    size: str | None = None
    pricing_line_items: list[PricingLineItem] = Field(default_factory=list)


class PricedPackage(_BaseModel):
    """One package of a shipment and the items in it."""

    item_count: int | None = None
    #: In pounds; zero when nothing has been packed yet.
    weight: float | None = None
    package_code: str | None = None
    package_number: str | None = None
    package_items: list[PricedItem] = Field(default_factory=list)


class PricedShipment(_BaseModel):
    """A shipment as the customer pricing lists it."""

    id: str
    custom_id: str | None = None
    item_count: int | None = None
    shipping_amount: float | None = None
    shipping_carrier: str | None = None
    shipping_service: str | None = None
    tracking_number: str | None = None
    shipped_date: datetime | None = Field(default=None, strict=False)
    target_ship_by_date: date | None = Field(default=None, strict=False)
    packages: list[PricedPackage] = Field(default_factory=list)


class CustomerPricing(_BaseModel):
    """What the customer paid for an order. Final once the order is placed."""

    order_id: str
    account_id: str
    total_amount: float
    account_name: str | None = None
    order_custom_id: str | None = None
    has_customer_payment: bool | None = None
    item_count: int | None = None
    tags: list[str] = Field(default_factory=list)
    pricing_line_items: list[PricingLineItem] = Field(default_factory=list)
    shipments: list[PricedShipment] = Field(default_factory=list)


class CatalogSku(_BaseModel):
    """One row of the catalog SKU export: a SKU, its GTIN and the suppliers' own ids for it."""

    model_config = ConfigDict(strict=True, populate_by_name=True)

    sku: str = Field(alias="SKU")
    catalog_product_id: str = Field(alias="CatalogProductId")
    catalog_product_name: str | None = Field(default=None, alias="CatalogProductName")
    brand: str | None = Field(default=None, alias="Brand")
    color: str | None = Field(default=None, alias="Color")
    size: str | None = Field(default=None, alias="Size")
    gtin: str | None = Field(default=None, alias="GTIN")
    sanmar_part_id: str | None = Field(default=None, alias="SanMarPartId")
    ssactivewear_sku: str | None = Field(default=None, alias="SSActivewear_SKU")
