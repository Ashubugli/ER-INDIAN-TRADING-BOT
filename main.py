"""Safe Binance Spot testnet RSI bot. Never points at the live exchange."""
import logging
import os
import time
from decimal import Decimal, ROUND_DOWN

from binance.client import Client
from binance.exceptions import BinanceAPIException

from config import (
    API_KEY, API_SECRET, DRY_RUN, MAX_QUOTE_PER_TRADE,
    RSI_BUY, RSI_SELL, SYMBOL, TESTNET,
)
from market_data import get_market_data, calculate_rsi
from strategy import trading_signal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("spot-bot")


def make_client():
    if not TESTNET:
        raise RuntimeError("Live trading is disabled. TESTNET must remain true.")
    if not API_KEY or not API_SECRET:
        raise RuntimeError("Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables.")
    return Client(API_KEY, API_SECRET, testnet=True)


def floor_to_step(value, step):
    value_d, step_d = Decimal(str(value)), Decimal(str(step))
    return float((value_d / step_d).to_integral_value(rounding=ROUND_DOWN) * step_d)


def get_filters(client):
    info = client.get_symbol_info(SYMBOL)
    if not info:
        raise RuntimeError(f"Symbol not found: {SYMBOL}")
    filters = {item["filterType"]: item for item in info["filters"]}
    lot = filters["LOT_SIZE"]
    return float(lot["stepSize"]), float(lot["minQty"])


def run_once(client):
    closes = get_market_data(client, SYMBOL)
    rsi = calculate_rsi(closes)
    signal = trading_signal(rsi)
    log.info("%s RSI=%.2f signal=%s last_price=%s", SYMBOL, rsi, signal, closes[-1])

    if signal == "WAIT":
        return

    base_asset = SYMBOL.removesuffix("USDT")
    account = client.get_account()
    balances = {b["asset"]: float(b["free"]) for b in account["balances"]}
    base_free = balances.get(base_asset, 0.0)
    quote_free = balances.get("USDT", 0.0)

    if signal == "BUY":
        if base_free > 0:
            log.info("Already holding %s; skipping another buy.", base_asset)
            return
        spend = min(MAX_QUOTE_PER_TRADE, quote_free)
        if spend < 10:
            log.warning("Available USDT %.2f is below the safe minimum; no buy.", quote_free)
            return
        order = {"symbol": SYMBOL, "side": "BUY", "type": "MARKET", "quoteOrderQty": f"{spend:.2f}"}
    else:
        if base_free <= 0:
            log.info("No %s balance to sell; skipping.", base_asset)
            return
        step, min_qty = get_filters(client)
        quantity = floor_to_step(base_free, step)
        if quantity < min_qty:
            log.info("Balance is below minimum sell quantity; skipping.")
            return
        order = {"symbol": SYMBOL, "side": "SELL", "type": "MARKET", "quantity": f"{quantity:.8f}"}

    if DRY_RUN:
        log.info("DRY_RUN=true; simulated decision only, no order sent: %s", order)
        return

    result = client.create_order(**order)
    log.info("TESTNET ORDER RESULT: %s", result)


def main():
    client = make_client()
    log.info("Starting %s | Binance Spot TESTNET | DRY_RUN=%s", SYMBOL, DRY_RUN)
    while True:
        try:
            run_once(client)
        except (BinanceAPIException, RuntimeError, ValueError) as exc:
            log.exception("Bot cycle failed: %s", exc)
        except Exception:
            log.exception("Unexpected bot error")
        time.sleep(60)


if __name__ == "__main__":
    main()
