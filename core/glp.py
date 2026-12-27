"""SOP / GLP header for practical records: instrument ID, calibration due date, reagent lot, mode,
a UTC timestamp, who performed it and who reviewed it. The instrument and lot belong to the virtual lab,
so they are marked as virtual."""
import datetime as dt
import hashlib
import re

TEMPLATES = {"glp": "Standard GLP (Global)", "university": "University Practical Sheet"}


def instrument_code(name):
    """'HPLC System' -> HPLC, 'Real-Time PCR Machine (qPCR)' -> QPCR, 'Refrigerated Centrifuge' -> RC."""
    name = str(name or "Lab instrument")
    m = re.search(r"\(([A-Za-z0-9-]{2,8})\)", name)
    if m:
        return re.sub(r"[^A-Z0-9]", "", m.group(1).upper())[:6]
    words = re.findall(r"[A-Za-z0-9]+", re.sub(r"\(.*?\)", "", name))
    caps = [w for w in words if len(w) >= 2 and w.isupper()]
    if caps:
        return "".join(caps)[:6]
    return "".join(w[0] for w in words[:4]).upper() or "LAB"


def _utc(when):
    """A datetime or saved text such as '2026-12-27 10:15 UTC' as UTC time. Saved times without a zone are UTC."""
    if isinstance(when, str):
        try:
            when = dt.datetime.fromisoformat(when.replace(" UTC", "+00:00").replace("Z", "+00:00"))
        except ValueError:
            when = None
    when = when or dt.datetime.now(dt.timezone.utc)
    return when.replace(tzinfo=dt.timezone.utc) if when.tzinfo is None else when.astimezone(dt.timezone.utc)


def glp_rows(machine_name, mode="Practice", student="", roll="", sample="", when=None, template="glp"):
    """(label, value) rows for the SOP / GLP box. The university sheet adds experiment number, marks and examiner."""
    when = _utc(when)
    code = instrument_code(machine_name)
    lot = int(hashlib.md5(f"{machine_name}|{sample}|{when:%Y%m}".encode()).hexdigest()[:4], 16) % 1000
    due = (when + dt.timedelta(days=90)).strftime("%d %b %Y")
    who = (student or "").strip() or "________________"
    roll = (roll or "").strip()
    rows = [
        ("Instrument ID", f"ORIN-{code}-01 (virtual instrument)"),
        ("Calibration due date", f"{due} (virtual instrument)"),
        ("Reagent lot no.", f"VL-{when:%y%m}-{lot:03d} (virtual lot)"),
        ("Mode", mode or "Practice"),
        ("Timestamp", f"{when:%Y-%m-%d %H:%M} UTC"),
    ]
    if template == "university":
        return rows + [("Performed by (name, roll no.)", f"{who}, roll no. {roll or '________'}"),
                       ("Semester / experiment no.", "________ / ________"), ("Marks", "________ / ________"),
                       ("Checked by (faculty signature, date)", "______________________   Date: ____________")]
    return rows + [("Performed by", who + (f" (ID {roll})" if roll else "")),
                   ("Reviewed by (signature, date)", "______________________   Date: ____________")]
