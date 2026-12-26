"""Job 64 part 3 (24 Dec 2026): one open request about Google's bill (google_proof, google_credit, the month card's question) is asked once, reminded at most once a week,
and never twice in one day by two different roads. Fake mode, a planted clock."""
from whatifs import core, notify as NT
from whatifs.org import finance as FIN
from tests.test_p1_credit import _claim, _open      # noqa: F401
from tests.test_p1_share import month, _iso      # noqa: F401 - his Sheet, form D alone, a planted clock

FAL = ("recharge fal", "fal: the count says it is empty; add about USD 5: https://fal.ai/dashboard/billing")
def bills(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") in ("google_proof", "google_credit") or (r.get("kind") == "month_card" and FIN.PROOF_YES in str(r.get("buttons")))]
def lapse(aid, when): core.store().update("Owner_Actions", "id", aid, {"status": "DEFAULTED", "answered_at": when, "answer": "the plan counts no Google credit this month"})
def needs(monkeypatch, *extra):
    real = FIN._month_needs; monkeypatch.setattr(FIN, "_month_needs", lambda now: [*extra, *real(now)])


def test_an_unanswered_proof_is_asked_again_a_week_later_not_four_days(month):
    _claim(month); now = month.at("2027-01-05 06:00"); aid = FIN.google_proof_card(now); assert aid; lapse(aid, "2027-01-09T06:00:00Z"); month.fresh()
    for d in ("2027-01-09 07:00", "2027-01-11 06:00"): assert FIN.google_proof_card(month.at(d)) == "", d
    assert FIN.google_proof_card(month.at("2027-01-12 07:00")) and len(_open()) == 1


def test_the_month_card_and_the_proof_never_ask_it_on_one_day(month, monkeypatch):
    _claim(month); needs(monkeypatch, FAL); now = month.at("2027-02-01 06:00"); aid = FIN.month_card(now); assert aid and FIN.PROOF_YES in str(_row(aid)["buttons"])
    assert FIN.google_proof_card(month.at("2027-02-04 06:00")) == "" and [r["kind"] for r in bills()] == ["google_credit", "month_card"]      # his claim, then the month card's one question


def test_the_month_card_again_two_days_later_goes_without_the_google_question(month, monkeypatch):
    _claim(month); needs(monkeypatch, FAL); a = FIN.month_card(month.at("2027-02-01 06:00")); assert BILL in _row(a)["text"]
    b = FIN.month_card(month.at("2027-02-03 07:00")); r = _row(b); assert b and b != a and r["status"] == "OPEN", r
    assert BILL not in r["text"] and "Google's billing page" not in r["text"] and int(r["text"].split()[2]) == int(_row(a)["text"].split()[2]) - 1 and "recharge fal" in r["text"] and FIN.PROOF_YES not in r["buttons"], r["text"]
    assert NT.answer(b, FIN.MONTH_DONE, who="dash")


def test_a_month_card_with_nothing_else_is_not_sent_again_within_the_week(month, monkeypatch):
    _claim(month); monkeypatch.setattr(FIN, "_month_needs", lambda now, real=FIN._month_needs: [n for n in real(now) if n[0] == BILL])
    assert FIN.month_card(month.at("2027-02-01 06:00")); assert FIN.month_card(month.at("2027-02-03 07:00")) == "" and [r["kind"] for r in bills()] == ["google_credit", "month_card"]


def test_a_proof_while_one_stands_is_the_one_that_stands(month):
    _claim(month); now = month.at("2027-01-05 06:00"); aid = FIN.google_proof_card(now)
    assert NT.send("google_proof", "again?", [("Yes", FIN.PROOF_YES)], dedupe_key="google_proof|2027-01|9") == aid and len(bills()) == 2      # the claim, answered, and the one proof


BILL = getattr(NT, "BILL_NEED", "look for your Google AI Pro credit")      # finance._month_needs' own words
def _row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
