"""Text of ORINNCO's policies. Shown in the app (legal.py, Plans page) and on orinnco.com/legal."""

# ------------------------------------------------------------------
# OWNER: change these before going live.
# These documents are DRAFTS / templates. They are not legal advice.
# Please have them reviewed by a lawyer before relying on them.
# ------------------------------------------------------------------
SITE_NAME = "ORINNCO Research"
SITE_URL = "https://orinnco.com"
CONTACT_EMAIL = "hello@orinnco.com"   # support / contact email shown on the policy pages
GRIEVANCE_OFFICER = "Aman Shah"  # <-- required for Indian websites
LAST_UPDATED = "17 December 2026"
COOKIES_UPDATED = "31 December 2026"

DOCS = ["Privacy Policy", "Terms & Conditions", "Disclaimer", "Cookie Policy",
        "Acceptable Use", "Contact & Grievance"]

PRIVACY = f"""
**Last updated:** {LAST_UPDATED}

This Privacy Policy explains how {SITE_NAME} ("we", "us") collects, uses and protects your
personal data when you use {SITE_URL} (the "Service"). We follow India's Digital Personal
Data Protection Act, 2023 (DPDP Act) and the Information Technology Act, 2000.

#### 1. Data we collect
- **Account data:** your email address and an encrypted password (handled by Supabase Auth).
- **Profile data:** a profile photo, if you upload one.
- **Content you create:** research projects, notes, saved papers, saved BLAST results and idea / startup submissions.
- **Sequences and search terms** you type into the tools.
- **Technical data:** basic logs such as browser type and time of access, kept by our hosting providers.

We do not knowingly collect sensitive data such as health records, bank details or government IDs. Please do not enter them.

#### 2. Why we use it
- To create your account and let you log in.
- To run the research tools and show you results.
- To save your projects, notes and submissions so you can see them later.
- To review idea submissions you send to us.
- To keep the Service secure and fix problems.

We do **not** sell your personal data, and we do not use it for advertising.

#### 3. Third-party services we use
To run the tools, some data is sent to these services:

| Service | What it does | Data sent |
|---|---|---|
| Supabase | Login, database, photo storage | Email, password (encrypted), your saved content, photo |
| Streamlit Community Cloud | Hosts the website | Technical logs |
| NCBI (BLAST, Gene, Taxonomy, PubMed) | Sequence search, gene and literature data | Sequences and search terms you enter |
| EMBL-EBI / UniProt / Europe PMC | Protein and literature data | Accession IDs and search terms you enter |
| RCSB PDB | Protein structures | PDB IDs you enter |

These services have their own privacy policies. Sequences sent to public databases such as NCBI BLAST may be
stored by them for a limited time. **Do not submit confidential or unpublished sequences** if this is a concern.

#### 4. How long we keep data
We keep your account data while your account is active. You can ask us to delete your account and data at any time.

#### 5. Your rights
Under the DPDP Act you can ask to access, correct or erase your personal data, withdraw consent, and raise a
complaint. Email **{CONTACT_EMAIL}**. We will reply within 30 days. You may also complain to the Data Protection Board of India.

#### 6. Security
We use secure connections (HTTPS), encrypted passwords and row-level security so that each user can only see
their own records. No system is 100% secure, so please use a strong password.

#### 7. Children
The Service is meant for students and researchers aged 18 or above. Users under 18 should use it only with a parent's or guardian's consent.

#### 8. Changes
We may update this policy. The "Last updated" date will change, and important changes will be shown on the website.
"""

TERMS = f"""
**Last updated:** {LAST_UPDATED}

By creating an account or using {SITE_NAME} you agree to these Terms. If you do not agree, please do not use the Service.

#### 1. The Service
{SITE_NAME} provides bioinformatics tools, literature search, learning resources and an idea submission form for
education and research. Features may change or stop at any time.

#### 2. Your account
- Give a valid email address and keep your password safe.
- You are responsible for activity on your account.
- One person per account. Do not share accounts.

#### 3. Your content
You own the projects, notes and ideas you submit. You give us permission to store and display them to you, and,
for idea submissions, to review them. We will not publish your idea without your permission.

#### 4. Acceptable use
You must follow the Acceptable Use rules on this page. We may suspend accounts that break them.

#### 5. Third-party data
Results come from public databases (NCBI, UniProt, EBI, PDB, Europe PMC). Their data is subject to their own terms and licences. Please cite them in your work.

#### 6. No warranty
The Service is provided "as is", free of charge, without any warranty. Results may be incomplete or wrong. Always verify important results.

#### 7. Limitation of liability
To the extent allowed by law, we are not liable for any loss arising from use of the Service, including loss of data, research errors or decisions based on results.

#### 8. Ending your account
You can stop using the Service and ask us to delete your account at any time. We may close accounts that misuse the Service.

#### 9. Governing law
These Terms are governed by the laws of India. Courts in Gorakhpur, Uttar Pradesh, India will have jurisdiction.

#### 10. Contact
Questions about these Terms: **{CONTACT_EMAIL}**.
"""

DISCLAIMER = f"""
**Last updated:** {LAST_UPDATED}

- {SITE_NAME} is for **education and research only**.
- It is **not** medical, clinical, diagnostic, legal or financial advice.
- Results from BLAST, UniProt, PDB and other tools come from external databases and automated calculations. They may contain errors or be out of date.
- Lab calculators give approximate values. Check them before using them in a real experiment.
- The AI assistant can make mistakes. Always check its answers against trusted sources.
- Learning content and quizzes are simplified for students and are not a substitute for textbooks or teachers.
- Submitting an idea does **not** mean we will fund, approve or partner with it. ORINNCO is not connected to BIRAC or any government body unless clearly stated.
"""

COOKIES = f"""
**Last updated:** {COOKIES_UPDATED}

#### What we use
- **Essential cookies / session storage:** needed to keep you logged in and to run the website. These are set by Streamlit and Supabase.
- **Keep me logged in (optional):** if you tick this box when you sign in, a random code saved in your browser keeps you logged in on that device. It does not contain your password. It stops working if you do not visit for 60 days. Log out to remove it.
- **ORINNCO phone app (premium):** your app code, a random number for that phone and your practice progress are kept on the phone. The random number (as a hash) and the last time it was used are kept with your account, so one code works on at most 3 devices.
- **No advertising cookies.** We do not use tracking or ad cookies.

#### Hosting provider
Streamlit Community Cloud may collect basic usage statistics. See Streamlit's privacy policy for details.

#### Your choice
You can block or delete cookies in your browser settings, but then login may stop working.
"""

ACCEPTABLE = f"""
**Last updated:** {LAST_UPDATED}

When using {SITE_NAME} you must **not**:

- Break any law, or upload content you do not have the right to share.
- Upload other people's personal data without their consent.
- Use the tools to design or improve biological weapons, toxins or anything harmful to people, animals or the environment.
- Send automated or very large numbers of requests (bots, scraping, spamming BLAST), which can get our access to public databases blocked.
- Try to hack, overload or bypass the security of the Service, or access other users' data.
- Upload viruses or harmful files.
- Submit plagiarised ideas or claim others' work as your own.
- Harass or abuse other people.

We may remove content and suspend accounts that break these rules.
"""

CONTACT = f"""
#### Contact us
- Email: **{CONTACT_EMAIL}**
- Website: {SITE_URL}

#### Grievance Officer (IT Rules, 2021 and DPDP Act, 2023)
- Name: **{GRIEVANCE_OFFICER}**
- Email: **{CONTACT_EMAIL}**

We will acknowledge a complaint within 24 hours and try to resolve it within 15 days.

#### Delete my account / data
Send an email from your registered address with the subject "Delete my account". We will delete your account and saved data within 30 days.
"""

CONTENT = {
    "Privacy Policy": PRIVACY,
    "Terms & Conditions": TERMS,
    "Disclaimer": DISCLAIMER,
    "Cookie Policy": COOKIES,
    "Acceptable Use": ACCEPTABLE,
    "Contact & Grievance": CONTACT,
}


def refund_text(mail=CONTACT_EMAIL, launch_free=False):
    """Pricing, refund and cancellation policy (Plans page tab and orinnco.com/legal).
    launch_free: add the line that everything is free (₹0) during the launch period."""
    launch = ("**Launch period: everything is free.** Right now every ORINNCO feature costs ₹0 and no payment is taken. "
              "The refund rules below apply only to paid plans and college licences in the future, once they start.\n\n"
              if launch_free else "")
    return f"""**Last updated:** 29 December 2026

{launch}**What you buy.** The ORINNCO Student plan and Researcher / College Student plan are digital subscriptions. A plan switches
on in your account right after the payment succeeds. Nothing is shipped. Access lasts for 1 year (365 days)
and does **not** renew automatically. Free accounts get a set number of lab credits each month.

**Prices.** Prices are displayed in the local currency available for your detected country. India prices are in INR. For other countries, the price is converted to the local currency and includes about 8% for payment and currency exchange costs. The final currency and amount are shown by Razorpay before payment. We may change prices in future; a change never affects a plan you have already paid for.

**Payments.** Payments are processed securely by Razorpay. We never see or store your card, UPI or bank details.

**Refunds.**

- If you are not happy, email **{mail}** within **7 days** of your first purchase for a full refund.
- If you were charged twice, or paid but your plan did not switch on, we refund or fix it in full.
- Approved refunds go back to the original payment method within **5-7 working days**.
- After 7 days, or for renewals, we do not refund the unused part of a plan.

**Cancellation.** Plans do not auto-renew, so there is nothing to cancel. Your access simply ends on the
expiry date. You keep certificates you have already earned.

**College plans** follow the terms in the invoice or agreement signed with the institution.

**Contact.** {mail}. We reply within 2 working days.
"""
