# 🐍 Live Cryptocurrency Price Tracker

A clean, modular, real-time cryptocurrency tracker written in pure Python.
Built on the free public **CoinGecko API** (no API key required).

## ✨ Features

### Core (required)
- 📡 Live prices via CoinGecko REST API
- 📊 Multi-coin watchlist (persisted to `data/watchlist.json`)
- 🔁 Auto-refresh in the terminal at a configurable interval
- 💱 Multiple fiat / crypto quote currencies (USD, EUR, GBP, INR, JPY, BTC, …)
- 🛡️ Robust error handling (timeouts, retries, validation, friendly messages)
- 📋 Coloured, formatted table output (`tabulate` + `colorama`)
- 🧩 Clean, modular architecture (5 single-responsibility modules)

### Bonus
- 📈 Price-trend graph via `matplotlib` (PNG, 1 / 7 / 14 / 30 / 90 / 365 days)
- 🔔 Per-coin price alerts (above / below thresholds)
- 💾 Automatic CSV price-history logging (`data/price_history.csv`)
- ⬆️⬇️ Tick indicators showing price movement since the previous refresh
- 🔎 Symbol / name / id resolution (type `btc`, `bitcoin`, or `Bitcoin`)
- 📜 Rotating log file in `logs/tracker.log`

## 🗂️ Project structure
```
crypto_tracker/
├── api_client.py     # CoinGecko REST wrapper with retries
├── storage.py        # Watchlist JSON + price-history CSV
├── display.py        # Coloured banner + tables + formatters
├── chart.py          # matplotlib trend graph (bonus)
├── tracker.py        # Main app + interactive menu
├── requirements.txt
├── data/             # Generated: watchlist, CSV history, charts
└── logs/             # Generated: rotating logfile
```

## ▶️ Quick start
```bash
pip install -r requirements.txt
python tracker.py
```

## 🎛️ Menu
```
[1] View current prices
[2] Start live auto-refresh
[3] Add cryptocurrency to watchlist
[4] Remove cryptocurrency from watchlist
[5] Change quote currency (USD/EUR/INR/...)
[6] Change refresh interval
[7] Set price alert
[8] Show price trend graph (matplotlib)
[9] Show price-history CSV path
[0] Exit
```

## 🧠 Design notes
* **API layer (`api_client.py`)** isolates all HTTP concerns and uses
  `urllib3.Retry` to transparently retry on `429/5xx` responses.
* **Storage layer (`storage.py`)** keeps persistence (watchlist + CSV)
  completely decoupled from the UI.
* **Presentation layer (`display.py`)** is the only module that knows
  about terminal colours — easy to swap for a GUI later.
* **Application layer (`tracker.py`)** glues everything together via the
  `CryptoTracker` class and the menu loop.

## 🔌 API
- **CoinGecko** — `https://api.coingecko.com/api/v3` — free, no key.
  Endpoints used: `/ping`, `/coins/list`, `/simple/price`,
  `/simple/supported_vs_currencies`, `/coins/{id}/market_chart`.