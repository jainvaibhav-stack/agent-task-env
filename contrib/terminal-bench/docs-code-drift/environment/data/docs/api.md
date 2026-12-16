# tally API

`parse_amount(text, currency="USD")` turns a written amount into a `Decimal`. It raises `ValueError` on junk.

`round_money(value, places=CURRENCY_PLACES)` rounds half up and returns a `Decimal`.

`line_item(description, quantity=1, unit_price="0.00")` returns a dict with `description`, `quantity` and `total`, where `total` is a string rounded to cents.

`apply_discount(amount, percent)` takes `percent` off `amount`. `percent` must be between 0 and 99; anything higher raises `ValueError`.

`tax_for(amount, region="UK")` returns the tax for a region. UK is 20 percent, EU is 21 percent, US is 5 percent.

`invoice_total(items, discount_percent=0, region="UK")` totals line items, applies the discount, then adds tax.

```python
from pkg import line_item
line_item("Consulting", 2, "50.00")
```

<!-- illustrative -->
```python
>>> line_item("Consulting", 2, "50.00")
{'description': 'Consulting', 'quantity': 2, 'total': '100.00'}
```
