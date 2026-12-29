import hashlib
import hmac
import urllib.parse

import pytest

from binance_testnet import (
    BASE_URL,
    account_info,
    validate_market_order,
)


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return b'{"balances": []}'


def test_signed_account_request_targets_testnet_and_signs_query():
    captured = {}

    def fake_open(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    result = account_info(
        "test-key", "test-secret", opener=fake_open, now_ms=lambda: 1234
    )

    request = captured["request"]
    query = urllib.parse.urlparse(request.full_url).query
    parameters = urllib.parse.parse_qs(query)
    signature = parameters.pop("signature")[0]
    unsigned_query = urllib.parse.urlencode(
        [(key, value) for key, values in parameters.items() for value in values]
    )
    expected_signature = hmac.new(
        b"test-secret", unsigned_query.encode(), hashlib.sha256
    ).hexdigest()

    assert result == {"balances": []}
    assert request.full_url.startswith(BASE_URL + "/api/v3/account?")
    headers = {key.lower(): value for key, value in request.header_items()}
    assert headers["x-mbx-apikey"] == "test-key"
    assert signature == expected_signature
    assert captured["timeout"] == 10


def test_test_order_uses_non_executing_testnet_endpoint():
    captured = {}

    def fake_open(request, timeout):
        captured["request"] = request
        return FakeResponse()

    validate_market_order(
        "BTCUSDT", "BUY", "0.001", "test-key", "test-secret",
        opener=fake_open, now_ms=lambda: 1234,
    )

    request = captured["request"]
    parameters = urllib.parse.parse_qs(urllib.parse.urlparse(request.full_url).query)
    assert request.full_url.startswith(BASE_URL + "/api/v3/order/test?")
    assert request.get_method() == "POST"
    assert parameters["symbol"] == ["BTCUSDT"]
    assert parameters["side"] == ["BUY"]
    assert parameters["type"] == ["MARKET"]
    assert parameters["quantity"] == ["0.001"]


@pytest.mark.parametrize("quantity", [0, -1, "NaN", "Infinity", "invalid"])
def test_test_order_rejects_non_positive_or_non_finite_quantities(quantity):
    with pytest.raises(ValueError, match="positive number"):
        validate_market_order("BTCUSDT", "BUY", quantity, "key", "secret")
