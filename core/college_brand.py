"""A college's logo and certificate design, and the certificate with both logos.

Only an admin of that college (Dean, HOD, lab instructor) or the ORINNCO owner can save it: save_brand()
asks the database again who the signed-in person is, so hiding the button is not the only protection.
Students only see the logo. Without the college's permission tick nothing is saved, and certificates of
people without a college stay as they are.
"""
import base64
import binascii
import datetime as dt
import io
import logging
import os
import unicodedata

import streamlit as st

from core.billing import service_client

log = logging.getLogger("orinnco.brand")
TABLE = "college_branding"
MAX_UPLOAD = 2 * 1024 * 1024
MAX_PIXELS = 25_000_000
LOGO_SIDE = 420
STYLES = {"dark": "Dark blue", "light": "White (good for printing)"}
TAGLINE = "SCIENCE  -  TECHNOLOGY  -  DISCOVERY"
MOTTO = "RESEARCH BEYOND BOUNDARIES"
PERMISSION = "I am authorised by this institution to give its name and logo to ORINNCO for its students' certificates."


class BrandError(ValueError):
    """A message to show as it is."""


# ------------------------------------------------------------------ logo
def clean_logo(data):
    """Check an uploaded picture and return it as a small PNG (base64 text). The file itself is never kept."""
    from PIL import Image
    if not data:
        raise BrandError("Please choose a logo.")
    if len(data) > MAX_UPLOAD:
        raise BrandError("The logo is too big. Please use a file under 2 MB.")
    try:
        im = Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"])
        if im.width * im.height > MAX_PIXELS:
            raise BrandError("The logo has too many pixels. Please use a smaller picture.")
        if min(im.size) < 80:
            raise BrandError("The logo is too small. Please use at least 80 x 80 pixels.")
        im = im.convert("RGBA")
    except BrandError:
        raise
    except Exception:
        raise BrandError("This file could not be read. Please use a PNG, JPG or WebP picture.")
    im.thumbnail((LOGO_SIDE, LOGO_SIDE), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, "PNG")
    return base64.b64encode(out.getvalue()).decode()


def logo_bytes(brand):
    try:
        return base64.b64decode((brand or {}).get("logo_png") or "", validate=True) or None
    except (binascii.Error, ValueError):
        return None


def logo_html(brand, name=""):
    """The logo as a picture for the page (always our own PNG, so nothing from the upload reaches the page)."""
    import html
    if not logo_bytes(brand):
        return ""
    return (f'<img class="cp-logo" alt="{html.escape(name, quote=True)} logo" '
            f'src="data:image/png;base64,{brand["logo_png"]}">')


# ------------------------------------------------------------------ read and save
@st.cache_data(ttl=300, show_spinner=False)
def _brand(college_id):
    db = service_client()
    rows = db.table(TABLE).select("*").eq("college_id", college_id).limit(1).execute().data or []
    if rows:
        return rows[0]
    room = db.table("colleges").select("contract_id").eq("id", college_id).limit(1).execute().data or []
    if not room or not room[0].get("contract_id"):
        return None
    rows = db.table(TABLE).select("*").eq("contract_id", room[0]["contract_id"]).limit(1).execute().data or []
    return rows[0] if rows else None


def get_brand(college_id):
    """The college's own design, or the one given in its application form, or None."""
    if not college_id:
        return None
    try:
        return _brand(str(college_id))
    except Exception as exc:
        log.warning("college design could not be read: %s", exc)
        return None


def may_edit(college_id):
    """True for an admin of this very college, or the owner. Read fresh from the database."""
    from core import college as C
    from core.admin_tools import verify_admin
    if verify_admin():
        return True
    mem = C.my_membership(force=True)
    return bool(C.is_admin_member(mem) and str(mem["college"]["id"]) == str(college_id) and C.college_active(mem["college"]))


def _text(value, size):
    return " ".join(str(value or "").split())[:size] or None


def _row(fields, by):
    if not fields.get("permission"):
        raise BrandError("Please tick the box that you may give this logo.")
    if fields.get("style") not in STYLES:
        raise BrandError("Unknown certificate style.")
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    return {"department": _text(fields.get("department"), 100), "signatory_name": _text(fields.get("signatory_name"), 80),
            "signatory_title": _text(fields.get("signatory_title"), 80), "style": fields["style"],
            "permission_by": (by or "-")[:150], "permission_at": now, "updated_at": now}


def _profile_photo(college_id):
    """The college's profile photo from our own storage (never from an address someone typed)."""
    db = service_client()
    rows = db.table("colleges").select("profile_photo_url").eq("id", str(college_id)).limit(1).execute().data or []
    name = ((rows[0].get("profile_photo_url") if rows else "") or "").split("?")[0].rsplit("/", 1)[-1]
    if not name:
        raise BrandError("The college has no profile photo yet. Please upload a logo.")
    return db.storage.from_("college-profiles").download(f"{college_id}/{name}")


def save_brand(college_id, fields, upload=None, by=""):
    """Save a college's design. upload: the bytes of a new logo, or None to keep the present one."""
    if not may_edit(college_id):
        raise BrandError("Only the admins of this college can change its logo.")
    row = _row(fields, by)
    old = _brand(str(college_id)) or {}
    if not upload and fields.get("use_photo"):
        upload = _profile_photo(college_id)
    row["logo_png"] = clean_logo(upload) if upload else (None if fields.get("remove_logo") else old.get("logo_png"))
    service_client().table(TABLE).upsert(dict(row, college_id=str(college_id)), on_conflict="college_id").execute()
    _brand.clear()


def save_application_brand(contract_id, upload, fields, by):
    """The logo given in the application form. It is used from the day the college is switched on."""
    row = dict(_row(fields, by), logo_png=clean_logo(upload), contract_id=str(contract_id))
    service_client().table(TABLE).upsert(row, on_conflict="contract_id").execute()
    _brand.clear()


def application_brand(contract_id):
    try:
        rows = service_client().table(TABLE).select("*").eq("contract_id", str(contract_id)).limit(1).execute().data or []
        return rows[0] if rows else None
    except Exception:
        return None


# ------------------------------------------------------------------ certificates
def college_stamp(user_id):
    """{'college': {...}} to save with a new certificate of a student of an active college, else {}."""
    try:
        from core import college as C
        mem = C.my_membership()
        if not C.is_student_member(mem) or mem["member"].get("user_id") != user_id or not C.college_active(mem["college"]):
            return {}
        m, c = mem["member"], mem["college"]
        return {"college": {"id": str(c["id"]), "name": c["name"], "roll_no": m.get("roll_no"), "class_name": m.get("class_name")}}
    except Exception as exc:  # the certificate matters more than the logo
        log.warning("certificate saved without its college: %s", exc)
        return {}


def brand_for(cert):
    """The design for this certificate, or None for the ordinary ORINNCO certificate."""
    room = cert.get("college") or {}
    return get_brand(room.get("id")) if room.get("name") else None


def pdf_text(value):
    """The PDF font has English letters only."""
    return unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode().strip()


PALETTES = {
    "dark": {"page": (11, 16, 34), "line": (125, 211, 252), "brand": (125, 211, 252), "text": (255, 255, 255),
             "name": (251, 191, 36), "soft": (169, 185, 221), "rule": (60, 80, 120)},
    "light": {"page": (255, 255, 255), "line": (23, 78, 140), "brand": (23, 78, 140), "text": (20, 28, 50),
              "name": (146, 64, 14), "soft": (71, 85, 115), "rule": (190, 200, 220)},
}


def college_certificate_pdf(cert, brand, wording, sample=False):
    """Landscape A4: ORINNCO on the left, the college on the right, the college's student in the middle."""
    from fpdf import FPDF

    from core.billing import site_url, verify_link
    room, look = cert["college"], PALETTES.get(brand.get("style"), PALETTES["dark"])
    issued = dt.datetime.fromisoformat(str(cert["issued_at"]).replace("Z", "+00:00")).strftime("%d %B %Y")
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(False)
    pdf.add_page()

    def put(text, y, size, style="", color="text", x=20, w=257, align="C", h=7, low=7):
        """One line that shrinks until it fits its box."""
        text = pdf_text(text)
        while True:
            pdf.set_font("Helvetica", style, size)
            if size <= low or pdf.get_string_width(text) <= w - 2:
                break
            size -= 0.5
        while len(text) > 4 and pdf.get_string_width(text) > w - 2:
            text = text[:-4].rstrip() + "..."
        pdf.set_text_color(*look[color])
        pdf.set_xy(x, y)
        pdf.cell(w, h, text, align=align)

    pdf.set_fill_color(*look["page"])
    pdf.rect(0, 0, 297, 210, "F")
    pdf.set_draw_color(*look["line"])
    pdf.set_line_width(1.2)
    pdf.rect(10, 10, 277, 190)
    pdf.set_line_width(0.4)
    pdf.rect(14, 14, 269, 182)

    globe = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "orinnco-globe.png")
    if os.path.exists(globe):
        pdf.image(globe, x=22, y=20, w=25, h=25)
    put("ORINNCO", 20, 24, "B", "brand", 50, 80, "L", 11)
    put(TAGLINE, 31.5, 8.5, "", "brand", 50, 80, "L", 5)
    put(MOTTO, 37.5, 8.5, "B", "text", 50, 80, "L", 5)

    logo, right = logo_bytes(brand), 275
    if logo:
        from PIL import Image
        with Image.open(io.BytesIO(logo)) as im:
            ratio = im.width / im.height
        pdf.set_fill_color(255, 255, 255)
        pdf.rect(248, 19, 27, 27, "F", round_corners=True, corner_radius=2.5)
        w, h = (24, 24 / ratio) if ratio >= 1 else (24 * ratio, 24)
        pdf.image(io.BytesIO(logo), x=261.5 - w / 2, y=32.5 - h / 2, w=w, h=h)
        right = 244
    name, x = pdf_text(room["name"]), 134
    pdf.set_font("Helvetica", "B", 12)
    if pdf.get_string_width(name) > right - x - 2:  # a long name goes on two lines
        words, first = name.split(), []
        while words and pdf.get_string_width(" ".join(first + [words[0]])) <= right - x - 2:
            first.append(words.pop(0))
        if first:
            put(" ".join(first), 20, 12, "B", "text", x, right - x, "R", 6)
            put(" ".join(words), 26, 12, "B", "text", x, right - x, "R", 6)
        else:
            put(name, 23, 12, "B", "text", x, right - x, "R", 8)
    else:
        put(name, 21, 17, "B", "text", x, right - x, "R", 9)
    if brand.get("department"):
        put(brand["department"], 34, 10, "", "soft", x, right - x, "R", 6)
    pdf.set_draw_color(*look["rule"])
    pdf.line(22, 51, 275, 51)

    put(wording["kind"], 58, 25, "B", h=12)
    put("This is to certify that", 75, 13, h=8)
    put(pdf_text(cert["full_name"]) or "ORINNCO Student", 84, 28, "B", "name", h=14)
    about = [f"Roll No. {room['roll_no']}" if room.get("roll_no") else "", room.get("class_name") or ""]
    put("   |   ".join(x for x in about if x), 99, 12, "", "soft")
    put(wording["line"], 109, 13, h=8)
    pdf.set_text_color(*look["text"])
    pdf.set_font("Helvetica", "B", 13 if wording["practical"] else 16)
    pdf.set_xy(26, 119)
    pdf.multi_cell(245, 7 if wording["practical"] else 8.5, pdf_text(wording["title"]), align="C")
    put(wording["detail"], max(141, pdf.get_y() + 2), 11.5)

    put(f"Issued on: {issued}", 170, 10, "", "soft", 24, 78, "L", 6)
    put(f"Certificate ID: {cert['id']}", 177, 10, "", "soft", 24, 78, "L", 6)
    if brand.get("signatory_name") or brand.get("signatory_title"):
        pdf.set_draw_color(*look["soft"])
        pdf.line(106, 169, 191, 169)
        put(brand.get("signatory_name") or brand["signatory_title"], 170, 10.5, "B", "text", 104, 89, h=6)
        if brand.get("signatory_name") and brand.get("signatory_title"):
            put(brand["signatory_title"], 176, 9.5, "", "soft", 104, 89, h=5)
    where = site_url().split("//")[-1] + "/verify"
    try:
        import qrcode
        qr = qrcode.QRCode(box_size=4, border=1)
        qr.add_data(site_url() + "/verify" if sample else verify_link(cert["id"]))
        qr.make(fit=True)
        buf = io.BytesIO()
        qr.make_image(fill_color="#0B1022", back_color="#FFFFFF").save(buf, format="PNG")
        buf.seek(0)
        pdf.image(buf, x=247, y=160, w=26, h=26)
        put("Scan to verify", 168, 10, "", "soft", 195, 50, "R", 6)
        put(where, 175, 10, "", "soft", 195, 50, "R", 6)
    except Exception:
        put(f"Verify at: {where}", 175, 10, "", "soft", 195, 78, "R", 6)
    put("Practical skills certificate issued by ORINNCO, earned through the institution named above. "
        "It is not a university degree or a professional licence.", 188.5, 8, "I", "soft", h=5)
    if sample:
        with pdf.local_context(fill_opacity=0.16):
            with pdf.rotation(28, 148, 110):
                put("SAMPLE", 92, 115, "B", "soft", h=36)
    return bytes(pdf.output())


def sample_pdf(college, brand):
    """What the college's certificates will look like."""
    cert = {"id": "ORN-SAMPLE", "full_name": "Student Name", "issued_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "college": {"id": str(college["id"]), "name": college["name"], "roll_no": "001", "class_name": "Class name"}}
    return college_certificate_pdf(cert, brand, {
        "kind": "Verified Practical Certificate", "practical": True,
        "line": "has passed the no-hint practical exam, with no safety mistakes, on these machines:",
        "title": "Compound Microscope, UV-Visible Spectrophotometer, Refrigerated Centrifuge",
        "detail": "Average accuracy: 94%  -  safety mistakes: 0"}, sample=True)


# ------------------------------------------------------------------ the form on the college dashboard
def render_editor(college, by):
    """Shown only on the admins' and the owner's dashboard; save_brand() checks the person again."""
    cid, brand = college["id"], get_brand(college["id"]) or {}
    with st.expander("🎨 College logo and certificate design", expanded=not brand):
        st.caption("Your logo appears on this dashboard, on your students' college page and on their certificates, next to "
                   "ORINNCO's. Only the admins of your college can change it.")
        note = st.session_state.pop(f"cb_note_{cid}", None)
        if note:
            st.success(note)
        with st.form(f"cb_form_{cid}"):
            a, b = st.columns([1, 2])
            with a:
                if logo_bytes(brand):
                    st.image(logo_bytes(brand), width=130, caption="Present logo")
                else:
                    st.info("No logo yet.")
            up = b.file_uploader("New logo (PNG, JPG or WebP, under 2 MB)" if logo_bytes(brand) else "Logo (PNG, JPG or WebP, under 2 MB)",
                                 type=["png", "jpg", "jpeg", "webp"], key=f"cb_file_{cid}")
            remove = b.checkbox("Remove the present logo", key=f"cb_remove_{cid}") if logo_bytes(brand) else False
            photo = b.checkbox("Use the college profile photo as the logo", key=f"cb_photo_{cid}") if college.get("profile_photo_url") else False
            c, d = st.columns(2)
            fields = {
                "department": c.text_input("Department (under the college name)", value=brand.get("department") or "", max_chars=100),
                "style": d.selectbox("Certificate style", list(STYLES), format_func=STYLES.get,
                                     index=list(STYLES).index(brand.get("style") or "dark")),
                "signatory_name": c.text_input("Name under the signature line", value=brand.get("signatory_name") or "", max_chars=80,
                                               placeholder="Dr A. Perera"),
                "signatory_title": d.text_input("Designation", value=brand.get("signatory_title") or "", max_chars=80,
                                                placeholder="Head of Department"),
                "remove_logo": remove, "use_photo": photo,
                "permission": st.checkbox(PERMISSION, key=f"cb_ok_{cid}"),
            }
            st.caption("Please write in English letters: the certificate cannot print other scripts yet.")
            sent = st.form_submit_button("Save", type="primary")
        if sent:
            try:
                save_brand(cid, fields, up.getvalue() if up else None, by)
                st.session_state[f"cb_note_{cid}"] = "Saved. New downloads of your students' certificates use this design."
                st.rerun()
            except BrandError as exc:
                st.warning(str(exc))
            except Exception:
                log.exception("college design not saved")
                st.error("This could not be saved right now. Please try again.")
        if brand:
            st.download_button("👀 Download a sample certificate (PDF)", sample_pdf(college, brand), "ORINNCO_sample_certificate.pdf",
                               "application/pdf", key=f"cb_sample_{cid}")
