from core.country_pricing import format_price, minor_units, plan_price


def test_minor_units_for_common_currency_exponents():
    assert minor_units(99, "INR") == 9900
    assert minor_units(2.99, "USD") == 299
    assert minor_units(399, "JPY") == 399
    assert minor_units(1.234, "KWD") == 1234


def test_fixed_market_prices_are_used_without_changing_india():
    lk = {"country": "LK", "currency": "LKR", "rate": 1.0}
    india = {"country": "IN", "currency": "INR", "rate": 1.0}
    assert plan_price(99, lk) == 399
    assert plan_price(149, lk) == 599
    assert plan_price(99, india) == 99


def test_format_price_includes_currency_symbol():
    assert format_price(399, "LKR").startswith("Rs")
    assert format_price(2.99, "USD") == "$2.99"
