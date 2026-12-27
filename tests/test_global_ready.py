"""QA audit logs, the wet lab to bioinformatics link and foreign prices."""
from core import bio_handoff as B
from core import country_pricing as C
from core import qa_audit as Q
from core.labdata import BY_ID

# units of each currency for 1 US dollar, 27 Dec 2026 (rounded): only used to catch prices that are far off
USD = {"LKR": 334, "BDT": 125, "USD": 1, "GBP": 0.78, "CAD": 1.44, "AUD": 1.53, "NZD": 1.85, "SGD": 1.3, "AED": 3.67, "SAR": 3.75,
       "PKR": 277, "NPR": 149, "MYR": 4.16, "PHP": 64, "IDR": 18430, "THB": 34, "JPY": 162, "KRW": 1335, "ZAR": 17.8, "NGN": 1396,
       "KES": 130, "GHS": 12.1, "BRL": 5.65, "MXN": 19.9, "CHF": 0.86, "NOK": 9.95, "SEK": 10.5, "DKK": 7, "TRY": 51.6, "EGP": 54}


def test_every_audit_log_has_three_valid_deviations():
    for group in ("hplc", "uvvis", "pcr"):
        for c in Q.CASES[group]:
            assert len(c["bad"]) == 3 and all(1 <= r <= len(c["rows"]) and x[0] in Q.REASONS for r, x in c["bad"].items())
    assert Q.has_cases("hplc-system") and Q.has_cases("uv-visible-spectrophotometer") and not Q.has_cases("compound-microscope")


def test_audit_grading():
    c = Q.CASES["hplc"][0]
    full = {r: x[0] for r, x in c["bad"].items()}
    assert Q.grade(c, full)["score"] == 100
    r = Q.grade(c, {1: "expired_cal", 4: "no_name", 2: "overwrite"})
    assert (r["right"], r["row_only"], r["missed"], r["false"]) == ([1], [4], [7], [2]) and r["score"] == 40
    assert Q.grade(c, {2: "overwrite"})["score"] == 0
    assert Q.report("HPLC System", c, full, Q.grade(c, full)).output()[:4] == b"%PDF"


def test_teaching_sample():
    dna = B.SAMPLE["dna"]
    assert len(dna) % 3 == 0 and dna.startswith("ATG") and set(dna) == set("ACGT")
    assert all(mid in BY_ID for mid in B.MACHINES)


def test_local_prices_are_small_everywhere():
    for table in (C.LOCAL_STUDENT_PRICES, C.LOCAL_RESEARCHER_PRICES):
        for country, price in table.items():
            usd = price / USD[C.COUNTRY_CURRENCY[country]]
            assert 1 <= usd <= 6, (country, price, round(usd, 2))
