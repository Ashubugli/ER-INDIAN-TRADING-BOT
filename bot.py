
from strategy import trading_signal

def main():
    print("ER INDIAN TRADING BOT")
    print("PAPER TRADING MODE")
    print("No real orders will be placed.")

    prices = get_market_data()
rsi = calculate_rsi(prices)

print("BTC/USDT Live RSI:", round(rsi, 2))

signal = trading_signal(rsi)
print("Trading Signal:", signal)

    for rsi in test_rsi_values:
        signal = trading_signal(rsi)
        print(f"RSI: {rsi} | Signal: {signal} | Simulation only")

    print("Paper trading test completed.")

if __name__ == "__main__":
    main()
from market_data import get_market_data, calculate_rsi
