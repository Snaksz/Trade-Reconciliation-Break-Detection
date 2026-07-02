# Fields compared between the front-office and back-office records.
FIELDS = [
    "ticker", "side", "account", "quantity",
    "price", "commission", "settlement_date", "trade_status",
]

# (field, break_type, severity, comparison, tolerance)
#   comparison: "exact" for text, "num" for numeric-with-tolerance
RULES = [
    ("ticker",          "TICKER_MISMATCH",     "HIGH",   "exact", 0.0),
    ("side",            "SIDE_MISMATCH",       "HIGH",   "exact", 0.0),
    ("account",         "ACCOUNT_MISMATCH",    "HIGH",   "exact", 0.0),
    ("quantity",        "QTY_MISMATCH",        "HIGH",   "num",   0.0),
    ("price",           "PRICE_MISMATCH",      "HIGH",   "num",   0.01),
    ("commission",      "COMMISSION_MISMATCH", "LOW",    "num",   0.01),
    ("settlement_date", "SETTLE_DATE_MISMATCH","MEDIUM", "exact", 0.0),
    ("trade_status",    "STATUS_MISMATCH",     "MEDIUM", "exact", 0.0),
]


def compare(fo: dict, bo: dict) -> list[dict]:
    """Return one break per field that differs beyond its tolerance."""
    out = []
    for field, btype, sev, kind, tol in RULES:
        f, b = fo[field], bo[field]
        if kind == "num":
            differs = abs(float(f) - float(b)) > tol
        else:
            differs = str(f) != str(b)
        if differs:
            out.append({
                "break_type": btype,
                "severity": sev,
                "field": field,
                "fo_value": str(f),
                "bo_value": str(b),
            })
    return out
