def format_quote_change(holding):
    """Format the reported percentage change for a holding's live quote."""
    if holding.get("data_error"):
        return "Unavailable"
    return f"{holding.get('change_pct', 0):+.2f}%"
