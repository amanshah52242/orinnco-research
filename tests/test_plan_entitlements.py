from core import billing


def test_plan_prices_are_local_india_prices_and_higher_international_bases():
    assert billing.PLANS["student_year"]["price"] == 1001
    assert billing.PLANS["researcher_year"]["price"] == 1111
    assert billing.PLANS["student_year"]["international_price"] == 1001
    assert billing.PLANS["researcher_year"]["international_price"] == 1111


def test_plan_price_selects_india_or_international_base():
    india = {"country": "IN", "currency": "INR", "rate": 1.0}
    foreign = {"country": "US", "currency": "USD", "rate": 0.012}
    foreign_inr_fallback = {"country": "JP", "currency": "INR", "rate": 1.0}
    assert billing.local_plan_price("student_year", india) == 1001
    assert billing.local_plan_price("researcher_year", india) == 1111
    assert billing.local_plan_price("student_year", foreign) == billing.country_pricing.plan_price(1001 * billing.FOREIGN_FEES, foreign, "student")
    assert billing.local_plan_price("researcher_year", foreign) == billing.country_pricing.plan_price(1111 * billing.FOREIGN_FEES, foreign, "researcher")
    assert billing.local_plan_price("student_year", foreign_inr_fallback) == 1082
    assert billing.local_plan_price("researcher_year", foreign_inr_fallback) == 1200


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


def test_free_launch_is_off_by_default_even_without_payment_credentials(monkeypatch):
    monkeypatch.setattr(billing, "_secret", lambda name, default="": "")
    monkeypatch.setattr(billing, "app_setting", lambda key, default=None: default)
    monkeypatch.setattr(billing, "payment_option_added", lambda: False)
    assert billing.FREE_LAUNCH is False
    assert billing.free_launch() is False
    assert billing._free_now(None) is False


def test_stale_free_launch_overrides_cannot_unlock_paid_features(monkeypatch):
    monkeypatch.setattr(billing, "_secret", lambda name, default="": "true")
    monkeypatch.setattr(billing, "app_setting", lambda key, default=None: True)
    assert billing.FREE_LAUNCH is False
    assert billing.free_launch() is False
