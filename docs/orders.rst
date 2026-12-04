Orders
======

Fulfill Engine's API calls a store a campaign, so an order's ``campaign_id`` is the store it was
placed in.

Listing
-------

``query_orders`` lists the account's orders that are not finished. An order that is fulfilled or
cancelled is no longer listed, so a caller that follows orders keeps the ids it has seen and
reads each by id once it leaves the list.

.. code-block:: python

   for order in fulfill_engine.query_orders():
       print(order.id, order.campaign_id, order.status)

Pass ``custom_id`` to find the orders carrying the id the store gave them.

Reading one
-----------

``get_order`` reads an order with its items and shipments. There is one item per unit: units
ordered together share an ``order_item_group_id``.

.. code-block:: python

   order = fulfill_engine.get_order("4250-2989-7358")
   for shipment in order.shipments:
       print(shipment.id, shipment.status, shipment.tracking_number)

What the customer paid
----------------------

``get_customer_pricing`` reads an order's prices by shipment, package and item group. The item
group's ``order_item_group_id`` ties a price to the order's items.

.. code-block:: python

   pricing = fulfill_engine.get_customer_pricing(order.id)
   for shipment in pricing.shipments:
       for package in shipment.packages:
           for item in package.package_items:
               print(item.sku, item.quantity, item.unit_subtotal_amount)
