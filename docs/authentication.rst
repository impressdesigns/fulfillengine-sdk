Authentication
==============

Fulfill Engine issues an API key per account, in the account's settings. There is no key that
spans accounts, so a client is one account: give
:class:`~fulfillengine_sdk.client.FulfillEngineServices` the account's id and its key, and keep
the key out of source control.

.. code-block:: python

   from fulfillengine_sdk import FulfillEngineServices

   fulfill_engine = FulfillEngineServices(
       account_id="act-1234567",
       api_key="your-api-key",
       timeout=30.0,
   )
   fulfill_engine.test_authentication()

``test_authentication`` returns nothing when the key is good for the account. A request Fulfill
Engine refuses raises :class:`~fulfillengine_sdk.exceptions.FulfillEngineError` with the status
and the messages it gave, and a rate limit raises
:class:`~fulfillengine_sdk.exceptions.RateLimitedError`, whose ``retry_after`` is the wait it
asked for.

Fulfill Engine documents the API in its `API guide <https://help.fulfillengine.com/en/api-guide>`_
and its `OpenAPI description <https://api.fulfillengine.com/openapi/public/swagger.json>`_.
