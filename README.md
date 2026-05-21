# Binance Futures Testnet Trading Bot

A structured Python-based command-line application (CLI) to place Market, Limit, and Stop-Limit orders on the Binance Futures Testnet (USDT-M). This repository provides a clean, modular structure, strict parameter validation, dual-logging (clean console and detailed debug file logging), and an interactive wizard mode.

---

## Features

- **Standard Order Types**: Places `MARKET` and `LIMIT` orders.
- **Bonus Order Type**: Full support for `STOP_LIMIT` orders (requires `--price` and `--stop-price`).
- **Interactive CLI UX**: Fallback wizard prompt interface when run without arguments or with `--interactive`.
- **Mock Fallback Mode**: Works out of the box using mock credentials if valid Testnet API keys are not supplied.
- **Robust Network & Signatures**: Performs automated server-timestamp synchronization to prevent clock-drift API errors (`-1021`), and securely signs payloads using HMAC-SHA256.
- **Dual-Logging**:
  - **Console**: Human-readable, colorful summaries of requests, results, and user errors.
  - **File (`trading_bot.log`)**: Fully detailed payloads, headers, response JSON, and exception stack traces for debugging.

---

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance API REST client (signing, request execution, sync)
    orders.py          # Order placement coordinator
    validators.py      # Input validation logic (sides, sizes, bounds)
    logging_config.py  # Logger setup for stdout and trading_bot.log
  cli.py               # Main CLI entrypoint
  .env                 # Active configuration (created on setup)
  .env.example         # Template for environment variables
  requirements.txt     # Python library dependencies
  README.md            # Project documentation
```

---

## Setup Instructions

### 1. Prerequisites
Ensure you have **Python 3.8+** installed. Check your version with:
```bash
python --version
```

### 2. Install Dependencies
Install the required packages (`requests`, `python-dotenv`, and `colorama`) using `pip`:
```bash
pip install -r requirements.txt
```

### 3. Configure API Credentials
Register a free account on the [Binance Futures Testnet](https://testnet.binancefuture.com/) and generate API Keys.

Create a `.env` file in this directory and fill in your keys:
```env
BINANCE_API_KEY=your_actual_testnet_api_key
BINANCE_API_SECRET=your_actual_testnet_api_secret
```

> [!NOTE]
> If `BINANCE_API_KEY` is omitted, empty, or set to `MOCK`, the bot automatically runs in **Mock Mode**, simulating successful orders and logging execution patterns without hitting the actual Binance endpoints.

---

## Running the Bot

The bot supports two modes: **Argument Mode** (for automated scripts) and **Interactive Mode** (for guided manual usage).

### 1. Argument Mode

Provide parameters directly to the command line:

#### Market Order Example (BUY):
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.005
```

#### Limit Order Example (SELL):
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 63000
```

#### Stop-Limit Order Example (BUY):
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.002 --price 64100 --stop-price 64000
```

### 2. Interactive Mode

Simply run the script with **no arguments** (or pass `--interactive`) to launch the guided console wizard:
```bash
python cli.py
```
This mode prompts you for:
- Symbol (Defaults to `BTCUSDT`)
- Side (`BUY` or `SELL`)
- Order Type (`MARKET`, `LIMIT`, or `STOP_LIMIT`)
- Quantity
- Price (if LIMIT or STOP_LIMIT)
- Stop Price (if STOP_LIMIT)

It displays an order confirmation summary and requests approval before execution.

---

## Logging & Auditing

All operations are recorded to `trading_bot.log`. A typical flow is logged as:

```text
2026-05-21 20:09:43,583 [INFO] trading_bot (client.py:33): Initializing client in MOCK MODE (no valid API keys provided). No real orders will be placed.
2026-05-21 20:09:43,586 [INFO] trading_bot (orders.py:31): ⚡ [Order Request] Placing BUY MARKET 0.011 BTCUSDT...
2026-05-21 20:09:43,587 [INFO] trading_bot (client.py:123): PLACING ORDER (MOCKED)...
2026-05-21 20:09:43,587 [DEBUG] trading_bot (client.py:143): Mock Response generated: {'orderId': 1779374383587, 'symbol': 'BTCUSDT', 'status': 'FILLED', ...}
2026-05-21 20:09:43,587 [INFO] trading_bot (orders.py:51): ✅ [Order Response] Success! ID: 1779374383587 | Status: FILLED | Executed Qty: 0.011 | Avg Price: 99.5
```

---

## Assumptions & Rules

1. **Leverage/Margin**: The bot assumes the user's testnet account already has sufficient USDT margin and margin mode configurations set up for the specified symbol.
2. **Order Constraints**: Symbol precision constraints (e.g. step size, tick size) are verified by the Binance server. If an order violates constraints, the API returns a response containing the failure reason, which is caught and printed by the bot.
3. **Good 'Til Cancelled (GTC)**: Limit and Stop-Limit orders default to `timeInForce=GTC` for execution reliability.
