import os
import random
from datetime import date, timedelta

import pandas as pd

TICKERS = [
    ("AAPL", 212.0), ("TSLA", 245.0), ("SPY", 560.0), ("NVDA", 128.0),
    ("SHOP.TO", 95.0), ("RY.TO", 135.0), ("ENB.TO", 52.0), ("MSFT", 430.0),
]
ACCOUNTS = ["RETAIL-001", "RETAIL-002", "RETAIL-003", "RETAIL-004"]
FO_FILE = "frontoffice_trades.csv"
BO_FILE = "backoffice_trades.csv"
TRADE_DATE = date(2026, 6, 29)


def _other(value, options):
    choices = [o for o in options if o != value]
    return random.choice(choices) if choices else value


def make_fo(n: int = 500) -> pd.DataFrame:
    rows = []
    for i in range(n):
        ticker, base = random.choice(TICKERS)
        qty = random.choice([100, 200, 300, 500, 1000])
        rows.append({
            "trade_id": f"FO{100000 + i}",
            "trade_date": TRADE_DATE.isoformat(),
            "settlement_date": (TRADE_DATE + timedelta(days=1)).isoformat(),
            "ticker": ticker,
            "side": random.choice(["BUY", "SELL"]),
            "quantity": qty,
            "price": round(base * (1 + random.uniform(-0.02, 0.02)), 2),
            "account": random.choice(ACCOUNTS),
            "commission": round(qty * 0.005, 2),
            "trade_status": "CONFIRMED",
        })
    return pd.DataFrame(rows)


def make_bo(fo: pd.DataFrame) -> pd.DataFrame:
    """Copy the FO file and inject realistic post-trade discrepancies."""
    bo = fo.copy().reset_index(drop=True)

    # drop ~2% of trades -> MISSING_IN_BACKOFFICE
    bo = bo.drop(index=random.sample(range(len(bo)), max(1, int(len(bo) * 0.02))))
    bo = bo.reset_index(drop=True)

    def sample(frac):
        return random.sample(range(len(bo)), max(1, int(len(bo) * frac)))

    tickers = [t for t, _ in TICKERS]
    for i in sample(0.03):
        bo.at[i, "quantity"] = int(bo.at[i, "quantity"]) + random.choice([-100, 100])
    for i in sample(0.03):
        bo.at[i, "price"] = round(float(bo.at[i, "price"]) + random.choice([-1.0, -0.5, 0.5, 1.0]), 2)
    for i in sample(0.02):
        bo.at[i, "side"] = _other(bo.at[i, "side"], ["BUY", "SELL"])
    for i in sample(0.02):
        bo.at[i, "commission"] = round(float(bo.at[i, "commission"]) + 0.5, 2)
    for i in sample(0.02):
        d = date.fromisoformat(bo.at[i, "settlement_date"]) + timedelta(days=1)
        bo.at[i, "settlement_date"] = d.isoformat()
    for i in sample(0.02):
        bo.at[i, "trade_status"] = "SETTLED"
    for i in sample(0.01):
        bo.at[i, "account"] = _other(bo.at[i, "account"], ACCOUNTS)
    for i in sample(0.01):
        bo.at[i, "ticker"] = _other(bo.at[i, "ticker"], tickers)

    # add trades with no FO counterpart -> MISSING_IN_FRONTOFFICE
    extra = []
    for j in range(5):
        ticker, base = random.choice(TICKERS)
        qty = random.choice([100, 200, 300])
        extra.append({
            "trade_id": f"BO{500000 + j}",
            "trade_date": TRADE_DATE.isoformat(),
            "settlement_date": (TRADE_DATE + timedelta(days=1)).isoformat(),
            "ticker": ticker,
            "side": random.choice(["BUY", "SELL"]),
            "quantity": qty,
            "price": round(base, 2),
            "account": random.choice(ACCOUNTS),
            "commission": round(qty * 0.005, 2),
            "trade_status": "CONFIRMED",
        })
    return pd.concat([bo, pd.DataFrame(extra)], ignore_index=True)


def write_files(data_dir: str, seed: int | None = None) -> None:
    if seed is not None:
        random.seed(seed)
    os.makedirs(data_dir, exist_ok=True)
    fo = make_fo()
    bo = make_bo(fo)
    fo.to_csv(os.path.join(data_dir, FO_FILE), index=False)
    bo.to_csv(os.path.join(data_dir, BO_FILE), index=False)


def ensure_data(data_dir: str) -> None:
    fo = os.path.join(data_dir, FO_FILE)
    bo = os.path.join(data_dir, BO_FILE)
    if not (os.path.exists(fo) and os.path.exists(bo)):
        write_files(data_dir, seed=42)


if __name__ == "__main__":
    write_files(os.environ.get("DATA_DIR", "./data"), seed=42)
    print("wrote synthetic trade files")
