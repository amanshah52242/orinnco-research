"""College portal data: colleges with Premium, their two admins, students, homework / classwork,
submissions and student activity (Supabase tables from 20261220120000_college_portal.sql).

Every query here uses the server-side service key, so the checks of who may do what live in
these functions:
- the owner (Admin panel email) sees and manages every college;
- a college has two admins, a Dean and a second admin (HOD or Lab instructor), who see only
  their own college: its students, their activity and submissions, and give homework / classwork;
- a student sees only their own college's tasks and their own submissions.
Students and admins of an active college get Premium through it (subscriptions.plan = 'college').
"""
import csv
import datetime as dt
import functools
import json
import logging
import re
import secrets
import time

import streamlit as st

from core.billing import service_client

log = logging.getLogger("orinnco.college")

ADMIN_ROLES = ("dean", "hod", "lab_instructor")
SECOND_ADMIN_ROLES = ("hod", "lab_instructor")
ROLE_LABELS = {"dean": "Dean", "hod": "HOD", "lab_instructor": "Lab instructor", "student": "Student"}
TIERS = {"department": ("Department plan", 100), "campus": ("Campus plan", 300), "custom": ("Custom plan", None)}
KIND_LABELS = {"homework": "Homework", "classwork": "Classwork"}
ACTIVITY_LABELS = {
    "machine_open": "Opened a machine", "practical_open": "Opened the hands-on practical", "test_run": "Ran a test",
    "result_saved": "Saved a result", "submission": "Submitted work", "certificate": "Earned a certificate",
    "joined_college": "Joined the college", "college_deleted": "Deleted a college",
    "viva": "Practised a viva", "exam": "Took a practical exam", "lab_record": "Downloaded a lab record",
}
MEMBER_CACHE = "college_member_cache"
NOTES_CACHE, NOTES_SECONDS = "college_notes_cache", 60  # the bell is drawn on every click
CACHE_SECONDS = 300
EMAIL_RE = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$")
CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I, easy to read aloud
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


class CollegeError(ValueError):
    """A message to show the user (seat limit reached, email already in a college, ...)."""


# ------------------------------------------------------------------ helpers
def _now():
    return dt.datetime.now(dt.timezone.utc)


def parse_time(value):
    if not value:
        return None
    if isinstance(value, dt.datetime):
        return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)
    try:
        t = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def ist(value, fmt="%d %b %Y, %I:%M %p"):
    t = parse_time(value)
    return t.astimezone(IST).strftime(fmt) if t else "-"


def _user():
    return st.session_state.get("sb_user") or None


def clean_email(email):
    return (email or "").strip().strip("<>").lower()


def valid_email(email):
    return bool(EMAIL_RE.match(email or ""))


def _db():
    return service_client()


def _rows(query):
    return query.execute().data or []


def _jsonable(x):
    return json.loads(json.dumps(x, default=str))


def new_join_code():
    return "".join(secrets.choice(CODE_CHARS) for _ in range(8))


@st.cache_data(ttl=300, show_spinner=False)
def _tables_ready():
    try:
        service_client().table("colleges").select("id").limit(1).execute()
        service_client().table("user_activity").select("id").limit(1).execute()
        return True
    except Exception as exc:  # migration not run yet, or no service key
        log.info("college portal tables not ready: %s", exc)
        return False


def ready():
    return _tables_ready()


def clear_caches():
    st.session_state.pop(MEMBER_CACHE, None)
    for fn in (_users_by_email, college_overview_rows):
        try:
            fn.clear()
        except Exception:
            pass


def college_active(college):
    if not college or college.get("status") != "active":
        return False
    end = parse_time(college.get("valid_until"))
    return end is None or end > _now()


# ------------------------------------------------------------------ users and Premium
@st.cache_data(ttl=60, show_spinner=False)
def _users_by_email():
    from core.admin_tools import list_users
    return {(u["email"] or "").lower(): {"id": u["id"], "name": u.get("name") or "", "institution": u.get("institution") or ""}
            for u in list_users() if u.get("email")}


def _subscription(user_id):
    rows = _rows(_db().table("subscriptions").select("*").eq("user_id", user_id).limit(1))
    return rows[0] if rows else None


def _grant_college_plan(user_id, college):
    """Premium through the college, until the college plan ends. A longer plan of the user's own is kept."""
    if not user_id or not college_active(college):
        return
    from core.admin_tools import _upsert_subscription
    try:
        row = _subscription(user_id)
        end = parse_time(college["valid_until"])
        if row and row.get("status") == "active" and row.get("source") != "college":
            own_end = parse_time(row.get("current_period_end"))
            if row.get("plan") == "researcher":
                # Keep the higher individual entitlement. The college membership itself
                # continues to provide lab/college access while the researcher plan is active.
                return
            if row.get("plan") == "pro" and (own_end is None or (end and own_end >= end)):
                return  # their own Pro lasts at least as long as the college entitlement
        _upsert_subscription(user_id, plan="college", status="active", current_period_end=college["valid_until"],
                             source="college", note=f"Premium through {college['name']}"[:300], launch_excluded=False)
    except Exception as exc:
        log.warning("college plan not granted to %s: %s", user_id, exc)
    _forget_plan(user_id)


def _remove_college_plan(user_id):
    """End Premium that came from the college (a plan the user bought is not touched)."""
    if not user_id:
        return
    from core.admin_tools import _upsert_subscription
    try:
        row = _subscription(user_id)
        if row and row.get("source") == "college":
            _upsert_subscription(user_id, plan="free", status="cancelled", current_period_end=_now().isoformat(),
                                 source="college", note="College access ended")
    except Exception as exc:
        log.warning("college plan not removed from %s: %s", user_id, exc)
    _forget_plan(user_id)


def _forget_plan(user_id):
    me = _user()
    if me and me.get("id") == user_id:
        st.session_state.pop("plan_cache", None)


# ------------------------------------------------------------------ the signed-in user's college
def my_membership(force=False):
    """{'member': row, 'college': row} for the signed-in user, or None. Cached for 5 minutes.

    An email that a college admin invited before the person had an account is linked here, the
    first time that person is signed in, and they get Premium through the college."""
    user = _user()
    if not user or not ready():
        return None
    cached = st.session_state.get(MEMBER_CACHE)
    if cached and not force and cached["user"] == user["id"] and time.time() < cached["until"]:
        return cached["value"]
    value = None
    try:
        db = _db()
        rows = _rows(db.table("college_members").select("*").eq("user_id", user["id"]).limit(1))
        if not rows and user.get("email"):
            rows = _rows(db.table("college_members").select("*").eq("email", clean_email(user["email"])).limit(1))
            if rows and not rows[0].get("user_id"):
                name = rows[0].get("full_name") or user.get("full_name") or ""
                db.table("college_members").update({"user_id": user["id"], "full_name": name[:120]}).eq("id", rows[0]["id"]).execute()
                rows[0] = dict(rows[0], user_id=user["id"], full_name=name)
                college = get_college(rows[0]["college_id"])
                _grant_college_plan(user["id"], college)
                _log(user["id"], college and college["id"], "joined_college", None, college and college["name"])
            elif rows and rows[0].get("user_id") != user["id"]:
                rows = []  # that email row belongs to another account
        if rows:
            college = get_college(rows[0]["college_id"])
            if college:
                value = {"member": rows[0], "college": college}
    except Exception as exc:
        log.warning("college membership lookup failed: %s", exc)
    st.session_state[MEMBER_CACHE] = {"user": user["id"], "value": value, "until": time.time() + CACHE_SECONDS}
    return value


def is_admin_member(mem):
    return bool(mem and mem["member"]["role"] in ADMIN_ROLES)


def is_student_member(mem):
    return bool(mem and mem["member"]["role"] == "student")


# ------------------------------------------------------------------ who may change a college
ADMIN_FIELDS = ("name", "city", "profile_website", "profile_email", "profile_phone", "profile_description", "profile_photo_url")


def require_manager(college_id, owner_only=False):
    """'admin' (an admin of this very college) or 'owner'; everybody else gets a CollegeError.

    Read fresh from the database at every change, so no screen, old tab or cached role can let a student in.
    A person who is a student in a college is never treated as anything else here."""
    from core.admin_tools import verify_admin
    mem = my_membership(force=True)
    if not is_student_member(mem):
        if not owner_only and is_admin_member(mem) and str(mem["college"]["id"]) == str(college_id):
            return "admin"
        if verify_admin():
            return "owner"
    raise CollegeError("Only the admins of this college can change this.")


def _managers_only(fn=None, *, owner_only=False):
    """For every function that changes a college: its first argument is the college."""
    if fn is None:
        return functools.partial(_managers_only, owner_only=owner_only)

    @functools.wraps(fn)
    def checked(college, *args, **kwargs):
        who = require_manager(college["id"], owner_only)
        if fn.__name__ == "update_college" and who != "owner":
            kwargs = {k: v for k, v in kwargs.items() if k in ADMIN_FIELDS}  # seats, dates and status are the owner's
        return fn(college, *args, **kwargs)
    return checked


# ------------------------------------------------------------------ colleges (owner)
def list_colleges():
    return _rows(_db().table("colleges").select("*").order("created_at", desc=True))


def get_college(college_id):
    if not college_id:
        return None
    rows = _rows(_db().table("colleges").select("*").eq("id", college_id).limit(1))
    return rows[0] if rows else None


def _valid_until(value):
    if isinstance(value, dt.datetime):
        t = value
    elif isinstance(value, dt.date):
        t = dt.datetime.combine(value, dt.time(23, 59), tzinfo=IST)
    else:
        t = parse_time(value)
    if not t:
        raise CollegeError("Please choose the date until which the college plan is valid.")
    return t.astimezone(dt.timezone.utc).isoformat()


def create_college(name, tier, seat_limit, valid_until, dean_email, dean_name="", second_email="", second_name="",
                   second_role="hod", city="", note="", by=""):
    """The owner adds a college after it buys (or is given) the college plan, with its two admins."""
    name = (name or "").strip()
    if len(name) < 2:
        raise CollegeError("Please enter the college name.")
    if tier not in TIERS:
        raise CollegeError("Unknown plan.")
    seats = int(seat_limit or TIERS[tier][1] or 0)
    if seats < 1:
        raise CollegeError("Please enter how many students the plan covers.")
    dean_email, second_email = clean_email(dean_email), clean_email(second_email)
    if not valid_email(dean_email):
        raise CollegeError("Please enter the Dean's email.")
    if second_email and not valid_email(second_email):
        raise CollegeError("The second admin's email is not valid.")
    if second_email and second_email == dean_email:
        raise CollegeError("The two admins need two different emails.")
    if second_role not in SECOND_ADMIN_ROLES:
        raise CollegeError("The second admin must be an HOD or a Lab instructor.")
    for email in filter(None, (dean_email, second_email)):
        if _member_by_email(email):
            raise CollegeError(f"{email} is already in a college on ORINNCO.")
    row = {"name": name[:150], "tier": tier, "seat_limit": seats, "valid_until": _valid_until(valid_until),
           "status": "active", "city": (city or "").strip()[:100] or None, "note": (note or "").strip()[:1000] or None}
    college = None
    for _ in range(5):  # a new join code until it is unique
        try:
            college = _rows(_db().table("colleges").insert(dict(row, join_code=new_join_code())))[0]
            break
        except Exception as exc:
            if "join_code" not in str(exc):
                raise
    if not college:
        raise CollegeError("Could not create the college, please try again.")
    add_member(college, dean_email, role="dean", full_name=dean_name, by=by)
    if second_email:
        add_member(college, second_email, role=second_role, full_name=second_name, by=by)
    clear_caches()
    return college


@_managers_only
def update_college(college, **fields):
    """Owner edits: name, seat_limit, valid_until, status, city, note. A new end date or status
    is applied to the Premium of everyone in the college."""
    allowed = {k: v for k, v in fields.items() if k in (
        "name", "seat_limit", "valid_until", "status", "city", "note",
        "profile_website", "profile_email", "profile_phone", "profile_description", "profile_photo_url"
    )}
    if "valid_until" in allowed:
        allowed["valid_until"] = _valid_until(allowed["valid_until"])
    if "seat_limit" in allowed:
        allowed["seat_limit"] = int(allowed["seat_limit"])
        if allowed["seat_limit"] < 1:
            raise CollegeError("Seats must be at least 1.")
    if not allowed:
        return college
    _db().table("colleges").update(allowed).eq("id", college["id"]).execute()
    new = get_college(college["id"])
    if "valid_until" in allowed or "status" in allowed:
        active = college_active(new)
        for m in list_members(college["id"]):
            if not m.get("user_id"):
                continue
            if active:
                _grant_college_plan(m["user_id"], new)
            else:
                _remove_college_plan(m["user_id"])
    clear_caches()
    return new


@_managers_only(owner_only=True)
def delete_college(college, by=""):
    """Owner: delete a college with its members, tasks and submissions. Premium that came from the
    college ends; plans people bought themselves stay. A record of the deletion is kept."""
    members = list_members(college["id"])
    for m in members:
        if m.get("user_id"):
            _remove_college_plan(m["user_id"])
    _db().table("colleges").delete().eq("id", college["id"]).execute()
    user = _user()
    if user:
        students = sum(1 for m in members if m["role"] == "student")
        _log(user["id"], None, "college_deleted", None,
             f"{college['name']} · {students} students · {len(members) - students} admins"[:300])
    clear_caches()


@_managers_only
def regenerate_join_code(college):
    for _ in range(5):
        code = new_join_code()
        try:
            _db().table("colleges").update({"join_code": code}).eq("id", college["id"]).execute()
            clear_caches()
            return code
        except Exception as exc:
            if "join_code" not in str(exc):
                raise
    raise CollegeError("Could not make a new code, please try again.")


@_managers_only
def set_admin(college, role, email, full_name="", by=""):
    """Owner: put a person in the Dean slot or the second-admin slot (HOD / Lab instructor).
    The person who had that slot before leaves the college."""
    if role not in ADMIN_ROLES:
        raise CollegeError("Unknown admin role.")
    email = clean_email(email)
    if not valid_email(email):
        raise CollegeError("Please enter a valid email.")
    slot = ("dean",) if role == "dean" else SECOND_ADMIN_ROLES
    members = list_members(college["id"])
    existing = _member_by_email(email)
    if existing and existing["college_id"] != college["id"]:
        raise CollegeError(f"{email} is already in another college on ORINNCO.")
    for m in members:
        if m["role"] in slot and m["email"] != email:
            remove_member(college, m["id"])
    if existing:  # already in this college (for example a student): change the role
        _db().table("college_members").update({"role": role, "full_name": (full_name or existing.get("full_name") or "")[:120]}) \
            .eq("id", existing["id"]).execute()
        if existing.get("user_id"):
            _grant_college_plan(existing["user_id"], college)
    else:
        add_member(college, email, role=role, full_name=full_name, by=by)
    clear_caches()


# ------------------------------------------------------------------ members
def list_members(college_id):
    return _rows(_db().table("college_members").select("*").eq("college_id", college_id).order("created_at", desc=False))


def _member_by_email(email):
    rows = _rows(_db().table("college_members").select("*").eq("email", clean_email(email)).limit(1))
    return rows[0] if rows else None


def seats_used(college_id, members=None):
    members = list_members(college_id) if members is None else members
    return sum(1 for m in members if m["role"] == "student")


ROLL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 /_.-]{0,39}$")


def clean_roll(roll_no):
    return re.sub(r"\s+", " ", (roll_no or "").strip())


def _check_roll(college_id, roll_no, member_id=None):
    """A student's roll number: required, simple characters, unique inside the college."""
    roll = clean_roll(roll_no)
    if not roll:
        raise CollegeError("Please enter the roll number.")
    if not ROLL_RE.match(roll):
        raise CollegeError(f"Roll number '{roll}' is not valid. Use letters, numbers, - / . or _ (up to 40).")
    for m in list_members(college_id):
        if m.get("id") != member_id and (m.get("roll_no") or "").lower() == roll.lower():
            raise CollegeError(f"Roll number {roll} is already used by {m.get('full_name') or m['email']} in this college.")
    return roll


def add_member(college, email, role="student", full_name="", class_name="", by="", roll_no=""):
    """Add one person. Students need a roll number. Returns 'added' (has an account, Premium given) or
    'invited' (no account yet: linked when they sign up with this email). Raises CollegeError with a message."""
    email = clean_email(email)
    if not valid_email(email):
        raise CollegeError(f"'{email}' is not a valid email.")
    if role not in ROLE_LABELS:
        raise CollegeError("Unknown role.")
    if role == "student" and not college_active(college):
        raise CollegeError("Student enrollment is available only while the college plan is active.")
    existing = _member_by_email(email)
    if existing:
        if existing["college_id"] == college["id"]:
            raise CollegeError(f"{email} is already in this college.")
        raise CollegeError(f"{email} is already in another college on ORINNCO.")
    if role == "student" and seats_used(college["id"]) >= int(college["seat_limit"]):
        raise CollegeError(f"All {college['seat_limit']} student seats are used. Ask ORINNCO to add seats.")
    roll = _check_roll(college["id"], roll_no) if role == "student" else (clean_roll(roll_no) or None)
    user = None
    try:
        user = _users_by_email().get(email)
    except Exception as exc:
        log.warning("user list not read: %s", exc)
    row = {"college_id": college["id"], "email": email, "role": role, "user_id": user["id"] if user else None,
           "roll_no": roll,
           "full_name": ((full_name or "").strip() or (user or {}).get("name") or "")[:120] or None,
           "class_name": (class_name or "").strip()[:80] or None, "added_by": (by or "")[:150] or None}
    try:
        _db().table("college_members").insert(row).execute()
    except Exception as exc:
        text = str(exc)
        if "uq_college_members_roll" in text:
            raise CollegeError(f"Roll number {roll} is already used in this college.")
        if "uq_college_dean" in text or "uq_college_second_admin" in text:
            raise CollegeError("This college already has that admin. Each college has one Dean and one HOD or Lab instructor.")
        if "uq_college_members_email" in text or "duplicate" in text.lower():
            raise CollegeError(f"{email} is already in a college on ORINNCO.")
        raise
    if user:
        _grant_college_plan(user["id"], college)
        _log(user["id"], college["id"], "joined_college", None, college["name"])
    clear_caches()
    return "added" if user else "invited"


def parse_student_lines(text):
    """One student per line: 'email, roll number' (comma, tab or spaces between; either order).
    Returns ([(email, roll), ...], [error message, ...])."""
    rows, errors = [], []
    for n, line in enumerate((text or "").splitlines(), 1):
        if not line.strip():
            continue
        parts = [p for p in re.split(r"[,;\t]+|\s{2,}", line.strip()) if p.strip()]
        if len(parts) == 1:
            parts = line.split()
        emails = [clean_email(p) for p in parts if valid_email(clean_email(p))]
        if not emails:
            errors.append(f"Line {n}: no email found ({line.strip()[:60]}).")
            continue
        roll = " ".join(p.strip() for p in parts if clean_email(p) != emails[0])
        if not roll.strip():
            errors.append(f"{emails[0]}: roll number missing. Write it after the email, like: {emails[0]}, 21BMLT045")
            continue
        rows.append((emails[0], roll))
    return rows, errors


@_managers_only
def add_students(college, text, class_name="", by=""):
    """Many students at once, one per line: 'email, roll number'.
    Returns {'added': [...], 'invited': [...], 'errors': [message, ...]}."""
    rows, errors = parse_student_lines(text)
    out = {"added": [], "invited": [], "errors": errors}
    seen = set()
    for email, roll in rows:
        if email in seen:
            continue
        seen.add(email)
        try:
            out[add_member(college, email, role="student", class_name=class_name, by=by, roll_no=roll)].append(email)
        except CollegeError as exc:
            out["errors"].append(str(exc))
            if "seats are used" in str(exc):
                break
    return out


_HEADERS = {"email": ("email", "e-mail", "mail"), "roll_no": ("roll", "enrol", "enroll", "registration", "reg no", "student id"),
            "full_name": ("name", "student"), "class_name": ("class", "batch", "course", "section", "year", "semester")}


def _cells(line):
    """One pasted line -> its cells (Excel and Google Sheets paste tabs; CSV files use commas or semicolons)."""
    if "\t" in line:
        cells = line.split("\t")
    elif "," in line or ";" in line:
        cells = next(csv.reader([line], delimiter="," if "," in line else ";"), [])
    else:
        cells = re.split(r"\s{2,}", line)
        if len(cells) == 1:
            cells = line.split()
            mail = next((i for i, c in enumerate(cells) if valid_email(clean_email(c))), None)
            if mail is not None and len(cells) > 3:  # "Riya Sharma riya@x.in 21BMLT045"
                cells = [" ".join(cells[:mail]), cells[mail], " ".join(cells[mail + 1:])]
    return [c.strip().strip('"').strip() for c in cells]


def parse_people(text):
    """A pasted list or CSV text -> ([{email, roll_no, full_name, class_name}], [message]). Columns can be in any order,
    with or without a heading line. Nothing is saved here."""
    lines = [x for x in (text or "").lstrip("\ufeff").splitlines() if x.strip()]
    rows, errors, columns = [], [], None
    for n, line in enumerate(lines, 1):
        cells = _cells(line)
        if n == 1 and not any(valid_email(clean_email(c)) for c in cells):
            found = {}
            for i, cell in enumerate(cells):
                low = cell.lower()
                key = next((k for k, words in _HEADERS.items() if k not in found.values() and any(w in low for w in words)), None)
                if key:
                    found[i] = key
            if "email" in found.values():
                columns = found
                continue
        row = {"full_name": "", "email": "", "roll_no": "", "class_name": ""}
        if columns:
            for i, key in columns.items():
                row[key] = cells[i] if i < len(cells) else ""
        else:
            rest = []
            for cell in filter(None, cells):
                if not row["email"] and valid_email(clean_email(cell)):
                    row["email"] = cell
                elif not row["roll_no"] and re.search(r"\d", cell) and " " not in cell:
                    row["roll_no"] = cell
                elif not row["full_name"] and not re.search(r"\d", cell):
                    row["full_name"] = cell
                else:
                    rest.append(cell)
            if rest and not row["roll_no"] and re.search(r"\d", rest[0]):
                row["roll_no"] = rest.pop(0)
            row["class_name"] = " ".join(rest)
        row["email"] = clean_email(row["email"])
        if not valid_email(row["email"]):
            errors.append(f"Line {n}: no email found ({line.strip()[:60]}).")
            continue
        rows.append(row)
    return rows, errors


@_managers_only
def add_people(college, rows, by=""):
    """Add a whole class with few database calls. rows: dicts from parse_people (roll number needed).
    Returns {'added': [...], 'invited': [...], 'errors': [message, ...]}; good rows are saved even if others have a problem."""
    if not college_active(college):
        raise CollegeError("Students can be added only while the plan is active.")
    out = {"added": [], "invited": [], "errors": []}
    members = list_members(college["id"])
    rolls = {(m.get("roll_no") or "").lower() for m in members}
    left = int(college["seat_limit"]) - seats_used(college["id"], members)
    emails = list({clean_email(r.get("email")) for r in rows})
    taken = {}
    for i in range(0, len(emails), 100):
        for m in _rows(_db().table("college_members").select("email,college_id").in_("email", emails[i:i + 100])):
            taken[m["email"]] = m["college_id"]
    try:
        users = _users_by_email()
    except Exception as exc:
        log.warning("user list not read: %s", exc)
        users = {}
    new = []
    for r in rows:
        email, roll = clean_email(r.get("email")), clean_roll(r.get("roll_no"))
        problem = None
        if not valid_email(email):
            problem = f"'{email}' is not a valid email."
        elif email in taken:
            problem = f"{email} is already in {'this' if taken[email] == college['id'] else 'another'} college."
        elif not roll:
            problem = f"{email}: roll number is missing."
        elif not ROLL_RE.match(roll):
            problem = f"{email}: roll number '{roll}' is not valid."
        elif roll.lower() in rolls:
            problem = f"{email}: roll number {roll} is already used."
        elif len(new) >= left:
            out["errors"].append(f"All {college['seat_limit']} seats are used, so {email} and the students after it were not added.")
            break
        if problem:
            out["errors"].append(problem)
            continue
        taken[email] = college["id"]
        rolls.add(roll.lower())
        user = users.get(email)
        new.append({"college_id": college["id"], "email": email, "role": "student", "user_id": user["id"] if user else None, "roll_no": roll,
                    "full_name": ((r.get("full_name") or "").strip() or (user or {}).get("name") or "")[:120] or None,
                    "class_name": (r.get("class_name") or "").strip()[:80] or None, "added_by": (by or "")[:150] or None})
    for i in range(0, len(new), 200):
        batch = new[i:i + 200]
        try:
            _db().table("college_members").insert(batch).execute()
        except Exception as exc:
            log.warning("student batch not saved: %s", exc)
            out["errors"].append(f"{len(batch)} students could not be saved. Please try the list again.")
            continue
        for m in batch:
            if m["user_id"]:
                _grant_college_plan(m["user_id"], college)
                _log(m["user_id"], college["id"], "joined_college", None, college["name"])
            out["added" if m["user_id"] else "invited"].append(m["email"])
    clear_caches()
    return out


def college_by_code(code):
    """The active college behind a join code or link, or None."""
    code = re.sub(r"[^A-Za-z0-9]", "", code or "").upper()
    if len(code) < 6:
        return None
    rows = _rows(_db().table("colleges").select("*").eq("join_code", code).limit(1))
    return rows[0] if rows and college_active(rows[0]) else None


@_managers_only
def update_member(college, member_id, class_name=None, full_name=None, roll_no=None):
    fields = {}
    if roll_no is not None:
        fields["roll_no"] = _check_roll(college["id"], roll_no, member_id=member_id)
    if class_name is not None:
        fields["class_name"] = class_name.strip()[:80] or None
    if full_name is not None:
        fields["full_name"] = full_name.strip()[:120] or None
    if fields:
        _db().table("college_members").update(fields).eq("id", member_id).eq("college_id", college["id"]).execute()
        clear_caches()


@_managers_only
def remove_member(college, member_id):
    rows = _rows(_db().table("college_members").select("*").eq("id", member_id).eq("college_id", college["id"]).limit(1))
    if not rows:
        return False
    _db().table("college_members").delete().eq("id", member_id).execute()
    if rows[0].get("user_id"):
        _remove_college_plan(rows[0]["user_id"])
    clear_caches()
    return True


def join_with_code(code, roll_no=""):
    """The signed-in user joins a college as a student with the code the college shared and their roll number."""
    user = _user()
    if not user:
        raise CollegeError("Please sign in first.")
    code = re.sub(r"[^A-Za-z0-9]", "", code or "").upper()
    if len(code) < 6:
        raise CollegeError("Please enter the college code (8 letters and numbers).")
    rows = _rows(_db().table("colleges").select("*").eq("join_code", code).limit(1))
    if not rows:
        raise CollegeError("No college has this code. Check it with your teacher.")
    college = rows[0]
    if not college_active(college):
        raise CollegeError("This college's ORINNCO plan is not active right now. Please tell your teacher.")
    if my_membership(force=True):
        raise CollegeError("Your account is already in a college.")
    add_member(college, user["email"], role="student", full_name=user.get("full_name") or "", by="join code",
               roll_no=roll_no)
    clear_caches()
    return college


# ------------------------------------------------------------------ homework and classwork
def notify_user(user_id, college_id, title, message, kind="general", link=""):
    """Create a private in-app notification for one ORINNCO college member."""
    if not user_id:
        return
    try:
        _db().table("college_notifications").insert({
            "user_id": user_id, "college_id": college_id, "title": str(title)[:140],
            "message": str(message)[:500], "kind": str(kind)[:40],
            "link": str(link)[:200] or None
        }).execute()
    except Exception as exc:
        log.warning("notification could not be saved: %s", exc)


def notify_college(college_id, title, message, kind="general", role=None, class_name=None, exclude_user_id=None):
    """Notify matching college members, optionally filtered by role/class."""
    try:
        people = list_members(college_id)
        for person in people:
            if not person.get("user_id") or person.get("user_id") == exclude_user_id:
                continue
            if role == "admin" and person.get("role") == "student":
                continue
            if role and role != "admin" and person.get("role") != role:
                continue
            if class_name and (person.get("class_name") or "").strip().lower() != class_name.strip().lower():
                continue
            notify_user(person["user_id"], college_id, title, message, kind)
    except Exception as exc:
        log.warning("college notifications could not be sent: %s", exc)


def list_notifications(user_id, limit=30):
    cached = st.session_state.get(NOTES_CACHE)
    if cached and cached["user"] == user_id and time.time() < cached["until"]:
        return cached["rows"][:limit]
    try:
        rows = _rows(_db().table("college_notifications").select("*").eq("user_id", user_id)
                     .order("created_at", desc=True).limit(100))
        st.session_state[NOTES_CACHE] = {"user": user_id, "rows": rows, "until": time.time() + NOTES_SECONDS}
        return rows[:limit]
    except Exception as exc:
        log.warning("notifications could not be loaded: %s", exc)
        return []


def unread_notifications_count(user_id):
    return sum(1 for item in list_notifications(user_id, 100) if not item.get("read_at"))


def mark_notification_read(notification_id, user_id):
    st.session_state.pop(NOTES_CACHE, None)
    _db().table("college_notifications").update({"read_at": _now().isoformat()}) \
        .eq("id", notification_id).eq("user_id", user_id).execute()


def mark_all_notifications_read(user_id):
    st.session_state.pop(NOTES_CACHE, None)
    _db().table("college_notifications").update({"read_at": _now().isoformat()}) \
        .eq("user_id", user_id).is_("read_at", "null").execute()


@_managers_only
def create_assignment(college, kind, title, instructions="", machine_id=None, machine_name=None, class_name="",
                      due_at=None, by=""):
    if kind not in KIND_LABELS:
        raise CollegeError("Choose homework or classwork.")
    title = (title or "").strip()
    if len(title) < 2:
        raise CollegeError("Please give the task a title.")
    due = None
    if due_at:
        t = due_at if isinstance(due_at, dt.datetime) else parse_time(due_at)
        if t and not t.tzinfo:
            t = t.replace(tzinfo=IST)
        due = t.astimezone(dt.timezone.utc).isoformat() if t else None
    row = {"college_id": college["id"], "kind": kind, "title": title[:150], "instructions": (instructions or "").strip()[:3000] or None,
           "machine_id": machine_id or None, "machine_name": (machine_name or None) and machine_name[:120],
           "class_name": (class_name or "").strip()[:80] or None, "due_at": due, "status": "open", "created_by": (by or "")[:150] or None}
    created = _rows(_db().table("college_assignments").insert(row))[0]
    notify_college(college["id"], f"New {kind}: {title[:100]}",
                   (instructions or "A new assignment has been posted.")[:450],
                   kind="assignment", role="student", class_name=row.get("class_name"))
    return created


def list_assignments(college_id, status=None):
    q = _db().table("college_assignments").select("*").eq("college_id", college_id)
    if status:
        q = q.eq("status", status)
    return _rows(q.order("created_at", desc=True).limit(500))


@_managers_only
def set_assignment_status(college, assignment_id, status):
    if status not in ("open", "closed"):
        raise CollegeError("Unknown status.")
    _db().table("college_assignments").update({"status": status}).eq("id", assignment_id).eq("college_id", college["id"]).execute()
    try:
        assignment = next((a for a in list_assignments(college["id"]) if a.get("id") == assignment_id), None)
        if assignment:
            notify_college(college["id"], "Assignment updated",
                           f"{assignment.get('title') or 'Assignment'} was {status}.",
                           kind="assignment", role="student",
                           class_name=assignment.get("class_name"))
    except Exception as exc:
        log.warning("assignment status notification failed: %s", exc)


@_managers_only
def delete_assignment(college, assignment_id):
    _db().table("college_assignments").delete().eq("id", assignment_id).eq("college_id", college["id"]).execute()


def assignments_for_member(member, college_id, status="open"):
    """Tasks a student should see: all of the college's tasks, or the ones for their class."""
    cls = (member.get("class_name") or "").strip().lower()
    return [a for a in list_assignments(college_id, status)
            if not a.get("class_name") or a["class_name"].strip().lower() == cls]


def tasks_of(member, college_id, status="open"):
    """[(assignment, this student's submission or None), ...]"""
    tasks = assignments_for_member(member, college_id, status)
    subs = {s["assignment_id"]: s for s in _rows(_db().table("assignment_submissions").select("*")
                                                 .eq("user_id", member["user_id"]).eq("college_id", college_id))}
    return [(a, subs.get(a["id"])) for a in tasks]


def my_tasks(status="open"):
    """(college, [(assignment, my submission or None), ...]) for the signed-in student."""
    mem = my_membership()
    if not is_student_member(mem):
        return None, []
    return mem["college"], tasks_of(mem["member"], mem["college"]["id"], status)


def pending_count():
    """Open tasks the signed-in student has not submitted (for the button under the header)."""
    cached = st.session_state.get("college_pending_cache")
    user = _user()
    if cached and user and cached["user"] == user["id"] and time.time() < cached["until"]:
        return cached["n"]
    n = 0
    try:
        _college, tasks = my_tasks()
        n = sum(1 for _a, s in tasks if not s)
    except Exception as exc:
        log.warning("pending tasks not counted: %s", exc)
    if user:
        st.session_state["college_pending_cache"] = {"user": user["id"], "n": n, "until": time.time() + CACHE_SECONDS}
    return n


def open_tasks_for_machine(machine_id):
    """Open tasks of the signed-in student that use this machine (for the Submit box under a result)."""
    if not machine_id:
        return None, []
    try:
        college, tasks = my_tasks()
    except Exception as exc:
        log.warning("tasks not read: %s", exc)
        return None, []
    # A submission can be replaced until the teacher has graded it; a graded one stays as it is.
    return college, [(a, s) for a, s in tasks if a.get("machine_id") == machine_id and not (s and s.get("reviewed_at"))]


# ------------------------------------------------------------------ submissions
def _assert_my_task(assignment):
    mem = my_membership(force=True)
    if not is_student_member(mem) or mem["college"]["id"] != assignment["college_id"]:
        raise CollegeError("Only students of this college can submit this task.")
    if not college_active(mem["college"]):
        raise CollegeError("Your college's ORINNCO plan is not active right now.")
    if assignment.get("status") != "open":
        raise CollegeError("Your teacher has closed this task.")
    return mem


def submit_result(assignment, test_name, sample, values, res, note="", assessment=None):
    """Accept only a fresh server-generated machine run, never a demo/Next-step result."""
    mem = _assert_my_task(assignment)
    if not assignment.get("machine_id"):
        raise CollegeError("This is not a machine practical assignment.")
    valid_source = (
        isinstance(assessment, dict)
        and assessment.get("source") == "browser_action_exam_verified"
    )
    if not valid_source or assessment.get("machine_id") != assignment.get("machine_id") \
            or not assessment.get("run_id") or assessment.get("prepared") is not True:
        raise CollegeError("This practical has no verified machine assessment. Demo Mode and Next-step practice cannot be submitted.")
    if assessment.get("source") == "browser_action_exam_verified":
        if (assessment.get("steps_verified") is not True
                or int(assessment.get("accuracy", 0)) < 80
                or int(assessment.get("safety_mistakes", 1)) != 0
                or int(assessment.get("missed_steps", 1)) != 0):
            raise CollegeError("The practical assessment did not meet the required pass criteria.")
    old = _rows(_db().table("assignment_submissions").select("reviewed_at").eq("assignment_id", assignment["id"])
                .eq("user_id", mem["member"]["user_id"]).limit(1))
    if old and old[0].get("reviewed_at"):
        raise CollegeError("Your teacher has already graded this task, so it cannot be changed any more.")
    used_key = f"college_assessment_used_{assignment['id']}"
    if st.session_state.get(used_key) == assessment.get("run_id"):
        raise CollegeError("This machine run has already been submitted for this assignment. Run the practical again.")
    row = {"assignment_id": assignment["id"], "college_id": assignment["college_id"], "user_id": mem["member"]["user_id"],
           "machine_id": assignment.get("machine_id"), "test_name": (test_name or "")[:150], "sample": (sample or "")[:200],
           "settings": _jsonable(values or {}), "headline": (res.get("headline") or "")[:300],
           "verdict_level": (res.get("verdict") or ["", ""])[0][:20], "verdict": (res.get("verdict") or ["", ""])[1][:500],
           "metrics": _jsonable([[a, b] for a, b in res.get("metrics", [])] + (
               [["Practical accuracy", f"{assessment.get('accuracy')}%"],
                ["Correct actions", f"{assessment.get('steps_completed')} / {assessment.get('steps_total')}"],
                ["Recorded mistakes", str(assessment.get("mistakes", 0))],
                ["Safety mistakes", str(assessment.get("safety_mistakes", 0))],
                ["Assessment duration", f"{assessment.get('elapsed', 0)} seconds"]]
               if assessment.get("source") == "browser_action_exam_verified" else []
           )),
           "note": ((note or "").strip() + (
               "\n\nORINNCO machine assessment: " +
               f"{assessment.get('accuracy')}% accuracy; {assessment.get('steps_completed')}/{assessment.get('steps_total')} correct actions; " +
               f"{assessment.get('mistakes', 0)} recorded mistakes; {assessment.get('safety_mistakes', 0)} safety mistakes; " +
               f"{assessment.get('elapsed', 0)} seconds. " +
               "Action sequence: " + " → ".join(
                   f"{item.get('step')}. {item.get('action')}"
                   for item in (assessment.get("event_log") or []) if isinstance(item, dict)
               )
               if assessment.get("source") == "browser_action_exam_verified" else ""
           ))[:3000] or None,
           "submitted_at": _now().isoformat(), "grade": None, "feedback": None, "reviewed_at": None}
    _db().table("assignment_submissions").upsert(row, on_conflict="assignment_id,user_id").execute()
    st.session_state[used_key] = assessment["run_id"]
    st.session_state.pop("college_pending_cache", None)
    notify_college(assignment["college_id"], "New student submission",
                   f"A student submitted: {assignment.get('title') or 'Assignment'}",
                   kind="submission", role="admin")
    log_activity("submission", assignment.get("machine_id"), assignment["title"])


def submit_note(assignment, note, attachment_path=None, attachment_name=None):
    """Submit a written answer, an uploaded file, or both for a task without a machine."""
    note = (note or "").strip()
    if len(note) < 2 and not attachment_path:
        raise CollegeError("Please write an answer or attach a file first.")
    mem = _assert_my_task(assignment)
    row = {"assignment_id": assignment["id"], "college_id": assignment["college_id"], "user_id": mem["member"]["user_id"],
           "machine_id": assignment.get("machine_id"), "note": note[:3000] or None,
           "attachment_path": attachment_path, "attachment_name": attachment_name,
           "submitted_at": _now().isoformat(), "grade": None, "feedback": None, "reviewed_at": None}
    _db().table("assignment_submissions").upsert(row, on_conflict="assignment_id,user_id").execute()
    st.session_state.pop("college_pending_cache", None)
    log_activity("submission", assignment.get("machine_id"), assignment["title"])


def list_submissions(college_id, assignment_id=None):
    q = _db().table("assignment_submissions").select("*").eq("college_id", college_id)
    if assignment_id:
        q = q.eq("assignment_id", assignment_id)
    return _rows(q.order("submitted_at", desc=True).limit(2000))


@_managers_only
def review_submission(college, submission_id, grade="", feedback=""):
    rows = _rows(_db().table("assignment_submissions").select("user_id,assignment_id").eq("id", submission_id).eq("college_id", college["id"]).limit(1))
    _db().table("assignment_submissions").update({
        "grade": (grade or "").strip()[:20] or None, "feedback": (feedback or "").strip()[:2000] or None,
        "reviewed_at": _now().isoformat()}).eq("id", submission_id).eq("college_id", college["id"]).execute()
    if rows:
        notify_user(rows[0].get("user_id"), college["id"], "Your assignment was reviewed",
                    f"Grade: {(grade or 'Not specified')[:20]}. Feedback: {(feedback or 'Open your college workspace to view feedback.')[:350]}",
                    kind="feedback")


# ------------------------------------------------------------------ activity
def _log(user_id, college_id, kind, machine_id=None, detail=None):
    try:
        _db().table("user_activity").insert({"user_id": user_id, "college_id": college_id, "kind": kind[:40],
                                             "machine_id": (machine_id or None) and str(machine_id)[:80],
                                             "detail": (detail or None) and str(detail)[:300]}).execute()
    except Exception as exc:
        log.info("activity not logged: %s", exc)


def log_activity(kind, machine_id=None, detail=None, once_per_session=False):
    """Record what the signed-in user did. Never raises; does nothing before the migration is run.
    once_per_session: log a (kind, machine) pair only once in 30 minutes (for 'opened' events)."""
    user = _user()
    if not user or not ready():
        return
    if once_per_session:
        seen = st.session_state.setdefault("college_logged", {})
        key = f"{kind}:{machine_id}"
        if time.time() - seen.get(key, 0) < 1800:
            return
        seen[key] = time.time()
    try:
        mem = my_membership()
    except Exception:
        mem = None
    college_id = mem["college"]["id"] if mem else None
    from core import billing, prefetch
    if kind in billing.CREDIT_KINDS:   # these are counted against the monthly credits, so they are saved at once
        _log(user["id"], college_id, kind, machine_id, detail)
    else:                              # "opened a page": nobody has to wait for this
        prefetch.insert_later("user_activity", {
            "user_id": user["id"], "college_id": college_id, "kind": kind[:40],
            "machine_id": (machine_id or None) and str(machine_id)[:80], "detail": (detail or None) and str(detail)[:300]})


def college_activity(college_id, days=30, limit=3000, user_id=None):
    since = (_now() - dt.timedelta(days=days)).isoformat()
    q = _db().table("user_activity").select("*").eq("college_id", college_id).gte("created_at", since)
    if user_id:
        q = q.eq("user_id", user_id)
    return _rows(q.order("created_at", desc=True).limit(limit))


def all_activity(days=7, limit=500):
    since = (_now() - dt.timedelta(days=days)).isoformat()
    return _rows(_db().table("user_activity").select("*").gte("created_at", since).order("created_at", desc=True).limit(limit))


def member_stats(members, activity, submissions, days=7):
    """Per user id: last active, tests run / machines opened in the last `days` days, results saved, submissions."""
    cutoff = _now() - dt.timedelta(days=days)
    stats = {m.get("user_id"): {"last": None, "tests": 0, "machines": set(), "saved": 0, "subs": 0}
             for m in members if m.get("user_id")}
    for a in activity:
        s = stats.get(a.get("user_id"))
        if s is None:
            continue
        t = parse_time(a.get("created_at"))
        if t and (s["last"] is None or t > s["last"]):
            s["last"] = t
        if t and t >= cutoff:
            if a["kind"] == "test_run":
                s["tests"] += 1
            if a.get("machine_id"):
                s["machines"].add(a["machine_id"])
        if a["kind"] == "result_saved":
            s["saved"] += 1
    for sub in submissions:
        if sub.get("user_id") in stats:
            stats[sub["user_id"]]["subs"] += 1
    return stats


@st.cache_data(ttl=60, show_spinner=False)
def college_overview_rows():
    """Owner list: every college with seats used, admins and students active in the last 7 days."""
    out = []
    week = (_now() - dt.timedelta(days=7)).isoformat()
    for c in list_colleges():
        members = list_members(c["id"])
        active = {a["user_id"] for a in _rows(_db().table("user_activity").select("user_id").eq("college_id", c["id"])
                                              .gte("created_at", week).limit(5000))}
        admins = ", ".join(f"{ROLE_LABELS[m['role']]}: {m.get('full_name') or m['email']}" for m in members if m["role"] in ADMIN_ROLES)
        out.append({"college": c, "students": seats_used(c["id"], members), "admins": admins,
                    "active_7d": len(active), "pending": sum(1 for m in members if not m.get("user_id"))})
    return out
