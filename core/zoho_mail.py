"""Send ORINNCO emails through the Zoho Mail API (works on the free Zoho plan, where SMTP is blocked).

One-time set-up (the owner does this; the Admin page walks through it):
1. https://api-console.zoho.in > Self Client > Client Secret tab: copy the Client ID and Client Secret.
2. Generate Code tab: scope  ZohoMail.messages.CREATE  (10 minutes), copy the code.
3. Admin > Payments > Invoice & notice emails: paste the three values and press Connect.
   The Admin page shows three lines to paste into Streamlit Secrets:
       ZOHO_CLIENT_ID = "..."
       ZOHO_CLIENT_SECRET = "..."
       ZOHO_REFRESH_TOKEN = "..."
Optional secrets: ZOHO_ACCOUNTS_URL (default https://accounts.zoho.in), ZOHO_MAIL_API
(default https://mail.zoho.in/api), ZOHO_MAIL_ACCOUNT_ID, ZOHO_MAIL_FROM.
These values stay in Streamlit Secrets only. Never put them in code or on GitHub.
"""
import os
import time

import requests
import streamlit as st

SCOPE = "ZohoMail.messages.CREATE"
# (account id, address), tried in this order: a Zoho connection can only send from its own mailbox, so the new address
# is used as soon as it is connected and the old one keeps working until then. The ids are not secrets.
MAILBOXES = (("8553010000000002001", "hello@orinnco.com"), ("8458147000000002001", "orinnco@zohomail.in"))


class ZohoMailError(RuntimeError):
    pass


def _secret(name, default=""):
    value = os.environ.get(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def accounts_url():
    return _secret("ZOHO_ACCOUNTS_URL", "https://accounts.zoho.in").rstrip("/")


def mail_api():
    return _secret("ZOHO_MAIL_API", "https://mail.zoho.in/api").rstrip("/")


def mailboxes():
    """The mailboxes to try. Secrets fix one mailbox; otherwise the one that worked last with this connection, or all."""
    account, address = _secret("ZOHO_MAIL_ACCOUNT_ID"), _secret("ZOHO_MAIL_FROM")
    if account or address:
        known = next((m for m in MAILBOXES if account == m[0] or (not account and address == m[1])), MAILBOXES[0])
        return [(account or known[0], address or known[1])]
    cache = _token_cache()
    if cache.get("mailbox") and cache.get("for") == _secret("ZOHO_REFRESH_TOKEN"):
        return [cache["mailbox"]]
    return list(MAILBOXES)


def configured():
    return bool(_secret("ZOHO_CLIENT_ID") and _secret("ZOHO_CLIENT_SECRET") and _secret("ZOHO_REFRESH_TOKEN"))


def _token_request(params):
    resp = requests.post(accounts_url() + "/oauth/v2/token", params=params, timeout=20)
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if resp.status_code >= 400 or data.get("error") or not data.get("access_token"):
        raise ZohoMailError(f"Zoho sign-in failed: {data.get('error') or resp.status_code}")
    return data


def exchange_code(code, client_id, client_secret):
    """Turn a Self Client grant code into a refresh token (once, from the Admin page)."""
    data = _token_request({"code": code.strip(), "client_id": client_id.strip(),
                           "client_secret": client_secret.strip(), "grant_type": "authorization_code"})
    if not data.get("refresh_token"):
        raise ZohoMailError("Zoho did not return a refresh token. Generate a new code and try again.")
    return data


@st.cache_resource(show_spinner=False)
def _token_cache():
    return {"token": "", "until": 0.0, "for": "", "mailbox": None}


def _access_token():
    cache = _token_cache()
    refresh = _secret("ZOHO_REFRESH_TOKEN")
    if cache.get("for") != refresh:   # a new connection was saved: forget the old token and mailbox
        cache.update(token="", until=0.0, mailbox=None)
        cache["for"] = refresh
    if cache["token"] and time.time() < cache["until"]:
        return cache["token"]
    data = _token_request({"refresh_token": refresh, "client_id": _secret("ZOHO_CLIENT_ID"),
                           "client_secret": _secret("ZOHO_CLIENT_SECRET"), "grant_type": "refresh_token"})
    cache["token"] = data["access_token"]
    cache["until"] = time.time() + max(60, int(data.get("expires_in", 3600)) - 300)
    return cache["token"]


def _check(resp, what):
    try:
        data = resp.json()
    except ValueError:
        data = {}
    status = (data.get("status") or {})
    if resp.status_code >= 400 or (status.get("code") and int(status.get("code")) >= 400):
        detail = (data.get("data") or {}).get("errorCode") or status.get("description") or resp.status_code
        if resp.status_code == 401:
            _token_cache()["until"] = 0.0
        raise ZohoMailError(f"Zoho could not {what}: {detail}")
    return data.get("data")


def _account_url(account, token_free_path):
    return f"{mail_api()}/accounts/{account}{token_free_path}"


def _upload(token, account, filename, content):
    resp = requests.post(_account_url(account, "/messages/attachments"), params={"fileName": filename},
                         data=content, timeout=60,
                         headers={"Authorization": "Zoho-oauthtoken " + token,
                                  "Content-Type": "application/octet-stream"})
    data = _check(resp, "upload the attachment")
    data = data[0] if isinstance(data, list) else data
    return {k: data[k] for k in ("storeName", "attachmentPath", "attachmentName")}


def send(to, subject, html=None, text=None, attachments=()):
    """Send one email from the ORINNCO mailbox. attachments: [(file name, bytes)]. Raises ZohoMailError."""
    if not configured():
        raise ZohoMailError("Zoho Mail API is not connected.")
    token = _access_token()
    error = None
    for mailbox in mailboxes():
        try:
            _send_from(mailbox, token, to, subject, html, text, attachments)
            _token_cache()["mailbox"] = mailbox
            return True
        except ZohoMailError as exc:   # Zoho refused, so nothing was sent: try the next mailbox (never after a timeout)
            error = exc
    raise error


def _send_from(mailbox, token, to, subject, html, text, attachments):
    account, address = mailbox
    body = {"fromAddress": address, "toAddress": to, "subject": subject,
            "content": html if html is not None else (text or ""),
            "mailFormat": "html" if html is not None else "plaintext"}
    if attachments:
        body["attachments"] = [_upload(token, account, name, content) for name, content in attachments]
    resp = requests.post(_account_url(account, "/messages"), json=body, timeout=30,
                         headers={"Authorization": "Zoho-oauthtoken " + token})
    _check(resp, "send the email")
