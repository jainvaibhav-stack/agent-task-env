# tally command line

Run it as `python -m pkg.cli`.

`tally total --items <file> [--discount PERCENT] [--region REGION] [--currency CODE]` reads a JSON list of line items and prints the invoice total.

`tally line --description TEXT [--quantity N] [--unit-price PRICE]` prices one line and prints it as JSON.

`--discount` is a percentage and defaults to 0.

`--region` defaults to `EU`.

`--currency` defaults to `USD`.

There is a `--dry-run` flag that prints the total without writing anything.

An unknown command exits with status 1.
