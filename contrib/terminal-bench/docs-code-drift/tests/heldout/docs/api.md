# heldout API notes

`line_item(description, quantity, unit_price)` builds one invoice line.

`apply_discount(amount, percent, reason)` takes percent off the amount.

`tax_for(amount, region="EU")` returns the tax for a region.

`round_money(value, places=CURRENCY_PLACES)` rounds half up.

An unknown command exits with status 2.
