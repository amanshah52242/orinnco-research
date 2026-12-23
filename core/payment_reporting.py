"""Currency-safe payment reporting for ORINNCO admin screens."""
from collections import defaultdict

from core.country_pricing import SYMBOLS, currency_exponent, format_price


SUCCESS_STATUSES = {"paid", "captured", "success", "successful", "activated"}


def payment_amount_major(row):
    """Return (currency, major-unit amount), preserving legacy INR paise rows."""
    currency = str(row.get("currency") or "INR").upper()
    minor = row.get("amount_minor")
    if minor is None:
        minor = row.get("amount_paise")
    if minor is None:
        return currency, 0.0
    return currency, int(minor) / (10 ** currency_exponent(currency))


def aggregate_revenue(rows):
    totals = defaultdict(float)
    for row in rows or []:
        if str(row.get("status") or "").lower() not in SUCCESS_STATUSES:
            continue
        currency, amount = payment_amount_major(row)
        totals[currency] += amount
    return dict(totals)


def format_payment(row):
    currency, amount = payment_amount_major(row)
    return format_price(amount, currency)


def format_revenue(rows):
    totals = aggregate_revenue(rows)
    if not totals:
        return "—"
    parts = []
    for currency in sorted(totals):
        symbol = SYMBOLS.get(currency, currency + " ")
        amount = totals[currency]
        if currency_exponent(currency) == 0:
            value = f"{amount:,.0f}"
        elif currency_exponent(currency) == 3:
            value = f"{amount:,.3f}"
        else:
            value = f"{amount:,.2f}"
        parts.append(f"{symbol}{value}" if currency in SYMBOLS else f"{currency} {value}")
    return " + ".join(parts)


def format_revenue_totals(rows):
    """Format rows returned by orinnco_revenue_totals() without losing currency precision."""
    normalized = [
        {"currency": row.get("currency") or "INR", "amount_minor": row.get("total_minor") or 0, "status": "paid"}
        for row in (rows or [])
    ]
    return format_revenue(normalized)


def revenue_transaction_count(rows):
    return sum(int(row.get("transaction_count") or 0) for row in (rows or []))
