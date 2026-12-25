# Keyed order mutation retries

The six order mutations that accept `idempotencyKey` persist a payload hash and
the IDs returned by the successful attempt. Requests with the same order,
mutation, and key replay those IDs. Reusing a key with a different payload is
rejected. The order row and operation row are locked in one database
transaction, so concurrent requests cannot execute the side effect twice.

`orderConfirm` refuses a keyed request when the order has an authorized payment
that would require capture. This prevents a retry contract from claiming a
capture result that Saleor cannot durably observe. Capture calls can still have
an external timeout after the gateway accepted them. Reconcile that payment
before issuing a new keyed confirmation.
