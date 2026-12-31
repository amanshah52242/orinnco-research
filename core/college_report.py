"""Monthly report (PDF) and practical attendance (CSV) for a college.

Nothing is read or made until the button is pressed, so the dashboard stays as light as before."""
import csv
import datetime as dt
import io
from collections import Counter, defaultdict

from core import college as C
from core.college_engage import IST, today

# Real practice. Only opening a page does not count as present.
PRACTICE = {"test_run", "result_saved", "submission", "viva", "exam", "lab_record", "troubleshoot", "qa_audit", "certificate"}
PAGE = 1000          # Supabase gives at most 1,000 rows at a time
MAX_ROWS = 50000


def months(count=6, on=None):
    """First day of this month and of the months before it, newest first."""
    d, out = (on or today()).replace(day=1), []
    for _ in range(count):
        out.append(d)
        d = (d - dt.timedelta(days=1)).replace(day=1)
    return out


def month_end(first):
    return (first + dt.timedelta(days=32)).replace(day=1)


def month_activity(college_id, first):
    """(rows, complete) for one month in Indian time."""
    start = dt.datetime.combine(first, dt.time(), IST).isoformat()
    end = dt.datetime.combine(month_end(first), dt.time(), IST).isoformat()
    rows = []
    while len(rows) < MAX_ROWS:
        got = C._rows(C._db().table("user_activity").select("id,user_id,kind,machine_id,created_at").eq("college_id", college_id)
                      .gte("created_at", start).lt("created_at", end).order("created_at").order("id").range(len(rows), len(rows) + PAGE - 1))
        rows += got
        if len(got) < PAGE:
            return rows, True
    return rows, False


def _day(row):
    t = C.parse_time(row.get("created_at"))
    return t.astimezone(IST).date() if t else None


def _roll(m):
    r = str(m.get("roll_no") or "")
    return (not r, len(r), r, (m.get("full_name") or m.get("email") or "").lower())


def summary(students, rows):
    """One line per student: days practised, tests, machines, submissions, last day."""
    by = defaultdict(list)
    for a in rows:
        by[a.get("user_id")].append(a)
    out = []
    for m in sorted(students, key=_roll):
        mine = [a for a in by.get(m.get("user_id"), []) if a["kind"] in PRACTICE] if m.get("user_id") else []
        days = {_day(a) for a in mine} - {None}
        out.append({"member": m, "days": days, "tests": sum(a["kind"] == "test_run" for a in mine),
                    "machines": len({a["machine_id"] for a in mine if a.get("machine_id")}),
                    "subs": sum(a["kind"] == "submission" for a in mine), "last": max(days) if days else None})
    return out


def _cell(value):
    """Text for a CSV cell. A name that starts like a formula must not run in Excel."""
    s = "" if value is None else str(value)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def attendance_csv(students, rows, first, on=None):
    """One column per day so far: P when the student did practical work in ORINNCO that day."""
    end = min(month_end(first) - dt.timedelta(days=1), on or today())
    days = [first + dt.timedelta(days=i) for i in range((end - first).days + 1)]
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(["Roll no", "Name", "Email", "Class"] + [d.strftime("%d %b") for d in days] + ["Days present"])
    for s in summary(students, rows):
        m = s["member"]
        w.writerow([_cell(m.get("roll_no")), _cell(m.get("full_name")), _cell(m.get("email")), _cell(m.get("class_name"))]
                   + ["P" if d in s["days"] else "" for d in days] + [len(s["days"])])
    return ("\ufeff" + f.getvalue()).encode("utf-8")   # the mark lets Excel read Hindi names


def report_pdf(college, students, rows, first, machine_name=str, complete=True, class_name=""):
    from core.pdf_export import Doc
    lines = summary(students, rows)
    joined = [s for s in lines if s["member"].get("user_id")]
    active = [s for s in joined if s["days"]]
    share = f"{round(100 * len(active) / len(joined))}%" if joined else "0%"
    ids = {s["member"]["user_id"] for s in joined}
    doc = Doc(f"{college['name']}: {first.strftime('%B %Y')}", (f"Class: {class_name}. " if class_name else "")
              + "Practical work done by students in ORINNCO", kind="MONTHLY REPORT")
    doc.h("Summary").kv([
        ("Students", f"{len(lines)} added, {len(joined)} joined"), ("Practised this month", f"{len(active)} of {len(joined)} ({share})"),
        ("Tests run", sum(s["tests"] for s in lines)), ("Work submitted", sum(s["subs"] for s in lines)),
        ("Average days per active student", f"{sum(len(s['days']) for s in active) / len(active):.1f}" if active else "0")])
    classes = defaultdict(list)
    for s in joined:
        classes[s["member"].get("class_name") or "No class"].append(s)
    if len(classes) > 1:
        doc.h("By class").table([[c, len(v), sum(bool(s["days"]) for s in v), sum(s["tests"] for s in v)] for c, v in sorted(classes.items())],
                                ["Class", "Joined", "Practised", "Tests"])
    top = Counter(a["machine_id"] for a in rows if a.get("machine_id") and a["kind"] in PRACTICE and a.get("user_id") in ids)
    if top:
        doc.h("Most practised machines").table([[machine_name(k), n] for k, n in top.most_common(10)], ["Machine", "Times"])
    quiet = [s for s in joined if not s["days"]]
    if quiet:
        doc.h(f"Did not practise this month ({len(quiet)})").table(
            [[s["member"].get("roll_no") or "-", s["member"].get("full_name") or s["member"]["email"], s["member"].get("class_name") or "-"] for s in quiet],
            ["Roll no", "Name", "Class"], widths=[36, 100, 46], max_rows=1000)
    doc.h("Every student").table(
        [[s["member"].get("roll_no") or "-", s["member"].get("full_name") or s["member"]["email"], s["member"].get("class_name") or "-", len(s["days"]),
          s["tests"], s["machines"], s["subs"], s["last"].strftime("%d %b") if s["last"] else ("-" if s["member"].get("user_id") else "Not joined")] for s in lines],
        ["Roll no", "Name", "Class", "Days", "Tests", "Machines", "Submitted", "Last day"], widths=[24, 48, 26, 14, 14, 20, 20, 18], max_rows=5000, font_size=7.6)
    doc.note("Days are days with practical work in ORINNCO: a test, saved result, submission, viva, exam or lab record. Opening a page does not count. "
             "This is practice in a simulation, not attendance in the real laboratory.")
    if not complete:
        doc.note(f"This month has more than {MAX_ROWS:,} records. The report covers the first {MAX_ROWS:,}.")
    return doc.output()
