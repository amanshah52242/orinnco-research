from core.invoices import payment_invoice_pdf


def test_paid_payment_generates_branded_pdf():
    payment = {
        "id": "e5de58a9-11ec-41c3-a756-762d1572a527",
        "plan_id": "student_year",
        "email": "student@example.com",
        "reference_id": "orn_test_reference",
        "razorpay_payment_id": "pay_test_123",
        "amount_paise": 9900,
        "amount_minor": 9900,
        "currency": "INR",
        "status": "paid",
        "created_at": "2026-12-24T10:00:00+00:00",
        "paid_at": "2026-12-24T10:05:00+00:00",
    }
    pdf = payment_invoice_pdf(payment, "Aman Shah")
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1500


def test_invoice_is_not_generated_for_unpaid_payment():
    payment = {"plan_id": "student_year", "amount_paise": 9900, "status": "created"}
    try:
        payment_invoice_pdf(payment)
    except ValueError as exc:
        assert "verified successful payment" in str(exc)
    else:
        raise AssertionError("Unpaid payments must not receive an invoice")
