"""
chart.py
========
Bonus feature: render a price-trend graph for any coin using matplotlib.
The chart is saved as a PNG inside ./data/ and the file path is returned.
"""

from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")     # headless-safe; no GUI required
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

OUT_DIR = Path(__file__).parent / "data"
OUT_DIR.mkdir(exist_ok=True)


def plot_trend(
    coin_id: str,
    coin_name: str,
    vs_currency: str,
    points: list[list],
    days: int,
) -> str:
    """
    points: list of [timestamp_ms, price]
    Returns the absolute path to the saved PNG.
    """
    times = [datetime.fromtimestamp(p[0] / 1000, tz=timezone.utc) for p in points]
    prices = [p[1] for p in points]

    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.plot(times, prices, linewidth=2, color="#2e86de")
    ax.fill_between(times, prices, min(prices), alpha=0.15, color="#2e86de")

    # Min / max markers
    pmin, pmax = min(prices), max(prices)
    tmin = times[prices.index(pmin)]
    tmax = times[prices.index(pmax)]
    ax.scatter([tmax], [pmax], color="green", zorder=5, label=f"High: {pmax:,.2f}")
    ax.scatter([tmin], [pmin], color="red", zorder=5, label=f"Low: {pmin:,.2f}")

    ax.set_title(f"{coin_name} — last {days} day(s) ({vs_currency.upper()})", fontsize=14, fontweight="bold")
    ax.set_xlabel("Date / Time (UTC)")
    ax.set_ylabel(f"Price ({vs_currency.upper()})")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best")

    locator = mdates.AutoDateLocator()
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))

    fig.autofmt_xdate()
    fig.tight_layout()

    out = OUT_DIR / f"{coin_id}_{days}d.png"
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return str(out.resolve())