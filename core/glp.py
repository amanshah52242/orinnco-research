"""SOP / GLP header for practical records: instrument ID, calibration due date, reagent lot, mode,
who performed it and a place for the faculty to sign. The instrument and lot belong to the virtual lab,
so they are marked as virtual."""
import datetime as dt
import hashlib
import re

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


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


def glp_rows(machine_name, mode="Practice", student="", roll="", sample="", when=None):
    """(label, value) rows for the SOP / GLP box."""
    when = when or dt.datetime.now(IST)
    if isinstance(when, str):
        try:
            when = dt.datetime.fromisoformat(when[:19].replace(" ", "T"))
        except ValueError:
            when = dt.datetime.now(IST)
    code = instrument_code(machine_name)
    lot = int(hashlib.md5(f"{machine_name}|{sample}|{when:%Y%m}".encode()).hexdigest()[:4], 16) % 1000
    due = (when + dt.timedelta(days=90)).strftime("%d %b %Y")
    who = (student or "").strip() or "________________"
    return [
        ("Instrument ID", f"ORIN-{code}-01 (virtual instrument)"),
        ("Calibration due", f"{due} (virtual instrument)"),
        ("Reagent lot / batch no.", f"VL-{when:%y%m}-{lot:03d} (virtual lot)"),
        ("Mode", mode or "Practice"),
        ("Performed by (name, roll no.)", f"{who}, roll no. {(roll or '').strip() or '________'}"),
        ("Checked by (faculty signature, date)", "______________________   Date: ____________"),
    ]
