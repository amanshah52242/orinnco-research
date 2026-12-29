"""College logo and two-logo certificates: who may change them, and who gets them (fake Supabase)."""
import base64
import io
from types import SimpleNamespace

import pytest
from PIL import Image

from core import college as C
from core import college_brand as B
from core.certificates import certificate_pdf

ACTIVE = {"id": "c1", "name": "Example University", "status": "active", "valid_until": "2099-01-01T00:00:00+00:00"}
CERT = {"id": "ORN-ABCD1234", "full_name": "Riya Sen", "course_id": "skill_x", "course_title": "Lab Skill: Microscope",
        "score": 91, "issued_at": "2027-01-05T06:00:00+00:00"}
FORM = {"department": "Medical Laboratory Sciences", "style": "dark", "signatory_name": "Dr A", "signatory_title": "Head", "permission": True}


def picture(size=(300, 200), kind="PNG"):
    out = io.BytesIO()
    Image.new("RGB", size, "red").save(out, kind)
    return out.getvalue()


def member(role, college=ACTIVE, uid="u1"):
    return {"member": {"role": role, "user_id": uid, "roll_no": "MLS-14", "class_name": "Year 2", "college_id": college["id"]}, "college": college}


@pytest.fixture
def saved(monkeypatch):
    rows = []
    table = SimpleNamespace(upsert=lambda row, on_conflict: rows.append(row) or SimpleNamespace(execute=lambda: None))
    monkeypatch.setattr(B, "service_client", lambda: SimpleNamespace(table=lambda name: table))
    fake = lambda cid: None  # noqa: E731
    fake.clear = lambda: None
    monkeypatch.setattr(B, "_brand", fake)
    monkeypatch.setattr("core.admin_tools.verify_admin", lambda: False)
    return rows


@pytest.mark.parametrize("who", [None, member("student"), member("dean", dict(ACTIVE, id="other")),
                                 member("dean", dict(ACTIVE, status="paused"))])
def test_others_cannot_change_the_logo(monkeypatch, saved, who):
    monkeypatch.setattr(C, "my_membership", lambda force=False: who)
    with pytest.raises(B.BrandError):
        B.save_brand("c1", FORM, picture())
    assert not saved


@pytest.mark.parametrize("role", C.ADMIN_ROLES)
def test_admins_can(monkeypatch, saved, role):
    monkeypatch.setattr(C, "my_membership", lambda force=False: member(role))
    B.save_brand("c1", FORM, picture(), "dean@example.edu")
    assert saved[0]["college_id"] == "c1" and saved[0]["permission_by"] == "dean@example.edu" and saved[0]["logo_png"]


def test_owner_can(monkeypatch, saved):
    monkeypatch.setattr("core.admin_tools.verify_admin", lambda: True)
    B.save_brand("c1", FORM, picture())
    assert saved


def test_permission_tick_is_needed(monkeypatch, saved):
    monkeypatch.setattr(C, "my_membership", lambda force=False: member("dean"))
    with pytest.raises(B.BrandError):
        B.save_brand("c1", dict(FORM, permission=False), picture())
    assert not saved


def test_logo_checks():
    for bad in (b"", b"<svg onload=alert(1)>", b"x" * (B.MAX_UPLOAD + 1), picture((20, 20))):
        with pytest.raises(B.BrandError):
            B.clean_logo(bad)
    im = Image.open(io.BytesIO(base64.b64decode(B.clean_logo(picture((2000, 900), "JPEG")))))
    assert im.format == "PNG" and max(im.size) == B.LOGO_SIDE


def test_only_students_of_an_active_college_are_stamped(monkeypatch):
    for who in (None, member("dean"), member("student", dict(ACTIVE, status="paused")), member("student", uid="someone")):
        monkeypatch.setattr(C, "my_membership", lambda force=False, w=who: w)
        assert B.college_stamp("u1") == {}
    monkeypatch.setattr(C, "my_membership", lambda force=False: member("student"))
    assert B.college_stamp("u1")["college"] == {"id": "c1", "name": "Example University", "roll_no": "MLS-14", "class_name": "Year 2"}


def test_individual_certificate_never_asks_for_a_logo(monkeypatch):
    monkeypatch.setattr(B, "get_brand", lambda cid: pytest.fail("not needed"))
    assert certificate_pdf(CERT).startswith(b"%PDF") and certificate_pdf(dict(CERT, college=None)).startswith(b"%PDF")


@pytest.mark.parametrize("style", list(B.STYLES))
@pytest.mark.parametrize("name", ["Example University", "The Very Long Named National Institute of Medical Sciences, Research and Technology of Example State", "विश्वविद्यालय"])
def test_college_certificate(monkeypatch, style, name):
    brand = dict(FORM, style=style, logo_png=B.clean_logo(picture()))
    monkeypatch.setattr(B, "get_brand", lambda cid: brand)
    pdf = certificate_pdf(dict(CERT, college={"id": "c1", "name": name, "roll_no": "MLS-14", "class_name": None}))
    assert pdf.startswith(b"%PDF")
    monkeypatch.setattr(B, "get_brand", lambda cid: None)
    assert certificate_pdf(dict(CERT, college={"id": "c1", "name": name})).startswith(b"%PDF")


# ---------------- nobody but the college's admins and the owner can change a college
CHANGES = [("update_college", {"name": "Hacked"}), ("regenerate_join_code", {}), ("set_admin", {"role": "dean", "email": "x@y.zz"}),
           ("add_students", {"text": "x@y.zz, X, 1"}), ("add_people", {"rows": []}), ("update_member", {"member_id": "m"}),
           ("remove_member", {"member_id": "m"}), ("create_assignment", {"kind": "homework", "title": "T1"}),
           ("set_assignment_status", {"assignment_id": "a", "status": "closed"}), ("delete_assignment", {"assignment_id": "a"}),
           ("review_submission", {"submission_id": "s"}), ("delete_college", {})]


@pytest.mark.parametrize("name,args", CHANGES)
@pytest.mark.parametrize("who", [None, member("student"), member("dean", dict(ACTIVE, id="other"))])
def test_students_and_strangers_change_nothing(monkeypatch, name, args, who):
    monkeypatch.setattr("core.admin_tools.verify_admin", lambda: C.is_student_member(who))  # even a student whose email is an owner's
    monkeypatch.setattr(C, "my_membership", lambda force=False: who)
    monkeypatch.setattr(C, "_db", lambda: pytest.fail("the database was touched"))
    with pytest.raises(C.CollegeError):
        getattr(C, name)(ACTIVE, **args)


def test_college_admin_cannot_change_seats_or_dates(monkeypatch):
    sent = {}
    monkeypatch.setattr("core.admin_tools.verify_admin", lambda: False)
    monkeypatch.setattr(C, "my_membership", lambda force=False: member("dean"))
    chain = SimpleNamespace(update=lambda row: sent.update(row) or chain, eq=lambda *a: chain, execute=lambda: None)
    monkeypatch.setattr(C, "_db", lambda: SimpleNamespace(table=lambda name: chain))
    monkeypatch.setattr(C, "get_college", lambda cid: ACTIVE)
    C.update_college(ACTIVE, city="Colombo", seat_limit=99999, status="active", valid_until="2099-01-01", note="x")
    assert sent == {"city": "Colombo"}
    with pytest.raises(C.CollegeError):
        C.delete_college(ACTIVE)


def test_role_of_a_student_is_always_student(monkeypatch):
    from core import college_ui as U
    monkeypatch.setattr(U, "_me", lambda: {"id": "u1", "email": "a@b.c"})
    monkeypatch.setattr(U, "enabled", lambda: True)
    monkeypatch.setattr(U, "_is_owner", lambda: True)
    monkeypatch.setattr(C, "my_membership", lambda force=False: member("student"))
    assert U.role() == "student"
