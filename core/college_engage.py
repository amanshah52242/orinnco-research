"""Points, levels, streaks, badges, the daily challenge and the class leaderboard for college students.

Everything is worked out from what ORINNCO already records (user_activity, submissions and tasks),
so no new table is needed. Pure functions: easy to test.
"""
import datetime as dt
import hashlib
from collections import Counter, defaultdict

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

# Points for each recorded action. Test runs count at most DAILY_TEST_CAP times a day, so nobody
# climbs the board by pressing Run again and again.
POINTS = {"test_run": 10, "practical_open": 5, "result_saved": 5, "machine_open": 2,
          "submission": 20, "certificate": 50, "joined_college": 10}
DAILY_TEST_CAP = 15
CHALLENGE_BONUS = 15
ON_TIME_BONUS = 10
WEEKLY_GOAL = 5  # tests a week

LEVELS = [(0, "Lab Rookie", "🧫"), (100, "Bench Explorer", "🔬"), (300, "Lab Technician", "🧪"),
          (700, "Research Scholar", "🧬"), (1500, "Lab Master", "🏆"), (3000, "ORINNCO Legend", "🌐")]


def _time(value):
    if not value:
        return None
    if isinstance(value, dt.datetime):
        return value
    try:
        t = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def ist_day(value):
    t = _time(value)
    return t.astimezone(IST).date() if t else None


def today():
    return dt.datetime.now(IST).date()


def challenge_machine(day, college_id, machine_ids):
    """Today's challenge machine: the same for the whole college on a day, different every day."""
    ids = sorted(machine_ids)
    if not ids:
        return None
    digest = hashlib.sha256(f"{college_id}:{day.isoformat()}".encode()).hexdigest()
    return ids[int(digest[:8], 16) % len(ids)]


def points(activity, submissions=(), tasks_by_id=None, college_id="", machine_ids=(), since=None):
    """Points for one person's activity rows (and their submissions) since a time (None = all)."""
    since_t = _time(since)
    total, tests_per_day, challenge_days = 0, Counter(), set()
    for a in activity:
        t = _time(a.get("created_at"))
        if since_t and (not t or t < since_t):
            continue
        kind, day = a.get("kind"), ist_day(a.get("created_at"))
        if kind == "test_run":
            tests_per_day[day] += 1
            if tests_per_day[day] > DAILY_TEST_CAP:
                continue
        total += POINTS.get(kind, 0)
        if (kind in ("test_run", "practical_open") and day and day not in challenge_days and machine_ids
                and a.get("machine_id") == challenge_machine(day, college_id, machine_ids)):
            challenge_days.add(day)
            total += CHALLENGE_BONUS
    for s in submissions:
        t = _time(s.get("submitted_at"))
        if since_t and (not t or t < since_t):
            continue
        task = (tasks_by_id or {}).get(s.get("assignment_id")) or {}
        due = _time(task.get("due_at"))
        if due and t and t <= due:
            total += ON_TIME_BONUS
    return total


def level(total):
    """(number, name, icon, points at this level, points for the next level or None)."""
    n = 0
    for i, (floor, _name, _icon) in enumerate(LEVELS):
        if total >= floor:
            n = i
    floor, name, icon = LEVELS[n]
    nxt = LEVELS[n + 1][0] if n + 1 < len(LEVELS) else None
    return n + 1, name, icon, floor, nxt


def active_days(activity):
    return {d for d in (ist_day(a.get("created_at")) for a in activity) if d}


def streak(days, on=None):
    """Days in a row with any activity, ending today (or yesterday, so the streak is not lost before lunch)."""
    on = on or today()
    day = on if on in days else on - dt.timedelta(days=1)
    n = 0
    while day in days:
        n += 1
        day -= dt.timedelta(days=1)
    return n


def badges(activity, submissions, tasks_by_id, rank=None, total=0, certificates=0, best_streak=0):
    """[(icon, name, how to earn, earned)] in a fixed order."""
    kinds = Counter(a.get("kind") for a in activity)
    machines = {a.get("machine_id") for a in activity if a.get("machine_id")}
    on_time = 0
    for s in submissions:
        due = _time(((tasks_by_id or {}).get(s.get("assignment_id")) or {}).get("due_at"))
        t = _time(s.get("submitted_at"))
        on_time += bool(due and t and t <= due)
    return [
        ("🧪", "First test", "Run your first machine test", kinds["test_run"] >= 1),
        ("🧭", "Explorer", "Practise 5 different machines", len(machines) >= 5),
        ("🛠️", "Machine master", "Practise 20 different machines", len(machines) >= 20),
        ("🔥", "On fire", "Practise 3 days in a row", best_streak >= 3),
        ("⚡", "Unstoppable", "Practise 7 days in a row", best_streak >= 7),
        ("📤", "Submitter", "Submit your first task", len(submissions) >= 1),
        ("⏰", "Always on time", "Submit 5 tasks before the deadline", on_time >= 5),
        ("💯", "Century", "Score 100 points", total >= 100),
        ("🎓", "Certified", "Earn an ORINNCO certificate", certificates >= 1 or kinds["certificate"] >= 1),
        ("👑", "Top 3", "Be in your college's top 3 this week", bool(rank and rank <= 3)),
    ]


def best_streak(days):
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d == prev + dt.timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return best


def display_name(member):
    """First name and last initial (classmates see only this)."""
    full = (member.get("full_name") or member.get("email", "").split("@")[0]).strip()
    parts = full.split()
    if len(parts) >= 2:
        return f"{parts[0].title()} {parts[-1][0].upper()}."
    return (parts[0].title() if parts else "Student")


def leaderboard(students, activity, submissions, tasks_by_id, college_id, machine_ids, since):
    """Students with an account, by points since a time: [{user_id, name, points, rank}]."""
    by_user, subs_by_user = defaultdict(list), defaultdict(list)
    for a in activity:
        by_user[a.get("user_id")].append(a)
    for s in submissions:
        subs_by_user[s.get("user_id")].append(s)
    rows = []
    for m in students:
        uid = m.get("user_id")
        if not uid:
            continue
        rows.append({"user_id": uid, "name": display_name(m),
                     "points": points(by_user[uid], subs_by_user[uid], tasks_by_id, college_id, machine_ids, since)})
    rows.sort(key=lambda r: (-r["points"], r["name"]))
    rank, last = 0, None
    for i, r in enumerate(rows, 1):
        if r["points"] != last:
            rank, last = i, r["points"]
        r["rank"] = rank
    return rows


def heatmap_html(days, weeks=6, on=None):
    """A small GitHub-style grid of the last weeks: one square a day, brighter = more active."""
    on = on or today()
    counts = Counter(days) if not isinstance(days, Counter) else days
    start = on - dt.timedelta(days=on.weekday() + 7 * (weeks - 1))
    cols = []
    for w in range(weeks):
        cells = []
        for d in range(7):
            day = start + dt.timedelta(days=7 * w + d)
            n = counts.get(day, 0)
            lvl = 0 if day > on or n == 0 else 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4
            cells.append(f'<div class="ce-cell l{lvl}" title="{day:%d %b}: {n} actions"></div>')
        cols.append('<div class="ce-col">' + "".join(cells) + "</div>")
    return '<div class="ce-heat">' + "".join(cols) + "</div>"
