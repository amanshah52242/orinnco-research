"""Zoho Mail API sender, with a fake Zoho server (no network)."""
import pytest

from core import billing, zoho_mail


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._data = status, data

    def json(self):
        return self._data


class FakeZoho:
    def __init__(self):
        self.calls, self.fail_send = [], False

    def post(self, url, params=None, json=None, data=None, headers=None, timeout=None):
        self.calls.append((url, params, json, headers))
        if url.endswith("/oauth/v2/token"):
            if params.get("grant_type") == "authorization_code":
                if params["code"] == "bad":
                    return FakeResp(200, {"error": "invalid_code"})
                return FakeResp(200, {"access_token": "at1", "refresh_token": "rt1", "expires_in": 3600})
            return FakeResp(200, {"access_token": "at2", "expires_in": 3600})
        assert headers["Authorization"] == "Zoho-oauthtoken at2"
        if url.endswith("/messages/attachments"):
            assert params == {"fileName": "ORINNCO_Payment_Invoice.pdf"} and data.startswith(b"%PDF")
            return FakeResp(200, {"status": {"code": 200}, "data": {
                "storeName": "S1", "attachmentPath": "/p/1", "attachmentName": "ORINNCO_Payment_Invoice.pdf"}})
        if url.endswith("/messages"):
            if self.fail_send:
                return FakeResp(400, {"status": {"code": 400, "description": "Invalid Input"},
                                      "data": {"errorCode": "INVALID_DATA"}})
            return FakeResp(200, {"status": {"code": 200, "description": "success"}, "data": {}})
        raise AssertionError(url)


@pytest.fixture
def zoho(monkeypatch):
    fake = FakeZoho()
    monkeypatch.setattr(zoho_mail.requests, "post", fake.post)
    for k, v in {"ZOHO_CLIENT_ID": "cid", "ZOHO_CLIENT_SECRET": "csec", "ZOHO_REFRESH_TOKEN": "rt1"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    zoho_mail._token_cache().update({"token": "", "until": 0.0, "for": "", "mailbox": None})
    return fake


def test_exchange_code_gives_refresh_token(zoho):
    assert zoho_mail.exchange_code(" code1 ", "cid", "csec")["refresh_token"] == "rt1"
    url, params, *_ = zoho.calls[-1]
    assert url == "https://accounts.zoho.in/oauth/v2/token" and params["grant_type"] == "authorization_code"
    with pytest.raises(zoho_mail.ZohoMailError, match="invalid_code"):
        zoho_mail.exchange_code("bad", "cid", "csec")


def test_send_with_pdf_uses_india_api_and_caches_token(zoho):
    pdf = b"%PDF-1.4 invoice"
    assert zoho_mail.send("s@x.in", "Invoice", html="<b>hi</b>", attachments=[("ORINNCO_Payment_Invoice.pdf", pdf)])
    sent = zoho.calls[-1]
    assert sent[0] == "https://mail.zoho.in/api/accounts/8553010000000002001/messages"
    assert sent[2]["fromAddress"] == "hello@orinnco.com" and sent[2]["mailFormat"] == "html"
    assert sent[2]["attachments"] == [{"storeName": "S1", "attachmentPath": "/p/1",
                                       "attachmentName": "ORINNCO_Payment_Invoice.pdf"}]
    zoho_mail.send("owner@x.in", "Notice", text="plain")
    assert zoho.calls[-1][2]["mailFormat"] == "plaintext"
    assert sum(1 for c in zoho.calls if c[0].endswith("/oauth/v2/token")) == 1  # token reused


def test_zoho_error_is_reported(zoho):
    zoho.fail_send = True
    with pytest.raises(zoho_mail.ZohoMailError, match="INVALID_DATA"):
        zoho_mail.send("s@x.in", "Hi", text="x")


def test_billing_uses_zoho_for_owner_notice_and_test_email(zoho, monkeypatch):
    monkeypatch.setenv("SUPPORT_EMAIL", "hello@orinnco.com")
    assert billing.mail_ready() and billing.mail_route() == "Zoho Mail API"
    assert billing._notify_owner("College payment activated: X", "details")
    assert zoho.calls[-1][2]["subject"] == "[ORINNCO] College payment activated: X"
    ok, message = billing.send_test_email()
    assert ok and "Zoho Mail API" in message


def test_nothing_set_up_means_no_email(monkeypatch):
    for k in ("ZOHO_CLIENT_ID", "ZOHO_CLIENT_SECRET", "ZOHO_REFRESH_TOKEN", "SMTP_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    assert not billing.mail_ready()
    assert billing.send_test_email() == (False, "Email is not set up yet.")


def test_old_mailbox_is_used_until_the_new_one_is_connected(zoho, monkeypatch):
    real = zoho.post

    def only_old(url, **kw):   # the saved connection belongs to the old mailbox
        if "/accounts/8553010000000002001/" in url:
            zoho.fail_send = True
            try:
                return real(url, **kw)
            finally:
                zoho.fail_send = False
        return real(url, **kw)
    monkeypatch.setattr(zoho_mail.requests, "post", only_old)
    assert zoho_mail.send("s@x.in", "Receipt", text="x")
    assert zoho.calls[-1][2]["fromAddress"] == "orinnco@zohomail.in"
    assert zoho_mail.mailboxes() == [zoho_mail.MAILBOXES[1]]          # remembered
    monkeypatch.setattr(zoho_mail.requests, "post", real)
    monkeypatch.setenv("ZOHO_REFRESH_TOKEN", "rt-new")                # the owner connects hello@orinnco.com
    assert zoho_mail.send("s@x.in", "Receipt", text="x")
    assert zoho.calls[-1][2]["fromAddress"] == "hello@orinnco.com"


def test_only_the_present_owner_email_is_admin(monkeypatch):
    from core import admin_tools
    monkeypatch.delenv("ADMIN_EMAILS", raising=False)
    assert admin_tools.admin_emails() == {"hello@orinnco.com"}
    # nobody holds the old address any more, so a stranger who registers it must get nothing
    monkeypatch.setattr(admin_tools, "_secret", lambda name, default=None: "hello@orinnco.com, Orinnco@zohomail.in")
    assert admin_tools.admin_emails() == {"hello@orinnco.com"}
