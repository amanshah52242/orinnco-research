from core.payment_reporting import aggregate_revenue, format_revenue, payment_amount_major


def test_legacy_amount_paise_is_inr():
    assert payment_amount_major({"amount_paise": 9900}) == ("INR", 99.0)


def test_foreign_currency_uses_its_minor_unit_exponent():
    assert payment_amount_major({"amount_minor": 39900, "currency": "LKR"}) == ("LKR", 399.0)
    assert payment_amount_major({"amount_minor": 299, "currency": "USD"}) == ("USD", 2.99)
    assert payment_amount_major({"amount_minor": 399, "currency": "JPY"}) == ("JPY", 399.0)


def test_revenue_is_grouped_by_currency_and_ignores_unpaid():
    rows = [
        {"status": "paid", "amount_minor": 9900, "currency": "INR"},
        {"status": "paid", "amount_minor": 299, "currency": "USD"},
        {"status": "created", "amount_minor": 499, "currency": "USD"},
    ]
    assert aggregate_revenue(rows) == {"INR": 99.0, "USD": 2.99}
    assert "₹99.00" in format_revenue(rows)
    assert "$2.99" in format_revenue(rows)


def test_database_aggregate_totals_are_formatted_by_currency():
    from core.payment_reporting import format_revenue_totals, revenue_transaction_count

    totals = [
        {"currency": "INR", "total_minor": 9900, "transaction_count": 2},
        {"currency": "USD", "total_minor": 299, "transaction_count": 1},
    ]
    rendered = format_revenue_totals(totals)
    assert "₹99.00" in rendered
    assert "$2.99" in rendered
    assert revenue_transaction_count(totals) == 3
