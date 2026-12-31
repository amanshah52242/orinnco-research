"""The ORINNCO phone app (orinnco.com/practice), for premium members only.

The app is made of static files and runs on the phone. It opens with a personal code that a premium member gets here.
The phone asks the database once a day whether the code still belongs to an active plan (orinnco_app_open), so this
server has nothing to do while the app is used. When the plan ends, the app closes."""
import hashlib
import hmac
import io
import logging

import streamlit as st

log = logging.getLogger("orinnco.app")
URL = "https://orinnco.com/practice/"
MAX_DEVICES = 3
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # 32 letters, no 0/O or 1/I
INSIDE = ("- 🔥 Daily challenge, flashcards, streak and badges\n- 🔬 3D microscope and 3D PCR, also without internet\n"
          "- 📖 Guide to all 182 machines, 6 calculators and a glossary\n- 🦴 Body Lens, and your account pages one tap away")


def is_member():
    """An active paid plan, a college plan, or the owner. A free launch or free credits do not count."""
    from core import billing
    if not st.session_state.get("sb_user"):
        return False
    return bool(billing.has_paid_plan() or billing.has_college_access() or billing._is_admin_user())


def make_code(secret, user_id, version):
    raw = hmac.new(secret.encode(), f"orinnco-app:{user_id}:{version}".encode(), hashlib.sha256).digest()
    return "".join(LETTERS[b % 32] for b in raw[:12])


def code_hash(code):
    return hashlib.sha256(code.encode()).hexdigest()


def pretty(code):
    return "-".join(code[i:i + 4] for i in range(0, 12, 4))


def my_code(new=False):
    """This member's code. new=True: another code; every phone has to enter it again."""
    from core import billing
    if not is_member():
        raise PermissionError("premium members only")
    uid, secret, db = st.session_state["sb_user"]["id"], billing._secret("SUPABASE_SERVICE_ROLE_KEY"), billing.service_client()
    row = (db.table("app_codes").select("version,code_hash,staff").eq("user_id", uid).limit(1).execute().data or [None])[0]
    version = (row["version"] if row else 1) + (1 if new and row else 0)
    code, staff = make_code(secret, uid, version), bool(billing._is_admin_user())
    want = {"version": version, "code_hash": code_hash(code), "staff": staff}
    if row != want:
        db.table("app_codes").upsert({"user_id": uid, **want}, on_conflict="user_id").execute()
    if new:
        db.table("app_devices").delete().eq("user_id", uid).execute()
    return code


def _qr(text):
    import qrcode
    qr = qrcode.QRCode(box_size=5, border=2)
    qr.add_data(text)
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image(fill_color="#0B1022", back_color="#FFFFFF").save(buf, format="PNG")
    return buf.getvalue()


@st.dialog("📲 ORINNCO phone app")
def practice_dialog():
    if not is_member():
        st.markdown("**The phone app is for premium members.** It comes with every paid plan, and with your college's plan.")
        st.markdown(INSIDE)
        if st.button("⭐ See the plans", key="app_plans", type="primary", width="stretch"):
            st.session_state["_orinnco_current_page"] = "pricing.py"
            st.switch_page("pricing.py")
        return
    try:
        code = my_code(new=st.session_state.pop("app_code_new", False))
    except Exception:
        log.exception("app code not made")
        st.error("Your app code could not be made right now. Please try again in a minute.")
        return
    link = f"{URL}?from=app#code={code}"
    st.link_button("📲 Open the app on this phone", link, type="primary", width="stretch")
    st.caption("Then press **Install app** at the top to put it on your home screen.")
    a, b = st.columns([2, 3], vertical_alignment="center")
    a.image(_qr(link), width=150)
    b.markdown("On a computer? Scan this with your phone, or open **orinnco.com/practice** there and type your code:")
    b.code(pretty(code), language=None)
    st.caption(f"The code is only for you and works on up to {MAX_DEVICES} phones or browsers. On iPhone, the app on the home screen "
               "asks for the code once more. When your plan ends, the app closes.")
    if st.button("🔄 New code (removes all my phones)", key="app_code_reset"):
        st.session_state["app_code_new"] = True
        st.rerun(scope="fragment")
