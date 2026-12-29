from core import billing, country_pricing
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
    # At a test FX rate of 1.0, the INR list prices are rounded to the nearest LKR 10.
    assert plan_price(1001, lk, "student") == 1010
    assert plan_price(1111, lk, "researcher") == 1120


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



def test_disabled_foreign_currency_keeps_foreign_country_for_price_tier(monkeypatch):
    from core import country_pricing

    monkeypatch.setattr(country_pricing.st, "session_state", {"pricing_country_hint": "US"})
    monkeypatch.setattr(country_pricing, "_client_ip", lambda: "")
    monkeypatch.setattr(country_pricing, "foreign_currency_enabled", lambda: False)
    context = country_pricing.pricing_context()
    assert context == {"country": "US", "currency": "INR", "rate": 1.0}


def test_fx_failure_keeps_foreign_country_and_falls_back_to_inr(monkeypatch):
    from core import country_pricing

    monkeypatch.setattr(country_pricing.st, "session_state", {"pricing_country_hint": "GB"})
    monkeypatch.setattr(country_pricing, "_client_ip", lambda: "")
    monkeypatch.setattr(country_pricing, "foreign_currency_enabled", lambda: True)
    monkeypatch.setattr(country_pricing, "_fx_rates", lambda: (_ for _ in ()).throw(RuntimeError("FX unavailable")))
    context = country_pricing.pricing_context()
    assert context == {"country": "GB", "currency": "INR", "rate": 1.0}


class _Reply:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        if self.data is None:
            raise RuntimeError("429")

    def json(self):
        return self.data


def _visitor(monkeypatch, ip, zone, ipapi=None, country_is=None):
    country_pricing._lookup_country.clear()
    monkeypatch.setattr(country_pricing, "_client_ip", lambda: ip)
    monkeypatch.setattr(country_pricing, "_browser_timezone", lambda: zone)
    monkeypatch.setattr(country_pricing, "_fx_rates", lambda: {"USD": 0.0117, "LKR": 3.5})
    monkeypatch.setattr(country_pricing.requests, "get",
                        lambda url, timeout: _Reply(ipapi if "ipapi" in url else country_is))
    context = country_pricing.pricing_context()
    country_pricing._lookup_country.clear()
    return context["country"], context["currency"], billing.local_plan_price("student_year", context)


def test_a_failed_lookup_never_gives_a_foreigner_the_indian_price(monkeypatch):
    india = billing.PLANS["student_year"]["price"]
    world = 1082  # the list price plus the card fee and exchange cost
    assert _visitor(monkeypatch, "8.8.8.8", "America/New_York")[2] == world            # both services down
    assert _visitor(monkeypatch, "", "Asia/Colombo")[2] == world                       # no address at all
    assert _visitor(monkeypatch, "8.8.8.8", "Asia/Calcutta") == ("IN", "INR", india)   # an Indian student is not overcharged
    assert _visitor(monkeypatch, "8.8.8.8", "Asia/Calcutta", {"country_code": "LK", "currency": "LKR"})[:2] == ("LK", "LKR")
    country, currency, price = _visitor(monkeypatch, "8.8.8.8", "", None, {"country": "US"})  # the second service answers
    assert (country, currency) == ("US", "USD") and price / 0.0117 >= world


def test_after_card_fees_the_list_price_is_still_received():
    """3% + 18% GST on a foreign card; a little is left over for the currency exchange."""
    for plan in ("student_year", "researcher_year"):
        for country, currency, rate in (("LK", "LKR", 3.5), ("US", "USD", 0.0117), ("KW", "KWD", 0.0036), ("JP", "JPY", 1.8), ("XX", "INR", 1.0)):
            price = billing.local_plan_price(plan, {"country": country, "currency": currency, "rate": rate})
            assert price / rate * (1 - 0.0354) >= billing.PLANS[plan]["price"] * 1.03
