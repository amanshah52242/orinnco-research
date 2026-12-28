from core.country_pricing import format_price, minor_units, plan_price


def test_minor_units_for_common_currency_exponents():
    assert minor_units(99, "INR") == 9900
    assert minor_units(1001, "INR") == 100100
    assert minor_units(1111, "INR") == 111100
    assert minor_units(2.99, "USD") == 299
    assert minor_units(399, "JPY") == 399
    assert minor_units(1.234, "KWD") == 1234


def test_fixed_market_prices_are_used_without_changing_india():
    lk = {"country": "LK", "currency": "LKR", "rate": 1.0}
    india = {"country": "IN", "currency": "INR", "rate": 1.0}
    assert plan_price(1001, lk) == 399
    assert plan_price(1111, lk) == 599
    assert plan_price(1001, india) == 1001
    assert plan_price(1111, india) == 1111


def test_format_price_includes_currency_symbol():
    assert format_price(399, "LKR").startswith("Rs")
    assert format_price(2.99, "USD") == "$2.99"


def test_forwarded_ip_uses_proxy_appended_client_hop_not_spoofed_first_value():
    from core.country_pricing import extract_public_ip

    headers = {"X-Forwarded-For": "198.51.100.77, 203.0.113.18, 8.8.8.8"}
    assert extract_public_ip(headers) == "8.8.8.8"


def test_forwarded_ip_rejects_private_addresses():
    from core.country_pricing import extract_public_ip

    assert extract_public_ip({"X-Real-IP": "10.0.0.5", "X-Forwarded-For": "192.168.1.2"}) == ""
