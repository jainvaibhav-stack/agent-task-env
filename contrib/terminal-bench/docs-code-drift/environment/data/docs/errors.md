# Errors

`parse_amount` raises `ValueError("empty amount")` when the input is empty.

`tax_for` raises `KeyError` for an unknown region, with the message `unknown region: <name>`.

`apply_discount` raises `ValueError("percent must be between 0 and 100")` when the percent is out of range.

Any unhandled error exits the command line with status 2.
