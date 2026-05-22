"""
storage.py
==========
Persistence helpers:
* Save / load the user's tracked-coin watchlist (JSON)
* Append price snapshots to a CSV history file
"""

import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

WATCHLIST_FILE = DATA_DIR / "watchlist.json"
HISTORY_FILE = DATA_DIR / "price_history.csv"

DEFAULT_WATCHLIST = ["bitcoin", "ethereum", "tether", "binancecoin", "solana"]


# ---------------------------------------------------------------------- #
# Watchlist                                                              #
# ---------------------------------------------------------------------- #
def load_watchlist() -> list[str]:
    """Return the saved watchlist, falling back to a sensible default."""
    if not WATCHLIST_FILE.exists():
        save_watchlist(DEFAULT_WATCHLIST)
        return list(DEFAULT_WATCHLIST)
    try:
        with WATCHLIST_FILE.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list) and all(isinstance(x, str) for x in data):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return list(DEFAULT_WATCHLIST)


def save_watchlist(coins: list[str]) -> None:
    with WATCHLIST_FILE.open("w", encoding="utf-8") as fh:
        json.dump(coins, fh, indent=2)


# ---------------------------------------------------------------------- #
# Price history (CSV)                                                    #
# ---------------------------------------------------------------------- #
HISTORY_HEADER = [
    "timestamp_utc",
    "coin_id",
    "vs_currency",
    "price",
    "market_cap",
    "volume_24h",
    "change_24h",
]


def append_history(prices: dict, vs_currency: str) -> None:
    """Append a snapshot of `prices` to the CSV history file."""
    is_new = not HISTORY_FILE.exists()
    with HISTORY_FILE.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if is_new:
            writer.writerow(HISTORY_HEADER)
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for coin_id, data in prices.items():
            writer.writerow(
                [
                    ts,
                    coin_id,
                    vs_currency.lower(),
                    data.get("price"),
                    data.get("market_cap"),
                    data.get("volume_24h"),
                    data.get("change_24h"),
                ]
            )


def history_path() -> str:
    return str(HISTORY_FILE.resolve())