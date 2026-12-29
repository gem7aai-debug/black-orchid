"""Read-only client restricted to Bybit Testnet."""
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api-testnet.bybit.com"
RECV_WINDOW = "5000"


class BybitTestnetError(RuntimeError):
    """A safe-to-display Testnet API error."""


def wallet_balance(api_key, api_secret, *, opener=urllib.request.urlopen, now_ms=None):
    parameters = {"accountType": "UNIFIED"}
    query = urllib.parse.urlencode(parameters)
    timestamp = str((now_ms or (lambda: int(time.time() * 1000)))())
    signature_payload = f"{timestamp}{api_key}{RECV_WINDOW}{query}"
    signature = hmac.new(
        api_secret.encode("utf-8"),
        signature_payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    request = urllib.request.Request(
        f"{BASE_URL}/v5/account/wallet-balance?{query}",
        headers={
            "X-BAPI-API-KEY": api_key,
            "X-BAPI-SIGN": signature,
            "X-BAPI-TIMESTAMP": timestamp,
            "X-BAPI-RECV-WINDOW": RECV_WINDOW,
        },
        method="GET",
    )

    try:
        with opener(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            message = json.loads(body).get("retMsg", body)
        except (json.JSONDecodeError, AttributeError):
            message = body
        raise BybitTestnetError(
            f"Bybit Testnet returned HTTP {error.code}: {message}"
        ) from error

    if data.get("retCode") != 0:
        raise BybitTestnetError(
            f"Bybit Testnet returned code {data.get('retCode')}: "
            f"{data.get('retMsg', 'Unknown API error')}"
        )
    return data
