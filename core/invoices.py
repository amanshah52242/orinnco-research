"""ORINNCO payment receipts: a clean, printable one-page A4 PDF with the ORINNCO globe logo."""
import datetime as dt
import io
import os
import re
import unicodedata

import qrcode
from fpdf import FPDF


NAVY = (11, 16, 34)
INK = (22, 28, 45)
MUTED = (98, 108, 130)
LINE = (220, 226, 238)
SOFT = (244, 247, 252)
HEAD = (232, 240, 255)
BLUE = (31, 128, 230)
CYAN = (111, 205, 255)
GREEN = (22, 163, 102)
WHITE = (255, 255, 255)

LOGO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "orinnco-globe.png")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SELLER = {"name": "ORINNCO Research", "place": "Gorakhpur, Uttar Pradesh, India",
          "email": "hello@orinnco.com", "web": "https://orinnco.com"}
PLAN_NAMES = {
    "student_year": ("Student Plan - 1 Year", 365),
    "researcher_year": ("Researcher / College Student Plan - 1 Year", 365),
    "pro_month": ("Pro Plan - 1 Month", 30),
    "pro_6month": ("Pro Plan - 6 Months", 180),
    "pro_year": ("Pro Plan - 1 Year", 365),
}
CURRENCY_WORDS = {"INR": ("Rupees", "Paise"), "USD": ("US Dollars", "Cents"), "EUR": ("Euros", "Cents"),
                  "GBP": ("Pounds", "Pence"), "AED": ("Dirhams", "Fils"), "NPR": ("Nepalese Rupees", "Paisa"),
                  "BDT": ("Taka", "Poisha"), "LKR": ("Sri Lankan Rupees", "Cents")}


def _plain(value, limit=180):
    value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^\x20-\x7E]", "", value).strip()[:limit]


def _parse(value):
    if not value:
        return None
    try:
        d = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def _date(value):
    """Kept for callers that show a short UTC date."""
    d = _parse(value)
    if not d:
        return str(value)[:24] if value else dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")
    return d.astimezone(dt.timezone.utc).strftime("%d %b %Y, %H:%M UTC")


def _money(amount_minor, currency):
    from core.country_pricing import currency_exponent
    currency = (currency or "INR").upper()
    exponent = currency_exponent(currency)  # same exponents as checkout (CLP, ISK, JOD, TND ...)
    amount = int(amount_minor or 0) / (10 ** exponent)
    return _grouped(f"{amount:,.{exponent}f}", currency)


def _grouped(number, currency):
    """'111,100.00' -> 'INR 1,11,100.00': rupees use the Indian commas, every other currency keeps its own."""
    if currency == "INR":
        whole, dot, rest = number.replace(",", "").partition(".")
        head, tail = whole[:-3], whole[-3:]
        number = (re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head) + "," if head else "") + tail + dot + rest
    return f"{currency} {number}"


_ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve",
         "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _below_1000(n):
    words = []
    if n >= 100:
        words += [_ONES[n // 100], "Hundred"]
        n %= 100
    if n >= 20:
        words.append(_TENS[n // 10] + ("-" + _ONES[n % 10] if n % 10 else ""))
    elif n:
        words.append(_ONES[n])
    return " ".join(words)


def number_words(n, indian=True):
    """Whole number in English words: Indian grouping (lakh, crore) for INR, international otherwise."""
    n = int(n)
    if n == 0:
        return "Zero"
    parts = []
    scales = [(10 ** 7, "Crore"), (10 ** 5, "Lakh"), (1000, "Thousand")] if indian else \
        [(10 ** 9, "Billion"), (10 ** 6, "Million"), (1000, "Thousand")]
    for size, label in scales:
        if n >= size:
            q, n = divmod(n, size)
            parts.append(number_words(q, indian) + " " + label)
    if n:
        parts.append(_below_1000(n))
    return " ".join(parts)


def amount_in_words(amount_minor, currency):
    from core.country_pricing import currency_exponent
    currency = (currency or "INR").upper()
    exponent = currency_exponent(currency)
    whole, frac = divmod(int(amount_minor or 0), 10 ** exponent) if exponent else (int(amount_minor or 0), 0)
    major, minor = CURRENCY_WORDS.get(currency, (currency, "/100"))
    text = f"{major} {number_words(whole, currency == 'INR')}"
    if frac:
        text += f" and {number_words(frac, False)} {minor}" if minor != "/100" else f" and {frac}/100"
    return text + " Only"


def _globe(pdf, x, y, size):
    """The ORINNCO globe. Uses the bundled image; draws a simple vector globe if the image is missing."""
    if os.path.exists(LOGO):
        pdf.image(LOGO, x=x, y=y, w=size, h=size)
        return
    pdf.set_draw_color(*CYAN)
    pdf.set_line_width(size * 0.07)
    pdf.ellipse(x, y, size, size)
    pdf.ellipse(x + size * 0.25, y, size * 0.5, size)
    pdf.line(x + size / 2, y, x + size / 2, y + size)
    pdf.line(x, y + size / 2, x + size, y + size / 2)


def _label(pdf, x, y, text, w=80, align="L"):
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.set_xy(x, y)
    pdf.cell(w, 4, text.upper(), align=align)


def _text(pdf, x, y, text, size=9.5, bold=False, color=INK, w=90, align="L", h=5):
    pdf.set_text_color(*color)
    pdf.set_font("Helvetica", "B" if bold else "", size)
    pdf.set_xy(x, y)
    pdf.cell(w, h, text, align=align)


def _receipt_no(raw):
    raw_id = _plain(raw, 80).replace("-", "").upper()
    return "ORN-" + (raw_id[-10:] if len(raw_id) >= 10 else raw_id.rjust(10, "0"))


def payment_invoice_pdf(payment, customer_name="", app_url="https://orinnco-research.streamlit.app", institution=""):
    """Return a one-page A4 payment receipt PDF for a verified, paid payment row (student / researcher plans)."""
    if str(payment.get("status", "")).lower() not in {"paid", "captured", "success"}:
        raise ValueError("A receipt is available only for a verified successful payment.")
    plan_id = _plain(payment.get("plan_id") or "subscription", 50)
    plan_name, days = PLAN_NAMES.get(plan_id, (plan_id.replace("_", " ").title(), 0))
    amount_minor = int(payment.get("amount_minor") or payment.get("amount_paise") or 0)
    email = _plain(payment.get("email") or "", 100)
    name = _plain(customer_name, 80) or (email.split("@")[0] if email else "ORINNCO customer")
    notes = []
    if days:
        notes.append(f"This plan gives premium access for {days} days and does not renew automatically. "
                     "You are never charged again unless you buy a new plan.")
    return _receipt(
        receipt_no=_receipt_no(payment.get("id") or payment.get("reference_id") or "ORINNCO"),
        paid=payment.get("paid_at") or payment.get("created_at"),
        billed_name=name, billed_lines=[email, _plain(institution, 90)],
        item=(plan_name, "ORINNCO Research digital subscription", f"{days} days" if days else "-", 1, amount_minor),
        currency=payment.get("currency"), total_minor=amount_minor,
        payment_id=payment.get("razorpay_payment_id"), ref=payment.get("reference_id") or payment.get("id"),
        country=payment.get("country"), notes=notes)


def college_receipt_pdf(order, payment_id=""):
    """Return the receipt PDF for a verified college order (College Premium, priced per student seat)."""
    if str(order.get("status", "")).lower() not in {"paid", "activated"}:
        raise ValueError("A receipt is available only for a verified successful payment.")
    seats = max(int(order.get("seat_limit") or 1), 1)
    days = int(order.get("term_days") or 365)
    from core.billing import paid_term
    offline = order.get("method") == "offline"
    extra = int(order.get("extra_seats") or 0)
    title = "Additional student seats" if extra else f"College Premium - {paid_term(days)}"
    total = int(order.get("amount_minor") or order.get("amount_paise") or 0)
    inst = _plain(order.get("institution_name"), 90) or "College"
    contact = _plain(order.get("buyer_name"), 80)
    lines = [(contact + " (billing contact)") if contact else "", _plain(order.get("buyer_email"), 100),
             _plain(order.get("city"), 60)]
    notes = [f"These {seats} seats are added to your running agreement for its remaining {days} days." if extra else
             f"This college plan gives premium access to up to {seats} students for {days} days and does not renew "
             "automatically. Your college admins add and manage students on the Institutional page."]
    return _receipt(
        receipt_no=_receipt_no(order.get("id") or order.get("reference_id") or "ORINNCO"),
        paid=order.get("paid_at") or order.get("created_at"),
        billed_name=inst, billed_lines=lines,
        item=(title, f"Student seats for {inst}"[:60], f"{days} days", seats, total),
        currency=order.get("currency"), total_minor=total,
        payment_id=payment_id, ref=order.get("reference_id") or order.get("id"), country="", notes=notes, offline=offline)


def _receipt(receipt_no, paid, billed_name, billed_lines, item, currency, total_minor, payment_id, ref, country, notes, offline=False):
    currency = _plain(currency or "INR", 3).upper()
    desc, detail, validity, qty, line_total = item
    amount = _money(total_minor, currency)
    unit = _money(line_total // qty, currency) if qty and line_total % qty == 0 else "-"
    paid_ist = (_parse(paid) or dt.datetime.now(dt.timezone.utc)).astimezone(IST)
    billed_lines = [x for x in billed_lines if x]
    ref = _plain(ref or "-", 60)
    payment_id = _plain(payment_id or "-", 60)
    country = _plain(country or "", 40)
    country = {"IN": "India"}.get(country.upper(), country)

    pdf = FPDF(unit="mm", format="A4")
    pdf.set_margins(16, 16, 16)
    pdf.set_auto_page_break(False)
    pdf.set_title(f"ORINNCO payment receipt {receipt_no}")
    pdf.set_author(SELLER["name"])
    pdf.add_page()

    # ---- header band ----
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 210, 44, "F")
    _globe(pdf, 16, 9, 26)
    _text(pdf, 46, 12, "ORINNCO", 24, True, WHITE, 90, h=10)
    _text(pdf, 46.5, 24, "RESEARCH BEYOND BOUNDARIES", 7.5, True, CYAN, 90, h=4)
    _text(pdf, 46.5, 30, "3D virtual lab for science students", 8, False, (180, 190, 215), 90, h=4)
    _text(pdf, 104, 11, "PAYMENT RECEIPT", 16, True, WHITE, 90, "R", h=8)
    _text(pdf, 104, 20, "Receipt no. " + receipt_no, 9, False, (180, 190, 215), 90, "R", h=5)
    pdf.set_fill_color(*GREEN)
    pdf.rect(166, 28, 28, 8, "F")
    _text(pdf, 166, 29.5, "PAID", 10, True, WHITE, 28, "C", h=5)

    # ---- from / billed to ----
    y = 54
    _label(pdf, 16, y, "From")
    _text(pdf, 16, y + 5, SELLER["name"], 11, True)
    _text(pdf, 16, y + 11, SELLER["place"], 9, color=MUTED)
    _text(pdf, 16, y + 16, SELLER["email"], 9, color=MUTED)
    _text(pdf, 16, y + 21, SELLER["web"], 9, color=MUTED)
    _label(pdf, 110, y, "Billed to")
    _text(pdf, 110, y + 5, billed_name, 11, True, w=84)
    for i, line in enumerate(billed_lines[:3]):
        _text(pdf, 110, y + 11 + i * 5, line, 9, color=MUTED, w=84)

    # ---- key details ----
    y = 86
    pdf.set_fill_color(*SOFT)
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.3)
    pdf.rect(16, y, 178, 18, "DF")
    cells = [("Receipt number", receipt_no), ("Receipt date", paid_ist.strftime("%d %b %Y")),
             ("Paid on (IST)", paid_ist.strftime("%d %b %Y, %I:%M %p")), ("Payment status", "Paid")]
    for i, (lab, val) in enumerate(cells):
        x = 20 + i * 44.5
        _label(pdf, x, y + 3.5, lab, 42)
        _text(pdf, x, y + 9, val, 9.5, True, GREEN if lab == "Payment status" else INK, 42)

    # ---- items ----
    y = 114
    cols = [(16, 10, "#", "L"), (26, 82, "Description", "L"), (108, 22, "Validity", "L"),
            (130, 12, "Qty", "C"), (142, 26, "Unit price", "R"), (168, 26, "Amount", "R")]
    pdf.set_fill_color(*HEAD)
    pdf.rect(16, y, 178, 9, "F")
    for x, w, t, al in cols:
        pdf.set_text_color(*NAVY)
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_xy(x + (2 if al == "L" else 0), y + 2.5)
        pdf.cell(w - (2 if al != "C" else 0), 4, t.upper(), align=al)
    ry = y + 12
    _text(pdf, 18, ry, "1", 9.5)
    _text(pdf, 28, ry, desc, 9.5, True, w=80)
    _text(pdf, 28, ry + 5, detail, 8, color=MUTED, w=80)
    _text(pdf, 110, ry, validity, 9.5, w=20)
    _text(pdf, 130, ry, str(qty), 9.5, w=12, align="C")
    _text(pdf, 142, ry, unit, 9.5, w=26, align="R")
    _text(pdf, 168, ry, _money(line_total, currency), 9.5, True, w=26, align="R")
    pdf.set_draw_color(*LINE)
    pdf.line(16, ry + 12, 194, ry + 12)

    # ---- totals ----
    y = ry + 16
    for i, (k, v) in enumerate([("Subtotal", amount), ("Taxes", "Included in price")]):
        _text(pdf, 120, y + i * 6, k, 9, color=MUTED, w=40)
        _text(pdf, 154, y + i * 6, v, 9, w=40, align="R")
    ty = y + 14
    pdf.set_fill_color(*NAVY)
    pdf.rect(116, ty, 78, 13, "F")
    _text(pdf, 120, ty + 4, "TOTAL PAID", 9, True, CYAN, 40)
    _text(pdf, 144, ty + 3.2, amount, 13, True, WHITE, 46, "R", h=7)
    _label(pdf, 16, y, "Amount in words")
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_xy(16, y + 5)
    pdf.multi_cell(92, 5, amount_in_words(total_minor, currency))
    _text(pdf, 16, pdf.get_y() + 2, "All prices include applicable taxes.", 8, color=MUTED, w=92)

    # ---- payment details ----
    y = ty + 22
    pdf.set_draw_color(*LINE)
    pdf.rect(16, y, 178, 38, "D")
    _label(pdf, 21, y + 4, "Payment details")
    details = [("Payment method", "Bank transfer / cheque / DD" if offline else "Online payment via Razorpay"),
               ("Bank reference" if offline else "Razorpay payment ID", payment_id),
               ("Order reference", ref), ("Currency", currency + (f"  (paid from {country})" if country else ""))]
    for i, (k, v) in enumerate(details):
        _text(pdf, 21, y + 11 + i * 6, k, 9, color=MUTED, w=48)
        _text(pdf, 70, y + 11 + i * 6, v, 9, True, w=120)

    # ---- notes + QR ----
    y = y + 46
    _label(pdf, 16, y, "Good to know")
    notes = list(notes) + [
        "Refunds: see the refund rules on the Plans page, then email " + SELLER["email"]
        + " from your login email with this receipt number.",
        "This is a computer-generated receipt for a verified payment and does not need a signature."]
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "", 8.5)
    ny = y + 6
    for n in notes:
        pdf.set_xy(16, ny)
        pdf.cell(4, 4.5, "-")
        pdf.set_xy(20, ny)
        pdf.multi_cell(132, 4.5, n)
        ny = pdf.get_y() + 1.5

    qr = qrcode.QRCode(box_size=4, border=1)
    qr.add_data(SELLER["web"])
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image(fill_color="#0B1022", back_color="#FFFFFF").save(buf, format="PNG")
    buf.seek(0)
    pdf.image(buf, x=166, y=y + 2, w=26, h=26)
    _text(pdf, 160, y + 29, "orinnco.com", 8, True, BLUE, 38, "C", h=4)

    # ---- footer ----
    pdf.set_draw_color(*LINE)
    pdf.line(16, 276, 194, 276)
    _text(pdf, 16, 279, "Thank you for learning with ORINNCO.", 10, True, NAVY, 178, "C")
    _text(pdf, 16, 285, f"{SELLER['name']}  |  {SELLER['place']}  |  {SELLER['email']}  |  orinnco.com",
          7.5, color=MUTED, w=178, align="C", h=4)

    return bytes(pdf.output())


def receipt_number(row):
    return _receipt_no(row.get("id") or row.get("reference_id") or "ORINNCO")


def paid_on_text(row):
    d = _parse(row.get("paid_at") or row.get("created_at")) or dt.datetime.now(dt.timezone.utc)
    return d.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")


def receipt_email_html(amount, rows, intro, support):
    """Light, readable receipt email with the ORINNCO globe (hosted on orinnco.com)."""
    from html import escape
    trs = "".join(
        f"<tr><td style='padding:8px 0;color:#626c82;font-size:14px'>{escape(k)}</td>"
        f"<td style='padding:8px 0;color:#161c2d;font-size:14px;font-weight:bold;text-align:right'>{escape(v)}</td></tr>"
        for k, v in rows)
    return (
        "<html><body style='margin:0;background:#f1f4fa;font-family:Arial,Helvetica,sans-serif'>"
        "<table role='presentation' width='100%' cellpadding='0' cellspacing='0' style='background:#f1f4fa;padding:24px 0'><tr><td align='center'>"
        "<table role='presentation' width='600' cellpadding='0' cellspacing='0' style='max-width:600px;width:100%;background:#ffffff;border-radius:14px;overflow:hidden;border:1px solid #dce2ee'>"
        "<tr><td style='background:#0b1022;padding:22px 28px'>"
        "<table role='presentation' cellpadding='0' cellspacing='0'><tr>"
        "<td><img src='https://orinnco.com/img/orinnco-globe.png' width='46' height='46' alt='ORINNCO' style='display:block'></td>"
        "<td style='padding-left:14px'><div style='color:#ffffff;font-size:24px;font-weight:bold;letter-spacing:1px'>ORINNCO</div>"
        "<div style='color:#6fcdff;font-size:11px;font-weight:bold;letter-spacing:2px'>RESEARCH BEYOND BOUNDARIES</div></td>"
        "</tr></table></td></tr>"
        "<tr><td style='padding:28px'>"
        "<div style='display:inline-block;background:#16a366;color:#ffffff;font-size:12px;font-weight:bold;padding:5px 12px;border-radius:20px'>PAID</div>"
        "<h2 style='color:#161c2d;margin:14px 0 6px'>Payment received. Thank you!</h2>"
        f"<p style='color:#626c82;font-size:14px;margin:0 0 18px'>{escape(intro)}</p>"
        f"<div style='font-size:30px;font-weight:bold;color:#1f80e6;margin-bottom:14px'>{escape(amount)}</div>"
        f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' style='border-top:1px solid #dce2ee;border-bottom:1px solid #dce2ee'>{trs}</table>"
        "<p style='color:#161c2d;font-size:14px;margin:18px 0 6px'>Your payment receipt is attached as a PDF.</p>"
        f"<p style='color:#626c82;font-size:13px;margin:0'>Questions or refunds: <a href='mailto:{escape(support)}' style='color:#1f80e6'>{escape(support)}</a></p>"
        "</td></tr>"
        "<tr><td style='background:#f6f8fc;padding:14px 28px;color:#8a93a8;font-size:12px;text-align:center'>"
        "ORINNCO Research &middot; Gorakhpur, Uttar Pradesh, India &middot; <a href='https://orinnco.com' style='color:#8a93a8'>orinnco.com</a>"
        "</td></tr></table></td></tr></table></body></html>")
