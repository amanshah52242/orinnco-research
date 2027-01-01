"""The partnership agreement as a printable PDF. Loaded only when somebody asks for it."""
import datetime as dt

from fpdf import FPDF

from core import billing, institution as I
from core.invoices import CYAN, INK, LINE, MUTED, NAVY, SELLER, SOFT, WHITE, _globe, _grouped, _parse, _plain, _text

ORINNCO_SIGNATORY = ("Aman Shah", "Founder, ORINNCO Research")


def _date(value):
    d = _parse(value)
    return f"{d.astimezone(billing.IST):%d %b %Y}" if d else "-"


def terms(c, q, money):
    """(title, text) of every clause, in plain words. A signed agreement keeps the wording of its terms_version, so
    when the wording changes, add a new version here and keep this one for older agreements."""
    months, seats = I.term_months(c), f"{c['seats']:,}"
    if q["payments"] == 1:
        pay = f"{money(q['due'])} is paid once for the whole period, before access starts."
    else:
        last = (f" (the last one is {money(q['last'])}, for {billing.term_text(I.payment_months(months, c['payment_model'])[-1])})"
                if q["last"] != q["due"] else "")
        pay = (f"{money(q['due'])} is paid before each year starts, {q['payments']} payments in all{last}. The Institution may stop after any "
               "paid year by not paying for the next one. Nothing more is owed then.")
    covers = "the whole institution" if c.get("scope") != "departments" else f"these departments: {c.get('departments')}"
    campuses = c.get("campuses") or []
    split = (" The seats include " + "; ".join(f"{x['seats']:,} for {x['name']}" for x in campuses)
             + ". The rest are for the main campus. Each campus has its own dashboard and admin.") if campuses else ""
    return [
        ("Period", f"{I.term(c)} ({I.months_days(months):,} days). It starts on the day the first payment is "
         "confirmed, or on the preferred start date if that is later."),
        ("Students", f"Up to {seats} student accounts for {covers}.{split} More seats can be added at any time at the same yearly "
         "price, charged only for the days left."),
        ("What is included", "The virtual laboratory, research and bioinformatics tools, certificates, and the college dashboard "
         "with homework, submissions and activity reports, as available on ORINNCO."),
        ("Payment", pay),
        ("Tax", f"Tax of {c['tax_percent']:g}% is included in the amount above." if c["tax_percent"] else
         "No tax is added. The amount above is the full amount to pay."),
        ("Price lock", "The price per student does not go up during this period."),
        ("Renewal", "Nothing is ever deducted automatically. ORINNCO sends reminders by email and "
         "in the app before a payment is due and before the period ends."),
        ("Late payment", "If a yearly payment is not made, access pauses on the due date and starts again as soon as the payment is "
         "confirmed. There is no penalty. The end date stays the same. Only if the whole period of that payment has already passed, "
         "it is counted from the day of payment."),
        ("Refund", "Full refund if the Institution writes to ORINNCO within 7 days of the first payment. If ORINNCO stops the "
         "service, it refunds the unused months."),
        ("Student data", "ORINNCO uses student data only to run the service, under its Privacy Policy, and does not sell it. The "
         "Institution shares only details it is allowed to share."),
        ("Ownership", "The ORINNCO platform and content belong to ORINNCO. Work made by students and faculty belongs to them."),
        ("Help and questions", f"Write to {billing.support_email()}. Both sides will first try to solve any problem by talking. "
         "Indian law applies."),
    ]


def _payments_text(q, money):
    """One line that fits at any duration: '5 yearly payments of INR 1,11,100.00'."""
    if q["payments"] == 1:
        return f"{money(q['due'])} once"
    if q["last"] == q["due"]:
        return f"{q['payments']} yearly payments of {money(q['due'])}"
    full = q["payments"] - 1
    return f"{full} yearly payment{'s' if full > 1 else ''} of {money(q['due'])}, then {money(q['last'])}"


def agreement_pdf(c, q):
    cur = c["currency"]

    def money(x):
        return _grouped(f"{x:,}", cur)
    pdf = FPDF(unit="mm", format="A4")
    pdf.set_margins(16, 16, 16)
    pdf.set_auto_page_break(True, 18)
    pdf.set_title(f"ORINNCO agreement {c['contract_no']}")
    pdf.set_author(SELLER["name"])
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 210, 36, "F")
    _globe(pdf, 16, 7, 21)
    _text(pdf, 42, 9, "ORINNCO", 21, True, WHITE, 70, h=9)
    _text(pdf, 42.5, 20, "INSTITUTIONAL PARTNERSHIP", 8, True, CYAN, 80, h=4)
    _text(pdf, 104, 10, "PARTNERSHIP AGREEMENT", 13, True, WHITE, 90, "R", h=7)
    _text(pdf, 104, 19, c["contract_no"], 10, False, (180, 190, 215), 90, "R")

    def para(text, size=10, bold=False, color=INK, h=5):
        pdf.set_font("Helvetica", "B" if bold else "", size)
        pdf.set_text_color(*color)
        pdf.set_x(16)
        pdf.multi_cell(178, h, text)

    pdf.set_y(43)
    para(f"Between {SELLER['name']}, {SELLER['place']} (\"ORINNCO\") and {_plain(c['institution_name'], 150)}"
         f"{', ' + _plain(c['city'], 100) if c.get('city') else ''} (the \"Institution\").")
    pdf.ln(2)
    rows = [("Institution type", _plain(c["institution_type"], 40)),
            ("Contact person", f"{_plain(c['contact_name'], 60)}, {_plain(c['designation'], 60)}"),
            ("Official email", _plain(c["contact_email"], 90)),
            ("Portal admin", f"{_plain(c['admin_name'], 50)} ({_plain(c['admin_email'], 70)})"),
            ("Licence for", "Whole institution" if c.get("scope") != "departments" else _plain(c.get("departments"), 90)),
            ("Preferred start date", f"{dt.date.fromisoformat(str(c['start_date'])):%d %b %Y}" if c.get("start_date") else "On payment"),
            ("Price", f"{cur} {c['rate']:,g} per student per year x {c['seats']:,} students = {money(q['annual'])} per year")]
    if q["discount"]:
        rows.append(("Discount", f"{c['discount_percent']:g}% on every payment ({money(q['saved'])} in total)"))
    if q["tax"]:
        rows.append(("Tax", f"{c['tax_percent']:g}% ({money(q['tax_total'])} in total)"))
    rows += [("Duration", I.term(c)), ("Payment", _payments_text(q, money)),
             ("Total agreement value", money(q["total"]))]
    for i, (k, v) in enumerate(rows):
        y = pdf.get_y()
        if i % 2 == 0:
            pdf.set_fill_color(*SOFT)
            pdf.rect(16, y, 178, 6.5, "F")
        _text(pdf, 19, y + 0.8, k, 9.5, color=MUTED, w=45)
        _text(pdf, 64, y + 0.8, v, 9.5, k == "Total agreement value", w=128)
        pdf.set_y(y + 6.5)
    pdf.ln(3)
    for i, (title, text) in enumerate(terms(c, q, money), 1):
        with pdf.unbreakable() as doc:
            doc.set_text_color(*NAVY)
            doc.set_font("Helvetica", "B", 10.5)
            doc.set_x(16)
            doc.cell(178, 5.5, f"{i}. {title}", new_x="LMARGIN", new_y="NEXT")
            doc.set_text_color(*INK)
            doc.set_font("Helvetica", "", 10)
            doc.multi_cell(178, 4.8, _plain(text, 5000), new_x="LMARGIN", new_y="NEXT")
            doc.ln(1.8)
    if pdf.get_y() > 225:
        pdf.add_page()
    pdf.ln(3)
    y = pdf.get_y()
    for x, side, name, role, when, note in (
        (16, "For ORINNCO", *ORINNCO_SIGNATORY, c.get("approved_at"), "Approved electronically on "),
        (108, "For the Institution", _plain(c.get("signatory_name") or "", 60), _plain(c.get("signatory_designation") or "", 60),
         c.get("signed_at"), "Accepted electronically on ")):
        pdf.set_draw_color(*LINE)
        pdf.rect(x, y, 86, 32)
        _text(pdf, x + 4, y + 3, side, 9, True, MUTED, 78)
        _text(pdf, x + 4, y + 10, name if when else "Name:", 11, bool(when), w=78)
        _text(pdf, x + 4, y + 16, role if when else "Designation:", 9.5, w=78)
        _text(pdf, x + 4, y + 23, note + _date(when) if when else "Signature and date:", 9, color=MUTED, w=78)
    return bytes(pdf.output())


def partner_certificate_pdf(c):
    """One landscape A4 page with the partner ID and a QR code that opens the public check."""
    import io

    import qrcode
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_title(f"ORINNCO partner certificate {c['partner_id']}")
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 297, 210, "F")
    pdf.set_draw_color(*CYAN)
    pdf.set_line_width(1.2)
    pdf.rect(10, 10, 277, 190)
    pdf.set_line_width(0.4)
    pdf.rect(14, 14, 269, 182)
    _globe(pdf, 135.5, 22, 26)
    _text(pdf, 0, 51, "ORINNCO", 26, True, CYAN, 297, "C", 11)
    _text(pdf, 0, 70, "Institutional Partner Certificate", 24, True, WHITE, 297, "C", 11)
    _text(pdf, 0, 88, "This is to certify that", 13, False, WHITE, 297, "C", 7)
    pdf.set_text_color(251, 191, 36)
    name = _plain(c["institution_name"], 150)
    pdf.set_font("Helvetica", "B", 26 if len(name) < 48 else 18)
    pdf.set_xy(24, 99)
    pdf.multi_cell(249, 11, name, align="C")
    y = pdf.get_y() + 4
    if c.get("city"):
        _text(pdf, 0, y, _plain(c["city"], 100), 12, False, (180, 190, 215), 297, "C", 6)
        y += 9
    _text(pdf, 0, y, "is an institutional partner of ORINNCO for virtual laboratory and research learning.", 13, False, WHITE, 297, "C", 7)
    for i, line in enumerate((f"Partner since: {_date(c.get('starts_at') or c.get('approved_at'))}", f"Valid until: {_date(c['paid_until'])}",
                              f"Partner ID: {c['partner_id']}")):
        _text(pdf, 24, 165 + i * 7, line, 11, False, (180, 190, 215), 110)
    _text(pdf, 104, 172, ORINNCO_SIGNATORY[0], 12, True, WHITE, 90, "C")
    _text(pdf, 104, 179, ORINNCO_SIGNATORY[1], 9.5, False, (180, 190, 215), 90, "C")
    qr = qrcode.QRCode(box_size=4, border=1)
    qr.add_data(billing.verify_link(c["partner_id"]))
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image(fill_color="#0B1022", back_color="#FFFFFF").save(buf, format="PNG")
    buf.seek(0)
    pdf.image(buf, x=247, y=160, w=26, h=26)
    _text(pdf, 195, 171, "Scan to verify", 10, False, (180, 190, 215), 50, "R")
    return bytes(pdf.output())
