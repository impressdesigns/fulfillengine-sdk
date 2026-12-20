# Fulfill Engine SDK

A Python client for the [Fulfill Engine API](https://help.fulfillengine.com/en/api-guide): an account's orders, what the customer paid for them, and the catalog SKU export.

```python
from fulfillengine_sdk import FulfillEngineServices

fulfill_engine = FulfillEngineServices(account_id="act-1234567", api_key="your-api-key", timeout=30.0)
for order in fulfill_engine.query_orders():
    print(order.id, order.status)
```

Guides and the module index are at <https://impressdesigns.github.io/fulfillengine-sdk/>.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) covers setup, pull requests and releases; [AGENTS.md](AGENTS.md) holds the checks, invariants and layout.
