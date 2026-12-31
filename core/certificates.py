"""Completion certificates (PDF) for ORINNCO Pro courses.

A Pro student finishes a short quiz. With 70% or more, a certificate is saved in the
`certificates` table (written with the server-side service key, so nobody can fake one)
and a PDF can be downloaded. Anyone can check a certificate ID on the Pricing page.
"""
import datetime as dt
import os
import secrets
import unicodedata

import streamlit as st
from fpdf import FPDF

from core.billing import service_client, site_url, verify_link

PASS_MARK = 0.7

COURSES = {
    "lab_basics": {
        "title": "Lab Skills Basics: Microscope, Centrifuge and Micropipette",
        "hours": 6,
        "questions": [
            ("Which objective lens needs immersion oil?", ["4x", "10x", "40x", "100x"], 3),
            ("Total magnification with a 10x eyepiece and a 40x objective is:", ["50x", "400x", "4000x", "40x"], 1),
            ("When focusing at high power you should use:", ["Only the coarse knob", "Only the fine knob",
                                                             "Both knobs fast", "Neither, move the slide"], 1),
            ("Before starting a centrifuge, the tubes must be:", ["Filled to the top", "Balanced opposite each other",
                                                                  "Left uncapped", "All on one side"], 1),
            ("RCF (g-force) depends on rotor speed and:", ["Tube colour", "Rotor radius", "Room light", "Sample pH"], 1),
            ("On an air-displacement micropipette, the FIRST stop is used to:", ["Eject the tip", "Draw up liquid",
                                                                                   "Blow out the last drop", "Set volume"], 1),
            ("While aspirating, the pipette should be held:", ["Horizontal", "Nearly vertical", "Upside down",
                                                               "At 45 degrees always"], 1),
            ("A standard autoclave cycle sterilises at:", ["60 °C for 1 hour", "100 °C for 5 minutes",
                                                          "121 °C at 15 psi for about 15 minutes", "200 °C dry heat"], 2),
        ],
    },
    "molecular_lab": {
        "title": "Molecular Biology Lab: PCR and Gel Electrophoresis",
        "hours": 6,
        "questions": [
            ("The three main steps of each PCR cycle are:", ["Lysis, wash, elute", "Denaturation, annealing, extension",
                                                            "Transcription, translation, folding", "Cut, paste, ligate"], 1),
            ("Denaturation in PCR usually happens at about:", ["37 °C", "55 °C", "72 °C", "94-98 °C"], 3),
            ("Taq polymerase extends DNA best at about:", ["4 °C", "37 °C", "72 °C", "100 °C"], 2),
            ("After n perfect cycles, one target copy becomes about:", ["n copies", "2n copies", "2^n copies", "n^2 copies"], 2),
            ("In agarose gel electrophoresis DNA moves towards the:", ["Negative electrode (black)",
                                                                      "Positive electrode (red)", "Top of the gel", "Wells"], 1),
            ("DNA moves to that electrode because it is:", ["Positively charged", "Negatively charged (phosphate backbone)",
                                                           "Neutral", "Magnetic"], 1),
            ("In a gel, smaller DNA fragments travel:", ["Less far", "Farther", "The same distance", "Backwards"], 1),
            ("The DNA ladder in one lane is used to:", ["Stain the gel", "Estimate fragment sizes",
                                                       "Cool the buffer", "Cut the DNA"], 1),
        ],
    },
    "clinical_instruments": {
        "title": "Clinical Instruments: ECG and X-ray Basics",
        "hours": 5,
        "questions": [
            ("A standard resting ECG uses how many leads (views)?", ["3", "6", "12", "24"], 2),
            ("The P wave on an ECG shows:", ["Atrial depolarisation", "Ventricular repolarisation",
                                            "Valve closure", "Atrial repolarisation"], 0),
            ("The QRS complex shows:", ["Atrial contraction", "Ventricular depolarisation", "Rest", "Breathing"], 1),
            ("A normal resting adult heart rate is about:", ["20-40 bpm", "60-100 bpm", "120-160 bpm", "180-200 bpm"], 1),
            ("Standard ECG paper speed is:", ["5 mm/s", "25 mm/s", "100 mm/s", "250 mm/s"], 1),
            ("On an X-ray image, bone looks white because it:", ["Absorbs more X-rays", "Lets all X-rays through",
                                                                "Is hot", "Reflects light"], 0),
            ("Raising kVp mainly makes the X-ray beam:", ["Weaker", "More penetrating", "Coloured", "Slower"], 1),
            ("The radiation safety principle ALARA means:", ["As Low As Reasonably Achievable", "Always Leave All Rooms Alone",
                                                            "As Long As Required Always", "Add Lead After Radiation Alert"], 0),
        ],
    },
}


def score(course_id, answers):
    qs = COURSES[course_id]["questions"]
    return sum(1 for (q, _opts, right), a in zip(qs, answers) if a == right) / len(qs)


def issue_certificate(user, full_name, course_id, result):
    cert_id = "ORN-" + secrets.token_hex(4).upper()
    row = {"id": cert_id, "user_id": user["id"], "full_name": full_name.strip()[:80], "course_id": course_id,
           "course_title": COURSES[course_id]["title"], "score": round(result * 100)}
    from core.college_brand import college_stamp
    row.update(college_stamp(user["id"]))
    service_client().table("certificates").insert(row).execute()
    return cert_id


def my_certificates(user_id):
    return (service_client().table("certificates").select("*").eq("user_id", user_id)
            .order("issued_at", desc=True).execute().data) or []


def lookup_certificate(cert_id):
    cert_id = (cert_id or "").strip().upper()
    if not cert_id.startswith("ORN-") or len(cert_id) > 16:
        return None
    rows = (service_client().table("certificates").select("id,full_name,course_id,course_title,score,issued_at,college")
            .eq("id", cert_id).limit(1).execute().data)
    return rows[0] if rows else None


def share_links(cert):
    """(WhatsApp link, LinkedIn "add to profile" link) for a certificate. Both open the public check on orinnco.com."""
    from urllib.parse import quote, urlencode
    url = verify_link(cert["id"])
    title = str(cert.get("course_title") or "ORINNCO certificate")
    text = f"I earned an ORINNCO certificate: {title} ({cert.get('score')}%). Check it here: {url}"
    issued = str(cert.get("issued_at") or "")
    data = {"startTask": "CERTIFICATION_NAME", "name": title, "organizationName": "ORINNCO", "certUrl": url, "certId": cert["id"]}
    if issued[:4].isdigit() and issued[5:7].isdigit():
        data.update(issueYear=issued[:4], issueMonth=str(int(issued[5:7])))
    return "https://wa.me/?text=" + quote(text), "https://www.linkedin.com/profile/add?" + urlencode(data)


def certificate_buttons(cert, key, label="⬇️ Download PDF"):
    """Download, WhatsApp and LinkedIn. The PDF is made only when it is pressed."""
    wa, li = share_links(cert)
    with st.container(horizontal=True, gap="small"):
        st.download_button(label, lambda c=dict(cert): certificate_pdf(c), file_name=f"ORINNCO_{cert['id']}.pdf",
                           mime="application/pdf", key=key, on_click="ignore")
        st.link_button("💬 Share on WhatsApp", wa)
        st.link_button("💼 Add to LinkedIn", li)


def cert_kind(cert):
    """The certificate's type, as printed on it and shown on the verify page."""
    cid = str(cert.get("course_id", ""))
    if cid == "practical_verified":
        return "Verified Practical Certificate"
    if cid.startswith("skill_"):
        return "Lab Skill Certificate"
    return "Course Quiz Certificate"


def practical_scorecard(cert_id):
    """Machines on a Verified Practical Certificate: [{machine, accuracy, seconds, safety}]."""
    import json
    from core.labdata import MACHINES
    try:
        rows = (service_client().table("user_activity").select("detail").eq("kind", "practical_card")
                .eq("machine_id", cert_id).limit(1).execute().data) or []
        card = json.loads(rows[0]["detail"]) if rows else []
    except Exception:
        return []
    out = []
    for item in card:
        try:
            k, acc, secs, safety = (int(x) for x in item[:4])
            out.append({"machine": MACHINES[k]["name"], "accuracy": acc, "seconds": secs, "safety": safety})
        except (ValueError, TypeError, IndexError):
            continue
    return out


def scorecard_rows(card):
    """The scorecard as table rows for the app."""
    return [{"Machine": c["machine"], "Accuracy": f"{c['accuracy']}%", "Time": f"{c['seconds'] // 60}:{c['seconds'] % 60:02d}",
             "Safety mistakes": c["safety"]} for c in card]


def _latin(text):
    """The PDF font supports English letters only: "Kumār" becomes "Kumar"."""
    plain = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return plain.strip() or "ORINNCO Student"


def _wording(cert, generated, hours):
    """The sentences of a certificate, the same with and without a college."""
    skill = str(cert.get("course_id", "")).startswith("skill_")
    practical = cert.get("course_id") == "practical_verified"
    extra = f"  -  about {hours} hours of guided practice" if hours else (f"  -  {generated}" if generated else "")
    return {
        "kind": cert_kind(cert), "practical": practical,
        "line": "has passed the no-hint practical exam, with no safety mistakes, on these machines:" if practical
        else "has passed the timed hands-on practical exam (no hints) for" if skill
        else "has passed the final quiz of the virtual lab course",
        "title": cert["course_title"].split(":", 1)[-1].strip() if practical else cert["course_title"],
        "detail": f"Average accuracy: {cert['score']}%  -  safety mistakes: 0  -  scorecard for each machine on the verify page" if practical
        else f"Exam score: {cert['score']}%  -  safety gear, order of steps, machine settings and time" if skill
        else f"Final quiz score: {cert['score']}%{extra}"}


def certificate_pdf(cert):
    """Build a one-page landscape A4 certificate. Returns PDF bytes.

    A student of a college that gave its logo gets both logos; everybody else gets the ORINNCO certificate."""
    issued = cert.get("issued_at") or dt.datetime.now(dt.timezone.utc).isoformat()
    issued_on = dt.datetime.fromisoformat(str(issued).replace("Z", "+00:00")).strftime("%d %B %Y")
    hours = next((c["hours"] for c in COURSES.values() if c["title"] == cert["course_title"]), None)
    try:
        from core.courses import extra_line
        generated = extra_line(str(cert.get("course_id", "")))
    except Exception:
        generated = ""
    words = _wording(cert, generated, hours)
    from core.college_brand import brand_for, college_certificate_pdf
    brand = brand_for(cert)
    if brand:
        return college_certificate_pdf(dict(cert, issued_at=issued), brand, words)

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(False)
    pdf.add_page()
    pdf.set_fill_color(11, 16, 34)
    pdf.rect(0, 0, 297, 210, "F")
    pdf.set_draw_color(125, 211, 252)
    pdf.set_line_width(1.2)
    pdf.rect(10, 10, 277, 190)
    pdf.set_line_width(0.4)
    pdf.rect(14, 14, 269, 182)

    logo = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "orinnco-globe.png")
    if os.path.exists(logo):
        pdf.image(logo, x=(297 - 13) / 2, y=16.5, w=13, h=13)
    pdf.set_text_color(125, 211, 252)
    pdf.set_font("Helvetica", "B", 30)
    pdf.set_xy(0, 30)
    pdf.cell(297, 14, "ORINNCO", align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_xy(0, 45)
    pdf.cell(297, 6, "SCIENCE  -  TECHNOLOGY  -  DISCOVERY", align="C")

    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_xy(0, 64)
    pdf.cell(297, 12, cert_kind(cert), align="C")
    pdf.set_font("Helvetica", "", 13)
    pdf.set_xy(0, 82)
    pdf.cell(297, 8, "This is to certify that", align="C")

    pdf.set_text_color(251, 191, 36)
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_xy(0, 94)
    pdf.cell(297, 14, _latin(cert["full_name"]), align="C")

    practical = words["practical"]
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "", 13)
    pdf.set_xy(0, 114)
    pdf.cell(297, 8, words["line"], align="C")
    pdf.set_font("Helvetica", "B", 16 if not practical else 13)
    pdf.set_xy(20, 124)
    pdf.multi_cell(257, 9 if not practical else 7, _latin(words["title"]), align="C")
    pdf.set_font("Helvetica", "", 12)
    pdf.set_xy(0, 146)
    pdf.cell(297, 7, words["detail"], align="C")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(169, 185, 221)
    pdf.set_xy(24, 170)
    pdf.cell(120, 6, f"Issued on: {issued_on}")
    pdf.set_xy(24, 177)
    pdf.cell(120, 6, f"Certificate ID: {cert['id']}")
    try:  # QR code: scan to check it at orinnco.com/verify
        import io
        import qrcode
        qr = qrcode.QRCode(box_size=4, border=1)
        qr.add_data(verify_link(cert['id']))
        qr.make(fit=True)
        buf = io.BytesIO()
        qr.make_image(fill_color="#0B1022", back_color="#FFFFFF").save(buf, format="PNG")
        buf.seek(0)
        pdf.image(buf, x=247, y=160, w=26, h=26)
        pdf.set_xy(193, 168)
        pdf.cell(52, 6, "Scan to verify", align="R")
        pdf.set_xy(153, 175)
        pdf.cell(92, 6, _latin("or open " + site_url().split("//")[-1] + "/verify"), align="R")
    except Exception:
        pdf.set_xy(153, 170)
        pdf.cell(120, 6, "Verify at:", align="R")
        pdf.set_xy(153, 177)
        pdf.cell(120, 6, _latin(site_url().split("//")[-1] + "/verify  (enter the certificate ID)"), align="R")
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_xy(0, 188)
    pdf.cell(297, 5, "Simulation-based learning certificate. It is not a university degree or a professional licence.", align="C")
    return bytes(pdf.output())
