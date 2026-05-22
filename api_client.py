"""
api_client.py
=============
Handles all communication with the CoinGecko public API.

CoinGecko is used because it requires no API key for basic endpoints
and provides reliable real-time market data.

Docs: https://www.coingecko.com/en/api/documentation
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import logging

logger = logging.getLogger(__name__)


class CoinGeckoAPI:
    """A lightweight wrapper around the CoinGecko REST API."""

    BASE_URL = "https://api.coingecko.com/api/v3"
    DEFAULT_TIMEOUT = 10  # seconds

    def __init__(self, timeout: int = DEFAULT_TIMEOUT):
        self.timeout = timeout
        self.session = self._build_session()

    @staticmethod
    def _build_session() -> requests.Session:
        """Build a requests.Session with automatic retries on transient errors."""
        session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=1.0,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        session.mount("https://", HTTPAdapter(max_retries=retries))
        session.headers.update({"Accept": "application/json"})
        return session

    # ------------------------------------------------------------------ #
    # Public endpoints                                                   #
    # ------------------------------------------------------------------ #
    def ping(self) -> bool:
        """Check whether the API is reachable."""
        try:
            r = self.session.get(f"{self.BASE_URL}/ping", timeout=self.timeout)
            r.raise_for_status()
            return True
        except requests.RequestException as exc:
            logger.error("API ping failed: %s", exc)
            return False

    def get_supported_vs_currencies(self) -> list[str]:
        """Return the list of fiat/crypto currencies prices can be quoted in."""
        try:
            r = self.session.get(
                f"{self.BASE_URL}/simple/supported_vs_currencies",
                timeout=self.timeout,
            )
            r.raise_for_status()
            return r.json()
        except requests.RequestException as exc:
            logger.error("Failed to load vs_currencies: %s", exc)
            return ["usd", "eur", "gbp", "jpy", "inr", "btc"]

    def get_coin_list(self) -> list[dict]:
        """Return the full list of coins supported by CoinGecko (id, symbol, name)."""
        try:
            r = self.session.get(f"{self.BASE_URL}/coins/list", timeout=30)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as exc:
            logger.error("Failed to load coin list: %s", exc)
            return []

    def get_prices(self, coin_ids: list[str], vs_currency: str = "usd") -> dict:
        """
        Fetch current prices for a list of coins.

        Returns a dict keyed by coin id:
            {
                "bitcoin": {
                    "price": 67234.12,
                    "market_cap": 1320000000000,
                    "volume_24h": 28000000000,
                    "change_24h": 2.31,
                    "last_updated": 1700000000
                },
                ...
            }
        """
        if not coin_ids:
            return {}

        params = {
            "ids": ",".join(coin_ids),
            "vs_currencies": vs_currency,
            "include_market_cap": "true",
            "include_24hr_vol": "true",
            "include_24hr_change": "true",
            "include_last_updated_at": "true",
        }
        try:
            r = self.session.get(
                f"{self.BASE_URL}/simple/price",
                params=params,
                timeout=self.timeout,
            )
            r.raise_for_status()
            raw = r.json()
        except requests.RequestException as exc:
            logger.error("Price fetch failed: %s", exc)
            raise APIError(f"Could not fetch prices: {exc}") from exc

        vs = vs_currency.lower()
        normalised = {}
        for coin_id, payload in raw.items():
            normalised[coin_id] = {
                "price": payload.get(vs),
                "market_cap": payload.get(f"{vs}_market_cap"),
                "volume_24h": payload.get(f"{vs}_24h_vol"),
                "change_24h": payload.get(f"{vs}_24h_change"),
                "last_updated": payload.get("last_updated_at"),
            }
        return normalised

    def get_market_chart(
        self, coin_id: str, vs_currency: str = "usd", days: int = 7
    ) -> list[tuple[int, float]]:
        """
        Return historical price points: [(timestamp_ms, price), ...]
        Used by the trend-graph bonus feature.
        """
        try:
            r = self.session.get(
                f"{self.BASE_URL}/coins/{coin_id}/market_chart",
                params={"vs_currency": vs_currency, "days": days},
                timeout=self.timeout,
            )
            r.raise_for_status()
            return r.json().get("prices", [])
        except requests.RequestException as exc:
            logger.error("Market chart fetch failed: %s", exc)
            raise APIError(f"Could not fetch chart for {coin_id}: {exc}") from exc


class APIError(Exception):
    """Raised when the CoinGecko API cannot fulfil a request."""