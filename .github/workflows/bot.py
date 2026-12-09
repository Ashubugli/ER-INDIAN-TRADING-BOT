
import os
import time
import hmac
import hashlib
import requests
from urllib.parse import urlencode

API_KEY = os.getenv("BINANCE_API_KEY")
SECRET_KEY = os.getenv("BINANCE_SECRET_KEY")

BASE_URL = "https://testnet.binance.vision"

def get_price():
    url = BASE_URL + "/api/v3/ticker/price"
    response = requests.get(
        url,
        params={"symbol": "BTCUSDT"},
        timeout=15
    )
    response.raise_for_status()
    data = response.json()
    print("BTC/USDT Price:", data["price"])

def check_account():
    if not API_KEY or not SECRET_KEY:
        raise ValueError("API keys are missing!")

    params = {
        "timestamp": int(time.time() * 1000),
        "recvWindow": 5000
    }

    query = urlencode(params)
    signature = hmac.new(
        SECRET_KEY.encode(),
        query.encode(),
        hashlib.sha256
    ).hexdigest()

    params["signature"] = signature

    headers = {"X-MBX-APIKEY": API_KEY}

    response = requests.get(
        BASE_URL + "/api/v3/account",
        params=params,
        headers=headers,
        timeout=15
    )
    response.raise_for_status()

    data = response.json()
    print("Testnet Account Connected!")

    for balance in data["balances"]:
        if float(balance["free"]) > 0:
            print(balance["asset"], balance["free"])

if __name__ == "__main__":
    try:
        print("Crypto Trading Bot Started")
        get_price()
        check_account()
        print("Bot Check Completed Successfully")
    except Exception as error:
        print("Bot Error:", error)
        raise
      
