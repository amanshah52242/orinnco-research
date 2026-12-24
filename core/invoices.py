"""Branded, collectible ORINNCO payment invoices."""
import datetime as dt
import io
import re
import unicodedata

import qrcode
from fpdf import FPDF


NAVY = (8, 13, 31)
PANEL = (17, 26, 54)
BLUE = (45, 137, 255)
PURPLE = (132, 86, 255)
CYAN = (111, 220, 255)
WHITE = (245, 248, 255)
MUTED = (166, 181, 211)
GREEN = (67, 214, 153)


def _plain(value, limit=180):
    value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^\x20-\x7E]", "", value).strip()[:limit]


def _date(value):
    if not value:
        return dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(
            dt.timezone.utc
        ).strftime("%d %b %Y, %H:%M UTC")
    except (TypeError, ValueError):
        return str(value)[:24]


def _money(amount_minor, currency):
    from core.country_pricing import currency_exponent
    currency = (currency or "INR").upper()
    exponent = currency_exponent(currency)  # same exponents as checkout (CLP, ISK, JOD, TND ...)
    amount = int(amount_minor or 0) / (10 ** exponent)
    return f"{currency} {amount:,.{exponent}f}"


def payment_invoice_pdf(payment, customer_name="", app_url="https://orinnco-research.streamlit.app"):
    """Return a one-page A4 premium invoice PDF for a verified, paid payment row."""
    if str(payment.get("status", "")).lower() not in {"paid", "captured", "success"}:
        raise ValueError("An invoice is available only for a verified successful payment.")

    plan_id = _plain(payment.get("plan_id") or "subscription", 50)
    plan_names = {
        "student_year": "Student Plan - 1 Year",
        "researcher_year": "Researcher / PhD Plan - 1 Year",
        "pro_month": "Legacy Pro Plan - 1 Month",
        "pro_6month": "Legacy Pro Plan - 6 Months",
        "pro_year": "Legacy Pro Plan - 1 Year",
    }
    plan_name = plan_names.get(plan_id, plan_id.replace("_", " ").title())
    currency = _plain(payment.get("currency") or "INR", 3).upper()
    amount_minor = payment.get("amount_minor") or payment.get("amount_paise") or 0
    amount = _money(amount_minor, currency)
    paid_on = _date(payment.get("paid_at") or payment.get("created_at"))
    email = _plain(payment.get("email") or "", 100)
    name = _plain(customer_name or (email.split("@")[0] if email else "ORINNCO Customer"), 80)
    ref = _plain(payment.get("reference_id") or payment.get("id") or "ORINNCO", 80)
    raw_id = _plain(payment.get("id") or ref, 80).replace("-", "").upper()
    invoice_no = "ORN-" + (raw_id[-10:] if len(raw_id) >= 10 else raw_id.rjust(10, "0"))
    payment_id = _plain(payment.get("razorpay_payment_id") or "Available in Razorpay payment record", 100)

    pdf = FPDF(unit="mm", format="A4")
    pdf.set_margins(16, 16, 16)
    pdf.set_auto_page_break(False)
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 210, 297, "F")

    # Branded top panel with a vector globe/DNA-inspired mark.
    pdf.set_fill_color(*PANEL)
    pdf.rect(12, 12, 186, 67, "F")
    pdf.set_draw_color(*BLUE)
    pdf.set_line_width(0.8)
    pdf.ellipse(19, 22, 17, 17)
    pdf.set_draw_color(*PURPLE)
    pdf.ellipse(23, 22, 9, 17)
    pdf.set_draw_color(*CYAN)
    pdf.line(20, 28, 35, 38)
    pdf.line(20, 38, 35, 28)
    pdf.set_text_color(*CYAN)
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_xy(43, 22)
    pdf.cell(120, 10, "ORINNCO")
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(44, 34)
    pdf.cell(130, 5, "RESEARCH  |  SCIENCE  |  TECHNOLOGY  |  DISCOVERY")
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 19)
    pdf.set_xy(19, 51)
    pdf.cell(115, 10, "PAYMENT INVOICE")
    pdf.set_text_color(*GREEN)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_xy(151, 53)
    pdf.cell(37, 7, "PAID  /  VERIFIED", align="R")
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(19, 65)
    pdf.cell(100, 5, "Research Beyond Boundaries")

    # Invoice metadata.
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(16, 91)
    pdf.cell(85, 5, "INVOICE NUMBER")
    pdf.set_xy(111, 91)
    pdf.cell(83, 5, "PAYMENT DATE", align="R")
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_xy(16, 97)
    pdf.cell(85, 7, invoice_no)
    pdf.set_xy(111, 97)
    pdf.cell(83, 7, paid_on, align="R")

    # Customer card.
    pdf.set_fill_color(*PANEL)
    pdf.rect(16, 114, 178, 34, "F")
    pdf.set_text_color(*CYAN)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_xy(22, 120)
    pdf.cell(80, 5, "BILLED TO")
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_xy(22, 128)
    pdf.cell(80, 6, name)
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(22, 136)
    pdf.cell(160, 5, email)

    # Item table.
    pdf.set_fill_color(25, 43, 82)
    pdf.rect(16, 160, 178, 12, "F")
    pdf.set_text_color(*CYAN)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_xy(22, 163)
    pdf.cell(112, 5, "DESCRIPTION")
    pdf.set_xy(140, 163)
    pdf.cell(48, 5, "AMOUNT", align="R")
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_xy(22, 181)
    pdf.cell(112, 7, plan_name)
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(22, 190)
    pdf.cell(112, 5, "Digital subscription access - 365 days" if "Year" in plan_name else "Digital subscription")
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_xy(140, 181)
    pdf.cell(48, 7, amount, align="R")
    pdf.set_draw_color(*BLUE)
    pdf.set_line_width(0.4)
    pdf.line(22, 204, 188, 204)

    # Total block.
    pdf.set_fill_color(*PANEL)
    pdf.rect(105, 215, 89, 32, "F")
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_xy(112, 221)
    pdf.cell(75, 5, "TOTAL PAID (TAXES INCLUDED)", align="R")
    pdf.set_text_color(*CYAN)
    pdf.set_font("Helvetica", "B", 17)
    pdf.set_xy(112, 230)
    pdf.cell(75, 10, amount, align="R")

    # Payment references and QR to ORINNCO.
    pdf.set_text_color(*CYAN)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_xy(16, 218)
    pdf.cell(80, 5, "PAYMENT DETAILS")
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_xy(16, 227)
    pdf.cell(85, 5, "Razorpay payment ID:")
    pdf.set_xy(16, 233)
    pdf.multi_cell(84, 4, payment_id)
    pdf.set_xy(16, 245)
    pdf.cell(85, 5, "Reference: " + ref[:52])

    qr = qrcode.QRCode(box_size=3, border=1)
    qr.add_data(app_url.rstrip("/") + "/pricing")
    qr.make(fit=True)
    qr_image = qr.make_image(fill_color="#0B1022", back_color="#FFFFFF")
    qr_buffer = io.BytesIO()
    qr_image.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    pdf.image(qr_buffer, x=169, y=254, w=20, h=20)

    pdf.set_draw_color(*PURPLE)
    pdf.line(16, 263, 194, 263)
    pdf.set_text_color(*WHITE)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_xy(16, 269)
    pdf.cell(130, 5, "Thank you for being part of ORINNCO.")
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 7)
    pdf.set_xy(16, 276)
    pdf.cell(145, 5, "Questions or refunds: orinnco@zohomail.in")
    pdf.set_xy(16, 282)
    pdf.cell(145, 5, "This is a digitally generated payment receipt for a verified online transaction.")
    pdf.set_text_color(*CYAN)
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_xy(16, 288)
    pdf.cell(178, 4, "ORINNCO  |  RESEARCH BEYOND BOUNDARIES", align="C")

    return bytes(pdf.output())
