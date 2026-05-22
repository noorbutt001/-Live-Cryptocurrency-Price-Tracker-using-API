"""
display.py
==========
Pretty terminal output: coloured, well-formatted tables and banners.
"""

import os
import shutil
from datetime import datetime, timezone

from colorama import Fore, Style, init as colorama_init
from tabulate import tabulate

colorama_init(autoreset=True)


# ---------------------------------------------------------------------- #
# Formatting helpers                                                     #
# ---------------------------------------------------------------------- #
def fmt_currency(value, vs_currency: str = "usd") -> str:
    if value is None:
        return "N/A"
    symbol = {"usd": "$", "eur": "€", "gbp": "£", "jpy": "¥", "inr": "₹"}.get(
        vs_currency.lower(), ""
    )
    if abs(value) >= 1:
        return f"{symbol}{value:,.2f}"
    return f"{symbol}{value:,.6f}"


def fmt_big(value) -> str:
    if value is None:
        return "N/A"
    for unit in ("", "K", "M", "B", "T"):
        if abs(value) < 1000:
            return f"{value:,.2f}{unit}"
        value /= 1000
    return f"{value:,.2f}P"


def fmt_change(pct) -> str:
    if pct is None:
        return "N/A"
    arrow = "▲" if pct >= 0 else "▼"
    colour = Fore.GREEN if pct >= 0 else Fore.RED
    return f"{colour}{arrow} {pct:+.2f}%{Style.RESET_ALL}"


def fmt_time(ts) -> str:
    if not ts:
        return "N/A"
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%H:%M:%S UTC")


# ---------------------------------------------------------------------- #
# Screen helpers                                                         #
# ---------------------------------------------------------------------- #
def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def banner(vs_currency: str, refresh: int | None = None) -> None:
    width = min(shutil.get_terminal_size((80, 20)).columns, 90)
    title = "🚀  LIVE CRYPTOCURRENCY PRICE TRACKER  🚀"
    print(Fore.CYAN + "═" * width)
    print(Fore.YELLOW + Style.BRIGHT + title.center(width))
    sub = f"Quoted in {vs_currency.upper()}"
    if refresh:
        sub += f"   •   Auto-refresh every {refresh}s"
    sub += f"   •   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    print(Fore.WHITE + sub.center(width))
    print(Fore.CYAN + "═" * width + Style.RESET_ALL)


# ---------------------------------------------------------------------- #
# Tables                                                                 #
# ---------------------------------------------------------------------- #
def render_prices(
    prices: dict,
    coin_meta: dict,
    vs_currency: str,
    previous: dict | None = None,
    alerts: dict | None = None,
) -> None:
    """
    Render a coloured price table.

    coin_meta:  { coin_id: {"symbol": "btc", "name": "Bitcoin"}, ... }
    previous:   last snapshot, used to show tick direction
    alerts:     { coin_id: {"above": float, "below": float}, ... }
    """
    alerts = alerts or {}
    rows = []
    triggered = []

    for coin_id, data in prices.items():
        meta = coin_meta.get(coin_id, {})
        name = meta.get("name", coin_id).title()
        symbol = (meta.get("symbol") or "").upper()
        price = data.get("price")

        tick = ""
        if previous and coin_id in previous and previous[coin_id].get("price") is not None and price is not None:
            old = previous[coin_id]["price"]
            if price > old:
                tick = Fore.GREEN + "↑" + Style.RESET_ALL
            elif price < old:
                tick = Fore.RED + "↓" + Style.RESET_ALL
            else:
                tick = "•"

        # Alert check
        rule = alerts.get(coin_id, {})
        if price is not None:
            if rule.get("above") is not None and price >= rule["above"]:
                triggered.append(f"🔔 {name} reached {fmt_currency(price, vs_currency)} (≥ {fmt_currency(rule['above'], vs_currency)})")
            if rule.get("below") is not None and price <= rule["below"]:
                triggered.append(f"🔔 {name} dropped to {fmt_currency(price, vs_currency)} (≤ {fmt_currency(rule['below'], vs_currency)})")

        rows.append(
            [
                f"{name} ({symbol})",
                f"{fmt_currency(price, vs_currency)} {tick}",
                fmt_change(data.get("change_24h")),
                fmt_big(data.get("market_cap")),
                fmt_big(data.get("volume_24h")),
                fmt_time(data.get("last_updated")),
            ]
        )

    headers = [
        Fore.CYAN + "Coin" + Style.RESET_ALL,
        Fore.CYAN + f"Price ({vs_currency.upper()})" + Style.RESET_ALL,
        Fore.CYAN + "24h Change" + Style.RESET_ALL,
        Fore.CYAN + "Market Cap" + Style.RESET_ALL,
        Fore.CYAN + "24h Volume" + Style.RESET_ALL,
        Fore.CYAN + "Updated" + Style.RESET_ALL,
    ]
    print(tabulate(rows, headers=headers, tablefmt="fancy_grid", stralign="left"))

    for msg in triggered:
        print(Fore.YELLOW + Style.BRIGHT + msg + Style.RESET_ALL)


def info(msg: str) -> None:
    print(Fore.CYAN + "ℹ  " + msg + Style.RESET_ALL)


def success(msg: str) -> None:
    print(Fore.GREEN + "✔  " + msg + Style.RESET_ALL)


def warn(msg: str) -> None:
    print(Fore.YELLOW + "⚠  " + msg + Style.RESET_ALL)


def error(msg: str) -> None:
    print(Fore.RED + "✖  " + msg + Style.RESET_ALL)