"""
tracker.py
==========
The main application class. Orchestrates the API client, storage,
display, alerts, history logging, and the interactive menu loop.
"""

import logging
import sys
import time
from pathlib import Path

from api_client import APIError, CoinGeckoAPI
from display import (
    banner,
    clear_screen,
    error,
    info,
    render_prices,
    success,
    warn,
)
from storage import (
    append_history,
    history_path,
    load_watchlist,
    save_watchlist,
)

LOG_FILE = Path(__file__).parent / "logs" / "tracker.log"
LOG_FILE.parent.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8")],
)
logger = logging.getLogger("tracker")


class CryptoTracker:
    def __init__(self):
        self.api = CoinGeckoAPI()
        self.watchlist: list[str] = load_watchlist()
        self.vs_currency: str = "usd"
        self.refresh_seconds: int = 15
        self.coin_meta: dict[str, dict] = {}     # id -> {symbol, name}
        self.coin_index: dict[str, str] = {}     # symbol/name (lower) -> id
        self.last_prices: dict = {}
        self.alerts: dict[str, dict] = {}        # coin_id -> {"above": x, "below": y}
        self._supported_vs: list[str] = []

    # ------------------------------------------------------------------ #
    # Initialisation                                                     #
    # ------------------------------------------------------------------ #
    def bootstrap(self) -> bool:
        """Verify API connectivity and pre-load the coin index."""
        info("Connecting to CoinGecko ...")
        if not self.api.ping():
            error("CoinGecko API is not reachable. Check your internet connection.")
            return False
        success("API reachable.")

        info("Loading coin index (this happens once) ...")
        coins = self.api.get_coin_list()
        if not coins:
            warn("Could not load full coin list — coin lookup by symbol/name disabled.")
        else:
            for c in coins:
                cid = c["id"]
                self.coin_meta[cid] = {"symbol": c["symbol"], "name": c["name"]}
                self.coin_index[c["symbol"].lower()] = cid
                self.coin_index[c["name"].lower()] = cid
                self.coin_index[cid.lower()] = cid
            success(f"Indexed {len(coins):,} coins.")

        self._supported_vs = self.api.get_supported_vs_currencies()
        return True

    # ------------------------------------------------------------------ #
    # Coin resolution                                                    #
    # ------------------------------------------------------------------ #
    def resolve_coin(self, query: str) -> str | None:
        """Resolve a user query (id, symbol, or name) to a CoinGecko id."""
        if not query:
            return None
        key = query.strip().lower()
        return self.coin_index.get(key)

    # ------------------------------------------------------------------ #
    # Core actions                                                       #
    # ------------------------------------------------------------------ #
    def fetch_and_render(self, log_history: bool = True) -> dict:
        try:
            prices = self.api.get_prices(self.watchlist, self.vs_currency)
        except APIError as exc:
            error(str(exc))
            return {}

        if not prices:
            warn("No price data returned.")
            return {}

        render_prices(
            prices,
            self.coin_meta,
            self.vs_currency,
            previous=self.last_prices,
            alerts=self.alerts,
        )
        if log_history:
            try:
                append_history(prices, self.vs_currency)
            except OSError as exc:
                logger.warning("Could not write history CSV: %s", exc)
        self.last_prices = prices
        return prices

    def view_prices(self) -> None:
        clear_screen()
        banner(self.vs_currency)
        self.fetch_and_render()
        input("\nPress Enter to return to the menu ...")

    def live_refresh(self) -> None:
        info(f"Starting live refresh every {self.refresh_seconds}s. Press Ctrl+C to stop.")
        time.sleep(1)
        try:
            while True:
                clear_screen()
                banner(self.vs_currency, refresh=self.refresh_seconds)
                self.fetch_and_render()
                print("\n(Press Ctrl+C to stop auto-refresh)")
                time.sleep(self.refresh_seconds)
        except KeyboardInterrupt:
            print()
            success("Live refresh stopped.")
            time.sleep(0.6)

    def add_coin(self) -> None:
        q = input("Enter coin name, symbol, or CoinGecko id (e.g. cardano / ada): ").strip()
        if not q:
            warn("No input provided.")
            return
        coin_id = self.resolve_coin(q)
        if not coin_id:
            error(f"'{q}' is not a recognised cryptocurrency.")
            return
        if coin_id in self.watchlist:
            warn(f"{coin_id} is already in your watchlist.")
            return
        self.watchlist.append(coin_id)
        save_watchlist(self.watchlist)
        success(f"Added {self.coin_meta[coin_id]['name']} ({self.coin_meta[coin_id]['symbol'].upper()}).")

    def remove_coin(self) -> None:
        if not self.watchlist:
            warn("Watchlist is empty.")
            return
        print("Current watchlist:")
        for i, cid in enumerate(self.watchlist, 1):
            meta = self.coin_meta.get(cid, {})
            print(f"  {i}. {meta.get('name', cid)} ({(meta.get('symbol') or '').upper()})")
        choice = input("Enter number or coin id to remove (blank to cancel): ").strip()
        if not choice:
            return
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(self.watchlist):
                removed = self.watchlist.pop(idx)
                save_watchlist(self.watchlist)
                success(f"Removed {removed}.")
                return
        cid = self.resolve_coin(choice)
        if cid and cid in self.watchlist:
            self.watchlist.remove(cid)
            save_watchlist(self.watchlist)
            success(f"Removed {cid}.")
        else:
            error("Not found in watchlist.")

    def change_currency(self) -> None:
        info("Examples: usd, eur, gbp, jpy, inr, btc, eth ...")
        q = input("New quote currency: ").strip().lower()
        if not q:
            return
        if self._supported_vs and q not in self._supported_vs:
            error(f"'{q}' is not supported by CoinGecko.")
            return
        self.vs_currency = q
        success(f"Quote currency set to {q.upper()}.")

    def change_refresh(self) -> None:
        q = input("Refresh interval in seconds (5–600): ").strip()
        if not q.isdigit():
            error("Please enter a whole number.")
            return
        n = int(q)
        if not 5 <= n <= 600:
            error("Out of range (5–600).")
            return
        self.refresh_seconds = n
        success(f"Refresh interval set to {n}s.")

    # ------------------------------------------------------------------ #
    # Bonus: alerts                                                      #
    # ------------------------------------------------------------------ #
    def manage_alerts(self) -> None:
        q = input("Coin to set alert for (name/symbol/id): ").strip()
        coin_id = self.resolve_coin(q)
        if not coin_id:
            error("Coin not recognised.")
            return
        above = input("Alert when price goes ABOVE (blank to skip): ").strip()
        below = input("Alert when price goes BELOW (blank to skip): ").strip()
        rule = {}
        try:
            if above:
                rule["above"] = float(above)
            if below:
                rule["below"] = float(below)
        except ValueError:
            error("Thresholds must be numeric.")
            return
        if not rule:
            self.alerts.pop(coin_id, None)
            info("Alert cleared.")
            return
        self.alerts[coin_id] = rule
        success(f"Alert set for {coin_id}: {rule}")

    # ------------------------------------------------------------------ #
    # Bonus: trend graph                                                 #
    # ------------------------------------------------------------------ #
    def trend_graph(self) -> None:
        q = input("Coin to chart (name/symbol/id): ").strip()
        coin_id = self.resolve_coin(q)
        if not coin_id:
            error("Coin not recognised.")
            return
        days_q = input("How many days of history? (1, 7, 14, 30, 90, 365) [7]: ").strip() or "7"
        if not days_q.isdigit():
            error("Days must be a whole number.")
            return
        days = int(days_q)

        try:
            from chart import plot_trend
        except ImportError as exc:
            error(f"matplotlib not available: {exc}")
            return

        info("Fetching historical data ...")
        try:
            points = self.api.get_market_chart(coin_id, self.vs_currency, days=days)
        except APIError as exc:
            error(str(exc))
            return
        if not points:
            warn("No historical data returned.")
            return

        out = plot_trend(
            coin_id=coin_id,
            coin_name=self.coin_meta.get(coin_id, {}).get("name", coin_id).title(),
            vs_currency=self.vs_currency,
            points=points,
            days=days,
        )
        success(f"Chart saved to: {out}")

    # ------------------------------------------------------------------ #
    # Menu                                                               #
    # ------------------------------------------------------------------ #
    def show_menu(self) -> None:
        clear_screen()
        banner(self.vs_currency, refresh=self.refresh_seconds)
        print(
            "\n"
            "  [1] View current prices\n"
            "  [2] Start live auto-refresh\n"
            "  [3] Add cryptocurrency to watchlist\n"
            "  [4] Remove cryptocurrency from watchlist\n"
            "  [5] Change quote currency (USD/EUR/INR/...)\n"
            "  [6] Change refresh interval\n"
            "  [7] Set price alert\n"
            "  [8] Show price trend graph (matplotlib)\n"
            "  [9] Show price-history CSV path\n"
            "  [0] Exit\n"
        )

    def menu_loop(self) -> None:
        actions = {
            "1": self.view_prices,
            "2": self.live_refresh,
            "3": self.add_coin,
            "4": self.remove_coin,
            "5": self.change_currency,
            "6": self.change_refresh,
            "7": self.manage_alerts,
            "8": self.trend_graph,
            "9": lambda: info(f"History CSV: {history_path()}"),
        }
        while True:
            try:
                self.show_menu()
                choice = input("Select an option: ").strip()
                if choice == "0":
                    success("Goodbye! 👋")
                    return
                action = actions.get(choice)
                if not action:
                    warn("Invalid choice.")
                    time.sleep(0.8)
                    continue
                action()
                if choice not in {"1", "2"}:
                    input("\nPress Enter to continue ...")
            except KeyboardInterrupt:
                print()
                success("Interrupted by user. Goodbye!")
                return
            except Exception as exc:                              # noqa: BLE001
                logger.exception("Unhandled error in menu loop")
                error(f"Unexpected error: {exc}")
                input("Press Enter to continue ...")


def main() -> int:
    tracker = CryptoTracker()
    if not tracker.bootstrap():
        return 1
    time.sleep(0.8)
    tracker.menu_loop()
    return 0


if __name__ == "__main__":
    sys.exit(main())