"""Branded, readable PDF downloads for every ORINNCO tool.

Build a document, then hand it to ``download()``:

    doc = Doc("BLAST results", "Query of 120 nt · NCBI nt", kind="BLAST REPORT")
    doc.kv([("Request ID", rid), ("Program", "blastn")])
    doc.table(rows, ["Title", "Accession", "Identity %"])
    download("⬇️ Download results (PDF)", doc, "ORINNCO_BLAST_results.pdf", key="blast_pdf")

Every page carries the ORINNCO logo, the document type, the title, the date and page numbers.
Unicode text (°, ×, Å, µ, Greek letters) is kept by the bundled DejaVu fonts.
"""
import datetime as dt
import os
import re
import unicodedata

from fpdf import FPDF
from fpdf.fonts import FontFace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, "assets", "orinnco-globe.png")
FONTS = os.path.join(ROOT, "assets", "fonts")
NAVY, INK, MUTED, LINE, HEAD, BLUE, CYAN = (11, 16, 34), (24, 30, 48), (100, 110, 132), (218, 225, 238), (234, 241, 255), (31, 110, 220), (111, 205, 255)
ZEBRA = (247, 249, 253)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0000FE00-\U0000FE0F\U0000200D\U00002B00-\U00002BFF\U0001F900-\U0001F9FF]")


def _has_fonts():
    return all(os.path.exists(os.path.join(FONTS, f)) for f in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSansMono.ttf"))


def clean(value, unicode_ok=True, limit=None):
    """Text a PDF font can print: no emoji, no control characters, tidy spaces."""
    s = "" if value is None else str(value)
    s = _EMOJI.sub("", s).replace("\r", "")
    s = "".join(ch for ch in s if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    if not unicode_ok:   # Helvetica fallback: English letters only
        for a, b in (("°", " deg "), ("µ", "u"), ("μ", "u"), ("×", "x"), ("–", "-"), ("—", "-"), ("’", "'"), ("‘", "'"),
                     ("“", '"'), ("”", '"'), ("≥", ">="), ("≤", "<="), ("±", "+/-"), ("→", "->"), ("•", "-"), ("Å", "A"), ("·", "-")):
            s = s.replace(a, b)
        s = unicodedata.normalize("NFKD", s).encode("latin-1", "ignore").decode("latin-1")
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s[:limit] if limit else s


class _PDF(FPDF):
    def __init__(self, kind, title):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.kind, self.doc_title = kind, title
        self.uni = _has_fonts()
        if self.uni:
            self.add_font("Sans", "", os.path.join(FONTS, "DejaVuSans.ttf"))
            self.add_font("Sans", "B", os.path.join(FONTS, "DejaVuSans-Bold.ttf"))
            self.add_font("Mono", "", os.path.join(FONTS, "DejaVuSansMono.ttf"))
            self.sans, self.mono = "Sans", "Mono"
        else:
            self.sans, self.mono = "Helvetica", "Courier"
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(14, 30, 14)
        self.alias_nb_pages()

    def t(self, value, limit=None): return clean(value, self.uni, limit)

    def font(self, size, bold=False, mono=False):
        self.set_font(self.mono if mono else self.sans, "B" if bold and not mono else "", size)

    def header(self):
        self.set_fill_color(*NAVY); self.rect(0, 0, 210, 22, "F")
        if os.path.exists(LOGO): self.image(LOGO, x=12, y=4, w=14, h=14)
        self.set_text_color(255, 255, 255); self.font(15, True); self.set_xy(29, 4.6); self.cell(80, 7, "ORINNCO")
        self.set_text_color(*CYAN); self.font(6.2, True); self.set_xy(29.4, 12.4); self.cell(80, 4, "RESEARCH BEYOND BOUNDARIES")
        self.set_text_color(255, 255, 255); self.font(10.5, True); self.set_xy(96, 5.5); self.cell(100, 6, self.t(self.kind.upper(), 60), align="R")
        sub = self.t(self.doc_title); sub = sub if len(sub) <= 54 else sub[:52].rstrip() + "…" if self.uni else sub[:51].rstrip() + "..."
        self.set_text_color(180, 192, 218); self.font(7.5); self.set_xy(96, 12.3); self.cell(100, 4, sub, align="R")
        self.set_y(30)

    def footer(self):
        self.set_y(-13); self.set_draw_color(*LINE); self.line(14, self.get_y(), 196, self.get_y())
        self.set_text_color(*MUTED); self.font(7.2)
        self.cell(130, 6, self.t("ORINNCO Research  ·  orinnco.com  ·  For learning and research. Verify findings with the original sources."))
        self.cell(52, 6, f"Page {self.page_no()} of {{nb}}", align="R")


class Doc:
    """A readable ORINNCO PDF document. Methods can be chained."""

    def __init__(self, title, subtitle="", kind="ORINNCO REPORT", user=None, when=None):
        self.pdf = _PDF(kind, title); p = self.pdf
        p.set_title(p.t(title, 120)); p.set_author("ORINNCO Research"); p.set_creator("orinnco.com")
        p.add_page()
        p.set_text_color(*NAVY); p.font(17, True); p.multi_cell(0, 8, p.t(title, 200), align="L", new_x="LMARGIN", new_y="NEXT")
        if subtitle:
            p.set_text_color(*MUTED); p.font(10); p.multi_cell(0, 5.4, p.t(subtitle, 400), align="L", new_x="LMARGIN", new_y="NEXT")
        when = when or dt.datetime.now(IST)
        meta = f"Generated {when.strftime('%d %b %Y, %I:%M %p')} IST"
        if user: meta += f"  ·  Prepared for {p.t(user, 80)}"
        p.ln(1); p.set_text_color(*BLUE); p.font(8.2); p.cell(0, 5, meta, new_x="LMARGIN", new_y="NEXT")
        p.set_draw_color(*CYAN); p.set_line_width(0.6); p.line(14, p.get_y() + 1.5, 60, p.get_y() + 1.5); p.set_line_width(0.2)
        p.ln(5)

    # ---------------------------------------------------------------- blocks
    def h(self, text):
        p = self.pdf
        if p.get_y() > 255: p.add_page()
        p.ln(2); p.set_fill_color(*HEAD); p.set_text_color(*NAVY); p.font(10, True)
        p.cell(0, 7.2, "  " + p.t(text, 120).upper(), fill=True, new_x="LMARGIN", new_y="NEXT"); p.ln(2)
        return self

    def p(self, text, size=10, bold=False, color=INK):
        pdf = self.pdf
        if not str(text or "").strip(): return self
        pdf.set_text_color(*color); pdf.font(size, bold)
        pdf.multi_cell(0, size * 0.52, pdf.t(text), align="L", new_x="LMARGIN", new_y="NEXT"); pdf.ln(1.2)
        return self

    def note(self, text): return self.p(text, 8.2, color=MUTED)

    def kv(self, pairs):
        """Label / value rows."""
        p = self.pdf; rows = [(k, v) for k, v in pairs if v not in (None, "")]
        for k, v in rows:
            if p.get_y() > 268: p.add_page()
            y = p.get_y(); p.set_text_color(*MUTED); p.font(9, True); p.set_xy(14, y); p.multi_cell(52, 5.4, p.t(k, 80), align="L")
            y1 = p.get_y(); p.set_text_color(*INK); p.font(9.5); p.set_xy(66, y); p.multi_cell(130, 5.4, p.t(v, 1500), align="L")
            p.set_y(max(y1, p.get_y()) + 0.8); p.set_draw_color(*LINE); p.line(14, p.get_y(), 196, p.get_y()); p.ln(0.8)
        p.ln(1.5)
        return self

    def bullets(self, items, numbered=False, start=1):
        p = self.pdf; p.font(9.6)
        for i, x in enumerate(items, start):
            if not str(x or "").strip(): continue
            mark = f"{i}." if numbered else "•" if p.uni else "-"
            y = p.get_y(); p.set_text_color(*BLUE); p.set_xy(16, y); p.cell(7, 5.3, mark)
            p.set_text_color(*INK); p.set_xy(23, y); p.multi_cell(173, 5.3, p.t(x, 1500), align="L", new_x="LMARGIN", new_y="NEXT")
        p.ln(1.5)
        return self

    def table(self, rows, columns=None, widths=None, max_rows=500, font_size=8.4):
        """rows: list of dicts or list of lists; columns: header labels (and dict keys)."""
        p = self.pdf
        if hasattr(rows, "to_dict"):   # pandas DataFrame
            columns = columns or [str(c) for c in rows.columns]; rows = rows.astype(object).where(rows.notna(), "").values.tolist()
        rows = list(rows or [])[:max_rows]
        if rows and isinstance(rows[0], dict):
            keys = list(columns or rows[0].keys()); rows = [[r.get(k, "") for k in keys] for r in rows]; columns = [str(k) for k in keys]
        if not rows:
            return self.note("No rows.")
        columns = [p.t(str(c).replace("_", " ").strip().capitalize() if str(c).islower() else c, 60) for c in columns]
        data = [[p.t(_fmt(v), 600) for v in r] for r in rows]
        if widths is None:   # share the width by typical text length
            lens = [max(4, min(46, max([len(columns[j])] + [len(r[j]) for r in data[:60]]))) for j in range(len(columns))]
            tot = sum(lens); widths = [w / tot * 182 for w in lens]
        p.font(font_size); p.set_text_color(*INK); p.set_draw_color(*LINE)
        head = FontFace(emphasis="BOLD", color=NAVY, fill_color=HEAD)
        with p.table(col_widths=widths, width=182, align="LEFT", headings_style=head, line_height=font_size * 0.55,
                     cell_fill_color=ZEBRA, cell_fill_mode="ROWS", borders_layout="HORIZONTAL_LINES", padding=1.4,
                     text_align="LEFT", first_row_as_headings=True, repeat_headings=1) as tb:
            hr = tb.row()
            for c in columns: hr.cell(c)
            for r in data:
                row = tb.row()
                for v in r: row.cell(v)
        p.ln(3)
        if len(rows) >= max_rows: self.note(f"Showing the first {max_rows} rows.")
        return self

    def seq(self, sequence, label=None, line=60, block=10):
        """A biological sequence, numbered, in blocks of 10 (easy to read and count)."""
        p = self.pdf; s = re.sub(r"\s+", "", str(sequence or ""))
        if label: self.p(label, 9, True, NAVY)
        if not s: return self.note("Empty sequence.")
        p.font(8.6, mono=True); p.set_text_color(*INK)
        for i in range(0, len(s), line):
            chunk = s[i:i + line]; parts = " ".join(chunk[j:j + block] for j in range(0, len(chunk), block))
            if p.get_y() > 272: p.add_page(); p.font(8.6, mono=True); p.set_text_color(*INK)
            p.set_text_color(*MUTED); p.cell(14, 4.6, str(i + 1).rjust(6)); p.set_text_color(*INK)
            p.cell(0, 4.6, p.t(parts), new_x="LMARGIN", new_y="NEXT")
        p.ln(2); p.set_text_color(*MUTED); p.font(7.8); p.cell(0, 4, f"Length: {len(s)}", new_x="LMARGIN", new_y="NEXT"); p.ln(2)
        return self

    def text(self, plain):
        """Turn a plain-text report into headings, labelled rows, lists and paragraphs."""
        kvs, items, numbered = [], [], False
        def flush():
            nonlocal kvs, items
            if kvs: self.kv(kvs); kvs = []
            if items: self.bullets(items, numbered); items = []
        for raw in str(plain or "").splitlines():
            line = raw.strip()
            if not line or set(line) <= set("=-_·") or line.startswith("ORINNCO Research ·"):
                flush(); continue
            m_num = re.match(r"^(\d+)[.)]\s+(.*)", line)
            if line.startswith(("- ", "• ", "* ")) and re.match(r"^[A-Za-z][A-Za-z0-9 /()%._'-]{0,40}:\s+\S", line[2:]):
                if items: flush()
                k, v = line[2:].split(":", 1); kvs.append((k.strip(), v.strip()))
            elif line.startswith(("- ", "• ", "* ")):
                if kvs or (items and numbered): flush()
                items.append(line[2:]); numbered = False
            elif m_num:
                if kvs or (items and not numbered): flush()
                items.append(m_num.group(2)); numbered = True
            elif (line.isupper() and len(line) < 70) or (line.endswith(":") and len(line) < 50):
                flush(); self.h(line.rstrip(":"))
            elif re.match(r"^[A-Za-z][A-Za-z0-9 /()%.,'-]{0,40}:\s+\S", line):
                if items: flush()
                k, v = line.split(":", 1); kvs.append((k.strip(), v.strip()))
            else:
                flush(); self.p(line)
        flush()
        return self

    def output(self):
        return bytes(self.pdf.output())


def project_report(project, notes):
    """Research project with its notes, as a readable PDF document."""
    doc = Doc(project.get("project_name") or "Research project", "Research project report", kind="RESEARCH REPORT", user=user_name())
    doc.h("Project").kv([("Research field", project.get("research_field") or "Not specified"), ("Status", project.get("status") or "Active"),
                         ("Created", str(project.get("created_at") or "")[:16].replace("T", " ")), ("Notes", len(notes))])
    doc.h("Description").p(project.get("description") or "No description provided.")
    doc.h(f"Research notes ({len(notes)})")
    for i, n in enumerate(notes, 1):
        doc.p(f"{i}. {n.get('title') or 'Untitled note'}", 10.5, True, NAVY)
        doc.p(n.get("content") or "")
        doc.note("Saved: " + str(n.get("created_at") or "")[:16].replace("T", " "))
    return doc.note("Generated with ORINNCO Research. Verify scientific findings against original sources.")


def _fmt(v):
    if isinstance(v, float):
        if v != v: return ""
        if abs(v) and (abs(v) < 1e-3 or abs(v) >= 1e7): return f"{v:.3g}"
        return f"{v:,.4g}" if abs(v) >= 1000 else f"{round(v, 4):g}"
    return "" if v is None else str(v)


def user_name():
    """The signed-in user's name, for the 'Prepared for' line."""
    try:
        import streamlit as st
        u = st.session_state.get("sb_user") or {}
        md = u.get("user_metadata") or {}
        return md.get("full_name") or md.get("name") or ""
    except Exception:
        return ""


def _label(k):
    k = str(k).replace("_", " ").strip()
    return k[:1].upper() + k[1:]


def lab_doc(machine_name, rec=None, pr=None, conclusion=None, sample=None, mode="Practice", roll=""):
    """A virtual-lab practical as a readable record: SOP / GLP box, result, settings, measurements, then aim, procedure and conclusion."""
    from core.glp import glp_rows
    title = f"{machine_name} · practical record" if (rec or conclusion) else f"{machine_name} · practical"
    sub = f"Sample: {sample or (rec or {}).get('sample') or '-'}" if (rec or sample) else "Aim, requirements, precautions and procedure"
    doc = Doc(title, sub, kind="PRACTICAL RECORD", user=user_name())
    doc.h("SOP / GLP record").kv(glp_rows(machine_name, mode, user_name(), roll,
                                          sample or (rec or {}).get("sample") or "", str((rec or {}).get("created_at") or "") or None))
    if rec:
        doc.h("Result").kv([("Machine", rec.get("machine_name") or machine_name), ("Sample", rec.get("sample") or "-"),
                            ("Date", str(rec.get("created_at") or "")[:16].replace("T", " ")), ("Result", rec.get("headline")),
                            ("Verdict", rec.get("verdict"))])
        if rec.get("settings"):
            doc.h("Settings used").kv([(_label(k), v) for k, v in rec["settings"].items()])
        if rec.get("metrics"):
            doc.h("Measurements").table([{"Measurement": a, "Value": b} for a, b in rec["metrics"]], ["Measurement", "Value"], widths=[91, 91])
        if rec.get("result_table"):
            doc.h("Observation table").table(rec["result_table"])
        if rec.get("notes"):
            doc.h("Notes").bullets(rec["notes"])
    if pr:
        doc.h("Aim").p(pr.get("aim"))
        if pr.get("principle"): doc.h("Principle").p(pr["principle"])
        if pr.get("need"): doc.h("Requirements").bullets(pr["need"])
        if pr.get("ppe"): doc.h("Safety gear").bullets(pr["ppe"])
        if pr.get("precautions"): doc.h("Precautions").bullets(pr["precautions"], numbered=True)
        n = 1; doc.h("Procedure")
        for part, items in (("Before", pr.get("before") or []), ("Operating the machine", [d.get("text", "") if isinstance(d, dict) else d for d in pr.get("during") or []]),
                            ("After", pr.get("after") or [])):
            if items:
                doc.p(part, 9.5, True, NAVY); doc.bullets(items, numbered=True, start=n); n += len(items)
    if conclusion:
        doc.h("Conclusion").p(conclusion)
    return doc.note("This is a learning simulation from orinnco.com, not a replacement for real laboratory work.")


def data_doc(machine_name, df, sample=None):
    """The data behind a virtual-lab chart or table."""
    if hasattr(df, "reset_index") and getattr(df.index, "name", None) is not None or (hasattr(df, "index") and not str(df.index.dtype).startswith("int")):
        df = df.reset_index()
    doc = Doc(f"{machine_name} · data", f"Sample: {sample}" if sample else "Readings from the virtual-lab run", kind="LAB DATA", user=user_name())
    return doc.table(df).note("Simulated readings from the ORINNCO virtual lab.")


def download(label, doc, file_name, key=None, container=None, **kwargs):
    """A download button that serves a PDF. `doc` is a Doc, PDF bytes, or a function that returns either."""
    import streamlit as st
    if not file_name.lower().endswith(".pdf"): file_name = re.sub(r"\.[A-Za-z0-9]+$", "", file_name) + ".pdf"

    def data():
        d = doc() if callable(doc) else doc
        return d.output() if isinstance(d, Doc) else d

    lazy = "callable" in (st.download_button.__doc__ or "")   # newer Streamlit builds the file only on click
    return (container or st).download_button(label, data if lazy else data(), file_name=file_name, mime="application/pdf", key=key, **kwargs)
