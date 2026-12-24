"""Points, streaks, levels, badges and the leaderboard for college students."""
import datetime as dt

from core import college_engage as E

NOW = dt.datetime(2026, 12, 24, 9, 0, tzinfo=dt.timezone.utc)


def act(kind, days_ago=0, machine=None, user="u1", minutes=0):
    return {"kind": kind, "machine_id": machine, "user_id": user,
            "created_at": (NOW - dt.timedelta(days=days_ago, minutes=minutes)).isoformat()}


def test_points_cap_daily_tests_and_add_bonuses():
    rows = [act("test_run", minutes=i, machine="pcr") for i in range(20)]
    assert E.points(rows) == E.DAILY_TEST_CAP * E.POINTS["test_run"]
    day = E.ist_day(NOW)
    ch = E.challenge_machine(day, "c1", ["pcr", "hplc", "ph"])
    rows = [act("test_run", machine=ch), act("test_run", machine=ch, minutes=1)]
    assert E.points(rows, college_id="c1", machine_ids=["pcr", "hplc", "ph"]) == 20 + E.CHALLENGE_BONUS  # bonus once a day
    task = {"t1": {"due_at": (NOW + dt.timedelta(days=1)).isoformat()}}
    subs = [{"assignment_id": "t1", "submitted_at": NOW.isoformat()}]
    assert E.points([act("submission")], subs, task) == E.POINTS["submission"] + E.ON_TIME_BONUS


def test_points_since_only_counts_recent():
    rows = [act("test_run", days_ago=10), act("test_run", days_ago=1)]
    assert E.points(rows, since=NOW - dt.timedelta(days=7)) == 10


def test_streak_and_best_streak():
    today = dt.date(2026, 12, 24)
    days = {today - dt.timedelta(days=i) for i in range(4)} | {today - dt.timedelta(days=9)}
    assert E.streak(days, on=today) == 4
    assert E.streak(days - {today}, on=today) == 3  # yesterday still counts
    assert E.streak({today - dt.timedelta(days=3)}, on=today) == 0
    assert E.best_streak(days) == 4


def test_levels():
    assert E.level(0)[:2] == (1, "Lab Rookie")
    n, name, _icon, floor, nxt = E.level(210)
    assert (n, name, floor, nxt) == (2, "Bench Explorer", 100, 300)
    assert E.level(99999)[4] is None


def test_challenge_is_stable_per_day_and_changes():
    ids = [f"m{i}" for i in range(50)]
    d = dt.date(2026, 12, 24)
    assert E.challenge_machine(d, "c1", ids) == E.challenge_machine(d, "c1", list(reversed(ids)))
    picks = {E.challenge_machine(d + dt.timedelta(days=i), "c1", ids) for i in range(10)}
    assert len(picks) > 3


def test_leaderboard_ranks_ties_and_hides_surnames():
    students = [{"user_id": "u1", "full_name": "Riya Sharma"}, {"user_id": "u2", "full_name": "aman verma"},
                {"user_id": "u3", "full_name": "Kabir"}, {"user_id": None, "full_name": "Not joined"}]
    activity = [act("test_run", user="u1"), act("test_run", user="u2", minutes=1), act("practical_open", user="u3")]
    board = E.leaderboard(students, activity, [], {}, "c1", [], None)
    assert [(r["name"], r["points"], r["rank"]) for r in board] == [
        ("Aman V.", 10, 1), ("Riya S.", 10, 1), ("Kabir", 5, 3)]


def test_badges():
    rows = [act("test_run", machine=f"m{i}") for i in range(5)]
    got = {name: earned for _i, name, _how, earned in E.badges(rows, [], {}, rank=2, total=120, best_streak=3)}
    assert got["First test"] and got["Explorer"] and got["On fire"] and got["Century"] and got["Top 3"]
    assert not got["Machine master"] and not got["Certified"] and not got["Submitter"]


def test_heatmap_has_one_cell_per_day():
    html = E.heatmap_html({dt.date(2026, 12, 24): 7}, weeks=6, on=dt.date(2026, 12, 24))
    assert html.count('class="ce-cell') == 42 and "l3" in html
