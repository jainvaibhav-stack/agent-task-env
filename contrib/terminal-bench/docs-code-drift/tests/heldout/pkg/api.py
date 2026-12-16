"""Public API of tally. The docs under docs/ describe this module."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

CURRENCY_PLACES = Decimal("0.01")
DEFAULT_TAX_RATE = Decimal("0.20")


def parse_amount(text, currency="USD"):
    """Parse '1,234.50' or '12' into a Decimal. Raises ValueError on junk."""
    if text is None or str(text).strip() == "":
        raise ValueError("empty amount")
    cleaned = str(text).replace(",", "").replace(currency, "").strip()
    try:
        return Decimal(cleaned)
    except Exception as exc:  # noqa: BLE001 - surface as ValueError
        raise ValueError(f"cannot parse amount: {text!r}") from exc


def round_money(value, places=CURRENCY_PLACES):
    """Round to cents, half up, and return a Decimal."""
    return Decimal(value).quantize(places, rounding=ROUND_HALF_UP)


def line_item(description, quantity=1, unit_price="0.00"):
    """Build one invoice line: quantity times unit price, rounded to cents."""
    total = round_money(Decimal(str(unit_price)) * Decimal(quantity))
    return {"description": description, "quantity": quantity, "total": str(total)}


def apply_discount(amount, percent):
    """Take percent off amount. percent is 0 to 100, and 100 is allowed."""
    rate = Decimal(str(percent))
    if rate < 0 or rate > 100:
        raise ValueError("percent must be between 0 and 100")
    return round_money(Decimal(str(amount)) * (Decimal(1) - rate / Decimal(100)))


def tax_for(amount, region="UK"):
    """Return tax for a region. UK is 20 percent, EU is 21, US is 0."""
    rates = {"UK": Decimal("0.20"), "EU": Decimal("0.21"), "US": Decimal("0.00")}
    if region not in rates:
        raise KeyError(f"unknown region: {region}")
    return round_money(Decimal(str(amount)) * rates[region])


def invoice_total(items, discount_percent=0, region="UK", currency="USD"):
    """Total a list of line_item dicts, then discount, then tax."""
    subtotal = sum((Decimal(item["total"]) for item in items), Decimal("0"))
    discounted = apply_discount(subtotal, discount_percent) if discount_percent else subtotal
    return round_money(discounted + tax_for(discounted, region))
