"""Command line entry point: python -m pkg.cli <command>."""
from __future__ import annotations

import argparse
import json
import sys

from .api import apply_discount, invoice_total, line_item, parse_amount


def build_parser():
    parser = argparse.ArgumentParser(prog="tally")
    sub = parser.add_subparsers(dest="command", required=True)

    total = sub.add_parser("total", help="total a JSON list of line items")
    total.add_argument("--items", required=True, help="path to a JSON file of line items")
    total.add_argument("--discount", type=float, default=0.0, help="discount percent")
    total.add_argument("--region", default="UK", help="tax region: UK, EU or US")
    total.add_argument("--currency", default="USD", help="currency code for parsing")

    single = sub.add_parser("line", help="price one line")
    single.add_argument("--description", required=True)
    single.add_argument("--quantity", type=int, default=1)
    single.add_argument("--unit-price", dest="unit_price", default="0.00")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "total":
        with open(args.items, encoding="utf-8") as handle:
            raw = json.load(handle)
        items = [line_item(row["description"], row.get("quantity", 1), row.get("unit_price", "0.00")) for row in raw]
        print(invoice_total(items, args.discount, args.region, args.currency))
        return 0
    if args.command == "line":
        print(json.dumps(line_item(args.description, args.quantity, args.unit_price)))
        return 0
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
