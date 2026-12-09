
from market_data import get_market_data, calculate_rsi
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

    test_rsi_values = [25, 35, 50, 65, 75]

    for test_rsi in test_rsi_values:
        signal = trading_signal(test_rsi)
        print(f"RSI: {test_rsi} | Signal: {signal} | Simulation only")

    print("Paper trading test completed.")

if __name__ == "__main__":
    main()
