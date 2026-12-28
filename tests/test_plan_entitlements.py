from core import billing


def test_plan_prices_are_the_requested_annual_inr_prices():
    assert billing.PLANS["student_year"]["price"] == 1001
    assert billing.PLANS["researcher_year"]["price"] == 1111


def test_active_student_plan_does_not_unlock_research(monkeypatch):
    row = {"plan": "pro", "status": "active"}
    monkeypatch.setattr(billing, "get_subscription", lambda: row)
    monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: True)
    monkeypatch.setattr(billing, "has_college_access", lambda: False)

    assert billing.has_research_access() is False


def test_researcher_plan_unlocks_all_research(monkeypatch):
    row = {"plan": "researcher", "status": "active"}
    monkeypatch.setattr(billing, "get_subscription", lambda: row)
    monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: True)
    monkeypatch.setattr(billing, "has_college_access", lambda: False)

    assert billing.has_research_access() is True


def test_free_accounts_keep_the_listed_basic_research_tools(monkeypatch):
    monkeypatch.setattr(billing, "get_subscription", lambda: None)
    monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: False)

    assert billing.has_research_access() is True

def test_student_plan_does_not_unlock_researcher_only_tools_or_ai(monkeypatch):
    row = {"plan": "pro", "status": "active"}
    monkeypatch.setattr(billing, "get_subscription", lambda: row)
    monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: True)
    monkeypatch.setattr(billing, "has_college_access", lambda: False)
    monkeypatch.setattr(billing, "_free_now", lambda _row=None: False)

    assert billing.is_researcher() is False


def test_researcher_plan_unlocks_researcher_only_tools_and_ai(monkeypatch):
    row = {"plan": "researcher", "status": "active"}
    monkeypatch.setattr(billing, "get_subscription", lambda: row)
    monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: True)
    monkeypatch.setattr(billing, "has_college_access", lambda: False)
    monkeypatch.setattr(billing, "_free_now", lambda _row=None: False)

    assert billing.is_researcher() is True

def test_paid_student_stays_excluded_from_research_even_during_free_launch(monkeypatch):
    row = {"plan": "pro", "status": "active"}
    monkeypatch.setattr(billing, "get_subscription", lambda: row)
    monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: True)
    monkeypatch.setattr(billing, "has_college_access", lambda: False)
    monkeypatch.setattr(billing, "_free_now", lambda _row=None: True)

    assert billing.has_research_access() is False
    assert billing.is_researcher() is False


def test_researcher_plan_keeps_full_access_during_free_launch(monkeypatch):
    row = {"plan": "researcher", "status": "active"}
    monkeypatch.setattr(billing, "get_subscription", lambda: row)
    monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: True)
    monkeypatch.setattr(billing, "has_college_access", lambda: False)
    monkeypatch.setattr(billing, "_free_now", lambda _row=None: True)

    assert billing.has_research_access() is True
    assert billing.is_researcher() is True

def test_both_paid_plans_unlock_all_student_lab_features(monkeypatch):
    for plan_name in ("pro", "researcher"):
        row = {"plan": plan_name, "status": "active"}
        monkeypatch.setattr(billing, "get_subscription", lambda row=row: row)
        monkeypatch.setattr(billing, "has_paid_plan", lambda _row=None: True)
        monkeypatch.setattr(billing, "has_college_access", lambda: False)
        monkeypatch.setattr(billing, "_free_now", lambda _row=None: False)
        assert billing.is_pro() is True
