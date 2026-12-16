"""Generate spreadsheet downloads from one portfolio snapshot."""

import csv
from io import StringIO


def _csv(headers, rows):
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        # Keep spreadsheet programs from treating user-entered symbols as formulas.
        writer.writerow(
            "'" + value if isinstance(value, str) and value.lstrip().startswith(
                ("=", "+", "-", "@")
            ) else value
            for value in row
        )
    return output.getvalue()


def holdings_csv(portfolio):
    rows = (
        (kind, symbol, item.get("quantity"), item.get("buy_price"),
         item.get("currency", "INR"), item.get("invested"))
        for kind in ("stocks", "crypto")
        for symbol, item in portfolio.get(kind, {}).items()
    )
    return _csv(["Asset type", "Symbol", "Quantity", "Average buy price",
                 "Currency", "Invested"], rows)


def transactions_csv(portfolio):
    rows = (
        (item.get("date"), item.get("type"), item.get("asset_type"),
         item.get("symbol"), item.get("quantity"), item.get("price"),
         item.get("currency", "INR"), item.get("total"))
        for item in portfolio.get("transactions", [])
    )
    return _csv(["Timestamp", "Action", "Asset type", "Symbol", "Quantity",
                 "Price", "Currency", "Total"], rows)
