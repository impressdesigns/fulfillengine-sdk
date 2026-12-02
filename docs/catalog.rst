Catalog SKUs
============

An order item names its product by Fulfill Engine's own ``sku``. The catalog SKU export says what
each one is elsewhere: its GTIN and the suppliers' own ids for it.

.. code-block:: python

   by_sku = {row.sku: row for row in fulfill_engine.get_catalog_skus()}
   print(by_sku["sku-100"].gtin)

The export is the whole catalog, a few hundred thousand rows, whatever the account sells, so
read it once and keep what is needed. ``get_catalog_sku_export_url`` returns the short-lived
link to the CSV for a caller that would rather download it itself.
