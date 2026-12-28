from core.country_pricing import format_price, minor_units, plan_price


def test_minor_units_for_common_currency_exponents():
    assert minor_units(99, "INR") == 9900
    assert minor_units(1001, "INR") == 100100
    assert minor_units(1111, "INR") == 111100
    assert minor_units(2.99, "USD") == 299
    assert minor_units(399, "JPY") == 399
    assert minor_units(1.234, "KWD") == 1234


def test_international_prices_use_inr_equivalent_with_fx_buffer():
    lk = {"country": "LK", "currency": "LKR", "rate": 1.0}
    # At a test FX rate of 1.0, the 18% international buffer is rounded to LKR 10.
    assert plan_price(1001, lk, "student") == 1190
    assert plan_price(1111, lk, "researcher") == 1320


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
