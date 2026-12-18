"""
Portfolio Core - Holdings store aur manage karo (JSON based)
"""
import json
import os
from datetime import datetime
from typing import Optional

# Keep the existing launch-directory default for deployments without an override.
_configured_file = os.environ.get("FINPILOT_PORTFOLIO_FILE")
if _configured_file and not os.path.isabs(_configured_file):
    raise ValueError("FINPILOT_PORTFOLIO_FILE must be an absolute path.")
PORTFOLIO_FILE = _configured_file or os.path.join(os.getcwd(), "portfolio.json")


def _default_portfolio() -> dict:
    return {
        "stocks": {},
        "crypto": {},
        "transactions": [],
        "created_at": datetime.now().isoformat(),
        "last_updated": datetime.now().isoformat()
    }


class PortfolioReadError(RuntimeError):
    """An existing portfolio could not be read safely."""


def load_portfolio() -> dict:
    """Load the existing portfolio or return defaults for a missing file."""
    path = os.path.normpath(PORTFOLIO_FILE)
    recovery = f"Repair or restore your portfolio file ({path}) before editing holdings."
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return _default_portfolio()
    except (OSError, ValueError) as exc:
        raise PortfolioReadError(recovery) from exc

    if not isinstance(data, dict):
        raise PortfolioReadError(recovery)
    for key, default in (("stocks", {}), ("crypto", {}), ("transactions", [])):
        data.setdefault(key, default)
        if not isinstance(data[key], type(default)):
            raise PortfolioReadError(recovery)
    return data


def save_portfolio(portfolio: dict):
    """Save changes only if the current portfolio can still be read."""
    load_portfolio()
    path = os.path.normpath(PORTFOLIO_FILE)
    portfolio["last_updated"] = datetime.now().isoformat()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(portfolio, f, indent=2)


def add_holding(asset_type: str, symbol: str,
                quantity: float, buy_price: float,
                notes: str = "") -> dict:
    """
    Portfolio mein asset add karo.
    asset_type: 'stocks' ya 'crypto'
    """
    portfolio = load_portfolio()
    symbol = symbol.upper().strip()

    if symbol in portfolio[asset_type]:
        existing = portfolio[asset_type][symbol]
        old_qty = existing["quantity"]
        old_price = existing["buy_price"]
        new_qty = old_qty + quantity
        avg_price = ((old_qty * old_price) + (quantity * buy_price)) / new_qty
        portfolio[asset_type][symbol] = {
            **existing,
            "quantity": round(new_qty, 8),
            "buy_price": round(avg_price, 4),
            "invested": round(new_qty * avg_price, 2),
            "last_updated": datetime.now().isoformat()
        }
    else:
        portfolio[asset_type][symbol] = {
            "quantity": quantity,
            "buy_price": buy_price,
            "invested": round(quantity * buy_price, 2),
            "added_date": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "notes": notes
        }

    # Transaction log
    total_val = round(quantity * buy_price, 2)
    portfolio["transactions"].append({
        "type": "BUY",
        "asset_type": asset_type,
        "symbol": symbol,
        "quantity": quantity,
        "price": buy_price,
        "total": total_val,
        "date": datetime.now().isoformat()
    })

    save_portfolio(portfolio)
    return portfolio


def remove_holding(asset_type: str, symbol: str) -> dict:
    """Portfolio se asset remove karo"""
    portfolio = load_portfolio()
    symbol = symbol.upper().strip()

    if symbol in portfolio[asset_type]:
        holding = portfolio[asset_type][symbol]
        qty = holding["quantity"]
        price = holding["buy_price"]
        total_val = round(qty * price, 2)   # FIX: was missing "total" key

        portfolio["transactions"].append({
            "type": "REMOVE",
            "asset_type": asset_type,
            "symbol": symbol,
            "quantity": qty,
            "price": price,
            "total": total_val,             # FIX: added total so Transactions tab shows correct value
            "date": datetime.now().isoformat()
        })
        del portfolio[asset_type][symbol]
        save_portfolio(portfolio)
    return portfolio


def update_holding(asset_type: str, symbol: str,
                   quantity: Optional[float] = None,
                   buy_price: Optional[float] = None) -> dict:
    """Existing holding update karo"""
    portfolio = load_portfolio()
    symbol = symbol.upper().strip()

    if symbol in portfolio[asset_type]:
        if quantity is not None:
            portfolio[asset_type][symbol]["quantity"] = quantity
        if buy_price is not None:
            portfolio[asset_type][symbol]["buy_price"] = buy_price

        holding = portfolio[asset_type][symbol]
        portfolio[asset_type][symbol]["invested"] = round(
            holding["quantity"] * holding["buy_price"], 2
        )
        portfolio[asset_type][symbol]["last_updated"] = datetime.now().isoformat()
        save_portfolio(portfolio)

    return portfolio


def calculate_pnl(symbol: str, quantity: float,
                  buy_price: float, current_price: float) -> dict:
    """P&L calculate karo"""
    invested = round(quantity * buy_price, 2)
    current_value = round(quantity * current_price, 2)
    pnl = round(current_value - invested, 2)
    pnl_pct = round((pnl / invested * 100) if invested > 0 else 0, 2)

    return {
        "invested": invested,
        "current_value": current_value,
        "pnl": pnl,
        "pnl_pct": pnl_pct,
        "is_profit": pnl >= 0
    }


def get_transaction_history() -> list:
    """Transaction history return karo"""
    portfolio = load_portfolio()
    return sorted(
        portfolio.get("transactions", []),
        key=lambda x: x.get("date", ""),
        reverse=True
    )


def clear_portfolio() -> dict:
    """Portfolio reset karo (caution!)"""
    portfolio = _default_portfolio()
    save_portfolio(portfolio)
    return portfolio
