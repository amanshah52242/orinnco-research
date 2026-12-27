"""Auto lab record: a practical-file style PDF for one experiment, filled from the student's own test run."""
import datetime as dt
import os
import unicodedata

from fpdf import FPDF

LOGO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "orinnco-globe.png")
NAVY, INK, MUTED, LINE, HEAD, BLUE = (11, 16, 34), (22, 28, 45), (98, 108, 130), (220, 226, 238), (232, 240, 255), (31, 128, 230)
GOOD, WARN, BAD = (22, 163, 102), (202, 138, 4), (220, 38, 38)


def _t(value, limit=400):
    """Helvetica has English letters only: "°" becomes "deg", "µ" becomes "u", other marks are dropped."""
    s = str(value if value is not None else "")
    for a, b in (("°", " deg "), ("µ", "u"), ("μ", "u"), ("×", "x"), ("–", "-"), ("—", "-"), ("’", "'"), ("‘", "'"),
                 ("“", '"'), ("”", '"'), ("≥", ">="), ("≤", "<="), ("±", "+/-"), ("→", "->"), ("•", "-")):
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return " ".join(s.split())[:limit]


class _PDF(FPDF):
    title_text = ""

    def header(self):
        self.set_fill_color(*NAVY)
        self.rect(0, 0, 210, 22, "F")
        if os.path.exists(LOGO):
            self.image(LOGO, x=12, y=4, w=14, h=14)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 15)
        self.set_xy(29, 5)
        self.cell(80, 7, "ORINNCO")
        self.set_text_color(111, 205, 255)
        self.set_font("Helvetica", "B", 6.5)
        self.set_xy(29.5, 12.5)
        self.cell(80, 4, "RESEARCH BEYOND BOUNDARIES")
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 11)
        self.set_xy(100, 6)
        self.cell(98, 6, "PRACTICAL RECORD", align="R")
        self.set_text_color(180, 190, 215)
        self.set_font("Helvetica", "", 8)
        self.set_xy(100, 12.5)
        self.cell(98, 4, self.title_text, align="R")
        self.set_y(28)

    def footer(self):
        self.set_y(-12)
        self.set_draw_color(*LINE)
        self.line(14, self.get_y(), 196, self.get_y())
        self.set_text_color(*MUTED)
        self.set_font("Helvetica", "", 7.5)
        self.cell(0, 6, f"Made with ORINNCO 3D virtual lab - orinnco.com - A practice record, not a replacement for real lab work."
                        f"   Page {self.page_no()}", align="C")


def _heading(pdf, text):
    pdf.ln(2)
    pdf.set_fill_color(*HEAD)
    pdf.set_text_color(*NAVY)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "  " + text.upper(), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)


def _para(pdf, text, size=10, color=INK, bold=False):
    pdf.set_text_color(*color)
    pdf.set_font("Helvetica", "B" if bold else "", size)
    pdf.multi_cell(0, 5.2, _t(text, 1200), new_x="LMARGIN", new_y="NEXT")


def _list(pdf, items, numbered=False, start=1):
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "", 9.5)
    for i, x in enumerate(items, start):
        mark = f"{i}." if numbered else "-"
        y = pdf.get_y()
        pdf.set_x(16)
        pdf.cell(8, 5, mark)
        pdf.set_xy(24, y)
        pdf.multi_cell(0, 5, _t(x, 600), new_x="LMARGIN", new_y="NEXT")
    return start + len(items)


def _kv_table(pdf, rows, w1=70):
    pdf.set_draw_color(*LINE)
    for k, v in rows:
        pdf.set_text_color(*MUTED)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.cell(w1, 7, "  " + _t(k, 80), border=1)
        pdf.set_text_color(*INK)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.cell(0, 7, "  " + _t(v, 120), border=1, new_x="LMARGIN", new_y="NEXT")


def _grid(pdf, table, max_rows=14):
    cols = list(table[0].keys())[:6]
    w = 182 / len(cols)
    pdf.set_fill_color(*HEAD)
    pdf.set_text_color(*NAVY)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_draw_color(*LINE)
    for c in cols:
        pdf.cell(w, 7, _t(c, 30), border=1, fill=True, align="C")
    pdf.ln()
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "", 8.5)
    for row in table[:max_rows]:
        for c in cols:
            pdf.cell(w, 6.5, _t(row.get(c, ""), 30), border=1, align="C")
        pdf.ln()
    if len(table) > max_rows:
        _para(pdf, f"(+ {len(table) - max_rows} more rows in the CSV download)", 8, MUTED)


def _glp_box(pdf, name, mode, student, roll, sample, when, template="glp"):
    """SOP / GLP header: instrument ID, calibration, reagent lot, mode, UTC time, performed by, reviewed by."""
    from core.glp import glp_rows
    pdf.ln(3)
    y0 = pdf.get_y()
    pdf.set_fill_color(239, 246, 255)
    pdf.set_draw_color(*NAVY)
    pdf.set_text_color(*NAVY)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "  Practical sheet" if template == "university" else "  SOP / GLP record", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*LINE)
    for k, v in glp_rows(name, mode, student, roll, sample, when, template):
        pdf.set_text_color(*MUTED)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(62, 7, "  " + _t(k, 60), border=1)
        pdf.set_text_color(*INK)
        pdf.set_font("Helvetica", "B" if k == "Mode" else "", 9.5)
        pdf.cell(0, 7, "  " + _t(v, 110), border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*NAVY)
    pdf.rect(pdf.l_margin, y0, pdf.w - pdf.l_margin - pdf.r_margin, pdf.get_y() - y0)


def lab_record_pdf(machine, pr, run=None, settings=None, student="", institution="", test_label="", roll="", mode="Practice", template="glp"):
    """machine: the machine (or test variant) dict; pr: practical() dict; run: the saved test run from the
    'Run a test' tab (res, sample, values, skipped, time) or None for a blank record to fill by hand;
    settings: list of "Label: value unit" lines."""
    name = _t(machine.get("name"), 80)
    now = dt.datetime.now(dt.timezone.utc)
    pdf = _PDF(unit="mm", format="A4")
    pdf.title_text = name
    pdf.set_margins(14, 28, 14)
    pdf.set_auto_page_break(True, 16)
    pdf.set_title(f"ORINNCO practical record - {name}")
    pdf.add_page()

    pdf.set_text_color(*NAVY)
    pdf.set_font("Helvetica", "B", 17)
    pdf.multi_cell(0, 8, f"Experiment: {name}" + (f" - {_t(test_label, 60)}" if test_label else ""),
                   new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    info = [("Student", _t(student, 60) or "____________________"), ("Roll no.", _t(roll, 30) or "__________"),
            ("College / institute", _t(institution, 80) or "____________________"),
            ("Date", (run or {}).get("time") or now.strftime("%Y-%m-%d"))]
    if run:
        info.append(("Sample / task", run.get("sample", "")))
    _kv_table(pdf, info, 50)
    _glp_box(pdf, name, mode, student, roll, (run or {}).get("sample", ""), (run or {}).get("time"), template)

    _heading(pdf, "Aim")
    _para(pdf, pr["aim"])
    _heading(pdf, "Principle")
    _para(pdf, pr["principle"])
    _heading(pdf, "Requirements")
    _list(pdf, pr["need"])
    _heading(pdf, "Safety gear (PPE)")
    _list(pdf, pr["ppe"])
    _heading(pdf, "Procedure")
    n = _list(pdf, pr["before"], numbered=True)
    n = _list(pdf, [d["text"] for d in pr["during"]], numbered=True, start=n)
    _list(pdf, pr["after"], numbered=True, start=n)
    _heading(pdf, "Precautions")
    _list(pdf, pr["precautions"], numbered=True)

    _heading(pdf, "Observations")
    if run:
        res = run["res"]
        if settings:
            _para(pdf, "Machine settings used", 9.5, MUTED, True)
            _kv_table(pdf, [tuple(s.split(": ", 1)) if ": " in s else (s, "") for s in settings])
            pdf.ln(2)
        if res.get("metrics"):
            _para(pdf, "Readings", 9.5, MUTED, True)
            _kv_table(pdf, [(a, b) for a, b in res["metrics"]])
            pdf.ln(2)
        if res.get("table"):
            _para(pdf, "Observation table", 9.5, MUTED, True)
            _grid(pdf, res["table"])
    else:
        _para(pdf, "Run the test in ORINNCO to fill this in automatically, or write your readings here by hand.", 9, MUTED)
        pdf.set_draw_color(*LINE)
        for _ in range(6):
            pdf.cell(0, 8, "", border="B", new_x="LMARGIN", new_y="NEXT")

    _heading(pdf, "Result")
    if run:
        res = run["res"]
        level, text = res["verdict"]
        _para(pdf, res["headline"], 11, bold=True)
        _para(pdf, {"good": "Correct result. ", "warn": "Usable, but not ideal. ", "bad": "Not correct. "}.get(level, "") + text,
              9.5, {"good": GOOD, "warn": WARN, "bad": BAD}.get(level, INK))
        if res.get("explain"):
            _para(pdf, res["explain"], 9, MUTED)
    else:
        pdf.cell(0, 8, "", border="B", new_x="LMARGIN", new_y="NEXT")

    _heading(pdf, "Conclusion")
    if run:
        from core.labtools_practical import conclusion
        _para(pdf, conclusion(machine, run.get("sample"), run["res"]))
    else:
        for _ in range(2):
            pdf.cell(0, 8, "", border="B", new_x="LMARGIN", new_y="NEXT")

    mistakes = []
    if run:
        mistakes += [f"Preparation: {x}" for x in run.get("skipped") or []]
        mistakes += list(run["res"].get("notes") or [])
    if mistakes:
        _heading(pdf, "Mistakes to correct next time")
        _list(pdf, mistakes)

    pdf.ln(10)
    if pdf.get_y() > 255:
        pdf.add_page()
    y = pdf.get_y()
    pdf.set_draw_color(*INK)
    pdf.line(16, y + 10, 76, y + 10)
    pdf.line(134, y + 10, 194, y + 10)
    pdf.set_text_color(*MUTED)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_xy(16, y + 11)
    pdf.cell(60, 5, "Student's signature", align="C")
    pdf.set_xy(134, y + 11)
    pdf.cell(60, 5, "Teacher's signature", align="C")
    return bytes(pdf.output())
