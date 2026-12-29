"""Restricted Binance Spot Testnet client. Never targets production endpoints."""
import hashlib
import hmac
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation

BASE_URL = "https://testnet.binance.vision"


class BinanceTestnetError(RuntimeError):
    """A safe-to-display Testnet API error."""


def _signed_request(path, parameters, api_key, api_secret, method,
                    opener=urllib.request.urlopen, now_ms=None):
    params = dict(parameters)
    params["timestamp"] = (now_ms or (lambda: int(time.time() * 1000)))()
    params["recvWindow"] = 5000
    query = urllib.parse.urlencode(params)
    signature = hmac.new(
        api_secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    request = urllib.request.Request(
        f"{BASE_URL}{path}?{query}&signature={signature}",
        headers={"X-MBX-APIKEY": api_key},
        method=method,
    )
    try:
        with opener(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            message = json.loads(body).get("msg", body)
        except (json.JSONDecodeError, AttributeError):
            message = body
        raise BinanceTestnetError(
            f"Binance Testnet returned HTTP {error.code}: {message}"
        ) from error


def account_info(api_key, api_secret, **kwargs):
    return _signed_request(
        "/api/v3/account", {}, api_key, api_secret, "GET", **kwargs
    )


def validate_market_order(symbol, side, quantity, api_key, api_secret, **kwargs):
    if not re.fullmatch(r"[A-Z0-9]{5,20}", symbol):
        raise ValueError("Use a valid uppercase market symbol such as BTCUSDT.")
    if side not in {"BUY", "SELL"}:
        raise ValueError("Order side must be BUY or SELL.")
    try:
        amount = Decimal(str(quantity))
    except (InvalidOperation, ValueError):
        raise ValueError("Quantity must be a positive number.") from None
    if not amount.is_finite() or amount <= 0:
        raise ValueError("Quantity must be a positive number.")

    return _signed_request(
        "/api/v3/order/test",
        {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": format(amount, "f"),
        },
        api_key,
        api_secret,
        "POST",
        **kwargs,
    )
