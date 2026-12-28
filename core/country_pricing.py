"""Country-aware display and server-side pricing for ORINNCO.

Prices are based on the INR list price, converted using a cached reference FX rate,
then uplifted to protect against FX movement and international payment costs.
India prices remain exactly as configured in PLANS.
"""
import ipaddress
import math
import os
import time

import requests
import streamlit as st

# ISO-3166 country code -> ISO-4217 currency. Unmapped/unsupported locations safely use INR.
COUNTRY_CURRENCY = {
    "IN": "INR", "LK": "LKR", "BD": "BDT", "PK": "PKR", "NP": "NPR",
    "US": "USD", "CA": "CAD", "GB": "GBP", "IE": "EUR", "DE": "EUR",
    "FR": "EUR", "IT": "EUR", "ES": "EUR", "PT": "EUR", "NL": "EUR",
    "BE": "EUR", "AT": "EUR", "FI": "EUR", "GR": "EUR", "CY": "EUR",
    "MT": "EUR", "LU": "EUR", "SK": "EUR", "SI": "EUR", "EE": "EUR",
    "LV": "EUR", "LT": "EUR", "AU": "AUD", "NZ": "NZD", "SG": "SGD",
    "AE": "AED", "SA": "SAR", "QA": "QAR", "KW": "KWD", "BH": "BHD",
    "OM": "OMR", "JP": "JPY", "KR": "KRW", "CN": "CNY", "HK": "HKD",
    "MO": "MOP", "TW": "TWD", "MY": "MYR", "TH": "THB", "ID": "IDR",
    "PH": "PHP", "VN": "VND", "KH": "KHR", "MM": "MMK", "TR": "TRY",
    "CH": "CHF", "NO": "NOK", "SE": "SEK", "DK": "DKK", "IS": "ISK",
    "PL": "PLN", "CZ": "CZK", "HU": "HUF", "RO": "RON", "BG": "BGN",
    "HR": "EUR", "RS": "RSD", "UA": "UAH", "GE": "GEL", "AM": "AMD",
    "AZ": "AZN", "IL": "ILS", "ZA": "ZAR", "NG": "NGN", "KE": "KES",
    "GH": "GHS", "EG": "EGP", "MA": "MAD", "TN": "TND", "MU": "MUR",
    "BR": "BRL", "MX": "MXN", "AR": "ARS", "CL": "CLP", "CO": "COP",
    "PE": "PEN", "CR": "CRC", "UY": "UYU", "JM": "JMD", "TT": "TTD",
    "DO": "DOP", "PA": "USD", "EC": "USD", "SV": "USD",
}

# Razorpay Payment Links-supported currencies. Keep this allowlist conservative;
# if a country's native currency is not enabled for Payment Links, fall back to INR.
SUPPORTED_CURRENCIES = set("""
AED ALL AMD AUD AWG AZN BAM BBD BDT BGN BHD BIF BMD BND BOB BRL BSD
BTN BWP BZD CAD CHF CLP CNY COP CRC CUP CVE CZK DJF DKK DOP DZD EGP
ETB EUR FJD GBP GEL GHS GIP GMD GNF GTQ HKD HNL HRK HUF IDR ILS INR
ISK JMD JOD JPY KES KGS KHR KMF KRW KWD KYD KZT LAK LBP LKR LRD
LSL MAD MDL MGA MKD MMK MNT MOP MUR MVR MWK MXN MYR MZN NAD NGN
NIO NOK NPR NZD OMR PAB PEN PGK PHP PKR PLN PYG QAR RON RSD RUB
RWF SAR SBD SCR SEK SGD SLL SOS SRD STN SVC SZL THB TJS TND TOP
TRY TTD TWD TZS UAH UGX USD UYU UZS VND VUV WST XAF XCD XOF XPF
YER ZAR ZMW
""".split())

SYMBOLS = {
    "INR": "₹", "LKR": "Rs", "BDT": "৳", "PKR": "Rs", "NPR": "रु",
    "USD": "$", "CAD": "C$", "GBP": "£", "EUR": "€", "AUD": "A$",
    "NZD": "NZ$", "SGD": "S$", "AED": "د.إ", "SAR": "ر.س",
    "QAR": "ر.ق", "KWD": "KD", "BHD": "BD", "OMR": "ر.ع.",
    "JPY": "¥", "KRW": "₩", "CNY": "¥", "HKD": "HK$", "TWD": "NT$",
    "MYR": "RM", "THB": "฿", "IDR": "Rp", "PHP": "₱", "VND": "₫",
    "TRY": "₺", "CHF": "CHF", "NOK": "kr", "SEK": "kr", "DKK": "kr",
    "PLN": "zł", "CZK": "Kč", "HUF": "Ft", "ZAR": "R", "NGN": "₦",
    "KES": "KSh", "GHS": "GH₵", "EGP": "E£", "BRL": "R$", "MXN": "Mex$",
    "ARS": "AR$", "CLP": "CL$", "COP": "COL$", "PEN": "S/",
}
ZERO_DECIMAL = {"BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW", "PYG", "RWF", "UGX", "VND", "VUV", "XAF", "XOF", "XPF"}
THREE_DECIMAL = {"BHD", "JOD", "KWD", "OMR", "TND"}

# Country-specific student price overrides are deliberately set as local market prices,
# not raw FX conversions. Researcher is proportionally priced; College uses student rate/seat.
LOCAL_STUDENT_PRICES = {
    "LK": 399, "BD": 349, "US": 2.99, "GB": 2.49, "CA": 3.99, "AU": 4.49,
    "NZ": 4.49, "SG": 3.99, "AE": 9.99, "SA": 9.99, "PK": 799, "NP": 399,
    "MY": 9.99, "PH": 149, "ID": 29900, "TH": 99, "JP": 399, "KR": 3990,
    "ZA": 49, "NG": 1999, "KE": 399, "GH": 39, "BR": 14.99, "MX": 49,
    "CH": 2.99, "NO": 29, "SE": 29, "DK": 19, "TR": 99, "EG": 199,
}
LOCAL_RESEARCHER_PRICES = {
    "LK": 599, "BD": 599, "US": 4.99, "GB": 3.99, "CA": 5.99, "AU": 6.99,
    "NZ": 6.99, "SG": 5.99, "AE": 14.99, "SA": 14.99, "PK": 1199, "NP": 599,
    "MY": 19.99, "PH": 249, "ID": 49900, "TH": 149, "JP": 599, "KR": 5990,
    "ZA": 79, "NG": 2999, "KE": 599, "GH": 59, "BR": 24.99, "MX": 79,
    "CH": 4.99, "NO": 49, "SE": 49, "DK": 29, "TR": 149, "EG": 299,
}

@st.cache_data(ttl=21600, show_spinner=False)
def _fx_rates():
    response = requests.get("https://open.er-api.com/v6/latest/INR", timeout=3.5)
    response.raise_for_status()
    data = response.json()
    if data.get("result") != "success":
        raise RuntimeError("FX rate service unavailable")
    return data.get("rates", {})

def _public_ip(value):
    try:
        parsed = ipaddress.ip_address(str(value or "").strip())
        return str(parsed) if parsed.is_global else ""
    except ValueError:
        return ""


def extract_public_ip(headers):
    """Prefer proxy-overwritten client-IP headers; use the rightmost XFF hop as fallback."""
    for key in ("CF-Connecting-IP", "X-Real-IP"):
        candidate = _public_ip(headers.get(key, ""))
        if candidate:
            return candidate
    forwarded = str(headers.get("X-Forwarded-For", "") or "").split(",")
    for value in reversed(forwarded):
        candidate = _public_ip(value)
        if candidate:
            return candidate
    return ""


def _client_ip():
    try:
        headers = st.context.headers
        client_ip = _public_ip(headers.get("CF-Connecting-IP", ""))
        country_hint = str(headers.get("CF-IPCountry", "")).upper().strip()
        # Trust Cloudflare's country header only when its matching client-IP header
        # is present; otherwise use IP geolocation instead of a client-supplied hint.
        if client_ip and country_hint in COUNTRY_CURRENCY:
            st.session_state["pricing_country_hint"] = country_hint
        else:
            st.session_state.pop("pricing_country_hint", None)
        return client_ip or extract_public_ip(headers)
    except Exception:
        return ""

@st.cache_data(ttl=21600, show_spinner=False)
def _country_for_ip(ip):
    if not ip:
        return "IN", "INR"
    try:
        response = requests.get(f"https://ipapi.co/{ip}/json/", timeout=3.5)
        response.raise_for_status()
        data = response.json()
        code = str(data.get("country_code", "")).upper()
        currency = str(data.get("currency", "")).upper()
        if currency not in SUPPORTED_CURRENCIES:
            currency = COUNTRY_CURRENCY.get(code, "INR")
        if currency not in SUPPORTED_CURRENCIES:
            return "IN", "INR"
        return code or "IN", currency
    except Exception:
        return "IN", "INR"

# If Razorpay refuses a foreign currency (international payments not activated on the
# account), checkout falls back to INR and every price is shown in INR for a few hours.
FOREIGN_CURRENCY_PAUSE_SECONDS = 6 * 3600
INDIA = {"country": "IN", "currency": "INR", "rate": 1.0}


@st.cache_resource(show_spinner=False)
def _foreign_currency_state():
    return {"paused_until": 0.0}


def pause_foreign_currency():
    """Called after Razorpay refused a non-INR payment link: show and charge INR for a while."""
    _foreign_currency_state()["paused_until"] = time.time() + FOREIGN_CURRENCY_PAUSE_SECONDS


def foreign_currency_enabled():
    """Owner switch INTERNATIONAL_PRICING (secret): "false" keeps everyone on INR."""
    value = os.environ.get("INTERNATIONAL_PRICING", "").strip()
    if not value:
        try:
            value = str(st.secrets.get("INTERNATIONAL_PRICING", "")).strip()
        except Exception:
            value = ""
    if value.lower() in ("false", "0", "no", "off"):
        return False
    return time.time() >= _foreign_currency_state()["paused_until"]


def pricing_context():
    """Resolve country/currency on the server; safe INR fallback if lookup or FX fails."""
    if not foreign_currency_enabled():
        return dict(INDIA)
    ip = _client_ip()
    country_hint = st.session_state.get("pricing_country_hint")
    if country_hint:
        country, currency = country_hint, COUNTRY_CURRENCY.get(country_hint, "INR")
    else:
        country, currency = _country_for_ip(ip)
    if currency not in SUPPORTED_CURRENCIES:
        currency = "INR"
        country = "IN"
    rate = 1.0
    if currency != "INR":
        try:
            rate = float(_fx_rates()[currency])
            if not math.isfinite(rate) or rate <= 0:
                raise ValueError("Invalid FX rate")
        except Exception:
            country, currency, rate = "IN", "INR", 1.0
    return {"country": country, "currency": currency, "rate": rate}

def _rounded_local_price(base_inr, country, currency, rate, kind=None):
    if country == "IN" or currency == "INR":
        return int(base_inr)
    # Fixed local market prices for the countries where ORINNCO has selected a launch price.
    # kind = "student" (also the college seat price) or "researcher"; without it, the INR amount decides.
    if kind is None:
        kind = {99: "student", 129: "student", 1001: "student", 149: "researcher", 1111: "researcher"}.get(base_inr)
    if kind == "student" and country in LOCAL_STUDENT_PRICES:
        return LOCAL_STUDENT_PRICES[country]
    if kind == "researcher" and country in LOCAL_RESEARCHER_PRICES:
        return LOCAL_RESEARCHER_PRICES[country]
    # 18% buffer helps cover FX movement, international gateway costs and rounding.
    raw = float(base_inr) * rate * 1.18
    if currency in ZERO_DECIMAL:
        step = 1 if raw < 100 else (10 if raw < 1000 else 100)
        return max(step, int(math.ceil(raw / step) * step))
    if currency in THREE_DECIMAL:
        return round(raw, 3)
    step = 1 if raw < 100 else (5 if raw < 500 else 10)
    return max(1, int(math.ceil(raw / step) * step))

def plan_price(base_inr, context=None, kind=None):
    context = context or pricing_context()
    return _rounded_local_price(base_inr, context["country"], context["currency"], context["rate"], kind)

def minor_units(amount, currency):
    exponent = 0 if currency in ZERO_DECIMAL else 3 if currency in THREE_DECIMAL else 2
    return int(round(float(amount) * (10 ** exponent)))

def format_price(amount, currency):
    symbol = SYMBOLS.get(currency, currency + " ")
    if currency in ZERO_DECIMAL:
        value = f"{int(round(float(amount))):,}"
    elif currency in THREE_DECIMAL:
        value = f"{float(amount):,.3f}"
    else:
        value = f"{float(amount):,.2f}".rstrip("0").rstrip(".")
    return f"{symbol}{value} {currency}" if currency not in SYMBOLS else f"{symbol}{value}"

def currency_exponent(currency):
    return 0 if currency in ZERO_DECIMAL else 3 if currency in THREE_DECIMAL else 2
