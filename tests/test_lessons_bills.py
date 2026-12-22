"""LESSONS 3 (22 Dec 2026, BRIEFS/LESSONS_BRIEF.md point 3; NO_HANDS row 28): the count of the month's money is held beside the real bills. Google's bill is typed
into one box on his money page, once a month and never a message; fal's (the ElevenLabs voice is bought there too) is read by itself where the key may read
it, else it has the same box. What is found corrects our count for the months after, between 0.6 and 1.4. No figure of a real account is here. Fake mode, no keys."""
import datetime as dt
import json
import pytest
from whatifs import bills as B, core, dash as D, governor as G, manage as MG
from whatifs.core import store
from tests.test_dash_panel import _render

JAN = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
FX = 117.0; PAGE = FX * 92.2 / 117.0      # what Google's page divides by: rupees before the card's fee and tax


@pytest.fixture
def clock(monkeypatch, setting):
    """A clock every loaded module reads; December holds Rs 2,340 of Google (USD 20) and Rs 1,170 of fal (USD 10), January Rs 1,000 and Rs 500."""
    import sys
    box = {"now": JAN}; real = core.now_utc; new = lambda: box["now"]
    for n, m in list(sys.modules.items()):
        if n.startswith("whatifs") and getattr(m, "now_utc", None) is real: monkeypatch.setattr(m, "now_utc", new)
    setting("USD_INR", "117")
    row = lambda day, prov, inr, **k: dict({"ts": f"{day}T10:00:00Z", "provider": prov, "item": "x", "inr": inr}, **k)
    store().append("Cost_Log", [row("2026-12-10", "google", 2000), row("2026-12-20", "google", 340), row("2026-12-20", "google", 99999, basis="summary"), row("2026-12-11", "fal", 1170),
                                row("2027-01-02", "google", 1000), row("2027-01-03", "fal", 500), row("2027-01-03", "anthropic", 100)])
    core.refresh_spend(); return box

def _box(svc): return next((b for b in D.panel({"acks": []})["balances"]["bills"] if b["id"] == svc), None)
def _tap(v): ok, note = D.route(v); core.refresh_spend(); return ok, note


# ------------------------------------------------------------------ Google: the box and the factor
def test_the_box_asks_for_last_month_and_what_he_types_corrects_the_months_after(clock):
    b = _box("google"); assert b["ask"] and b["text"] == "Google's page says Rs __ for December" and b["unit"] == "Rs" and b["url"].startswith("https://"), b
    assert core.month_spend() == 1600 and core.month_spend("google") == 1000
    ok, note = _tap(f"BILL|google|{20 * 1.2 * PAGE:.2f}")                                        # the bill was a fifth above our count, both before fee and tax
    assert ok and "1.2" in note, note
    assert core.month_spend("google") == pytest.approx(1200, abs=1) and core.month_spend() == pytest.approx(1800, abs=1) and G.own_spend_inr() == pytest.approx(1800, abs=1)
    assert core.month_spend("fal") == 500                                                       # nobody else's count moves
    b = _box("google"); assert not b["ask"] and "1.2" in b["note"] and "December" in b["note"], b      # once a month
    assert [float(r["inr"]) for r in store().rows("Cost_Log")][:2] == [2000, 340]                       # the ledger's rows stay as they were written


def test_the_same_money_in_two_ways_is_no_correction(clock):
    """Google's page is before the card's fee and tax and our count holds both: the same bill typed as the page shows it must change nothing."""
    ok, note = _tap(f"BILL|google|{20 * PAGE:.2f}"); assert ok and core.month_spend("google") == pytest.approx(1000, abs=1), note


@pytest.mark.parametrize("times", [0.5, 1.5])
def test_a_number_too_far_from_our_count_is_refused_with_one_line(clock, times):
    ok, note = _tap(f"BILL|google|{20 * times * PAGE:.2f}")
    assert not ok and "0.6" in note and "1.4" in note and "\n" not in note and len(note) < 260, note
    assert core.month_spend("google") == 1000 and _box("google")["ask"]


@pytest.mark.parametrize("typed", ["", "0", "-5", "abc", "nan", "inf"])
def test_empty_or_no_number_changes_nothing(clock, typed):
    assert not _tap(f"BILL|google|{typed}")[0] and core.month_spend("google") == 1000 and str(core.S("BILL_FACTORS") or "") == ""


def test_the_correction_of_a_month_stays_until_the_next_one_is_typed(clock):
    _tap(f"BILL|google|{20 * 1.2 * PAGE:.2f}")
    clock["now"] = dt.datetime(2027, 2, 4, 6, 0, tzinfo=dt.timezone.utc)
    store().append("Cost_Log", [{"ts": "2027-02-02T10:00:00Z", "provider": "google", "item": "x", "inr": 100}]); core.refresh_spend()
    assert core.month_spend("google") == pytest.approx(120, abs=0.5) and _box("google")["text"].endswith("for January")
    ok, note = _tap(f"BILL|google|{1000 / FX * 0.9 * PAGE:.2f}")                                    # January's own count is its raw rows: no correction on a correction
    assert ok and core.month_spend("google") == pytest.approx(90, abs=0.5), note
    from whatifs.core import cost
    cost("x", "google", 1, 1.0, "E"); assert core.month_spend("google") == pytest.approx(90 + 117 * 0.9, abs=0.6)      # what is spent in this very job too


def test_what_the_google_credit_paid_is_never_more_than_the_corrected_count(clock, monkeypatch):
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "google_credit_inr", lambda now=None: 4000.0); _tap(f"BILL|google|{20 * 0.8 * PAGE:.2f}")
    assert FIN.google_cover() == pytest.approx(800, abs=1) and G.own_spend_inr() == pytest.approx(600, abs=1)


# ------------------------------------------------------------------ fal: its own number, read by itself; else the same box
class _R:
    def __init__(self, code, j=None): self.status_code, self._j, self.text = code, j or {}, ""
    def json(self): return self._j

def test_fals_own_number_is_read_by_itself_once_a_month(clock, monkeypatch):
    seen = []; pages = [{"summary": [{"endpoint_id": "a", "cost_total": 6.0}, {"endpoint_id": "elevenlabs/tts", "cost": 3.0}], "has_more": True, "next_cursor": "Mg=="}, {"summary": [{"endpoint_id": "a", "cost_total": 6.0}, {"endpoint_id": "b", "cost_total": 2.0}], "has_more": False}]      # a row its second page repeats is one row
    monkeypatch.setattr(B, "FAKE", False); monkeypatch.setattr(B, "env", lambda k: "k"); monkeypatch.setattr(B.requests, "get", lambda url, **k: seen.append((url, k["params"])) or _R(200, pages[len(seen) - 1]))
    B.monthly(); core.refresh_spend(); assert core.month_spend("fal") == pytest.approx(550, abs=1) and len(seen) == 2      # USD 11 beside our 10
    assert seen[0][0] == "https://api.fal.ai/v1/models/usage" and seen[0][1]["start"] == "2026-12-01" and seen[0][1]["end"] == "2027-01-01" and seen[1][1]["cursor"] == "Mg=="
    b = _box("fal"); assert not b["ask"] and "by itself" in b["note"] and "1.1" in b["note"], b
    B.monthly(); assert len(seen) == 2 and not store().rows("Owner_Actions")                       # once, and never a message


def test_a_page_that_never_answers_gives_the_box_on_the_third_day(clock, monkeypatch):
    monkeypatch.setattr(B, "FAKE", False); monkeypatch.setattr(B, "env", lambda k: "k")
    def dead(url, **k): raise OSError("no route")
    monkeypatch.setattr(B.requests, "get", dead); B.monthly(); B.monthly(); assert _box("fal") is None
    B.monthly(); assert _box("fal")["ask"] and core.month_spend("fal") == 500


def test_nothing_is_asked_in_the_months_first_two_days(clock, monkeypatch):
    clock["now"] = dt.datetime(2027, 1, 2, 6, 0, tzinfo=dt.timezone.utc); monkeypatch.setattr(B, "FAKE", False); monkeypatch.setattr(B, "env", lambda k: "k")
    monkeypatch.setattr(B.requests, "get", lambda url, **k: pytest.fail("too early")); B.monthly(); assert _box("google") is None      # the month's bill is not whole yet


def test_a_key_that_may_not_read_the_bill_gives_the_box(clock, monkeypatch):
    seen = []; monkeypatch.setattr(B, "FAKE", False); monkeypatch.setattr(B, "env", lambda k: "k"); monkeypatch.setattr(B.requests, "get", lambda url, **k: seen.append(1) or _R(403))
    assert _box("fal") is None; B.monthly(); B.monthly(); assert len(seen) == 1
    b = _box("fal"); assert b["ask"] and b["text"] == "fal's page says USD __ for December" and "ElevenLabs" in b["note"], b
    ok, note = _tap("BILL|fal|9.00"); assert ok and core.month_spend("fal") == pytest.approx(450, abs=1), note


def test_a_silent_page_is_asked_again_the_next_day_and_a_wild_number_is_not_used(clock, monkeypatch):
    ans = [_R(500), _R(200, {"summary": [{"cost_total": 30.0}]})]; monkeypatch.setattr(B, "FAKE", False); monkeypatch.setattr(B, "env", lambda k: "k")
    monkeypatch.setattr(B.requests, "get", lambda url, **k: ans.pop(0)); B.monthly(); assert _box("fal") is None and core.month_spend("fal") == 500
    B.monthly(); core.refresh_spend(); b = _box("fal"); assert core.month_spend("fal") == 500 and not b["ask"] and "not used" in b["note"], b


def test_the_daily_money_job_reads_it(clock, monkeypatch):
    """The live caller: manage.money_check (cli learn)."""
    n = []; monkeypatch.setattr(B, "monthly", lambda: n.append(1)); MG.money_check(); assert n == [1]


# ------------------------------------------------------------------ the switch, the page
def test_the_switch(clock, setting):
    _tap(f"BILL|google|{20 * 1.2 * PAGE:.2f}"); setting("REAL_BILLS_ON", "FALSE"); core.refresh_spend()
    assert core.DEFAULTS["REAL_BILLS_ON"][0] == "TRUE" and core.month_spend("google") == 1000 and D.panel({"acks": []})["balances"]["bills"] == [] and not D.route("BILL|google|1900")[0]


def test_no_box_without_a_count_to_hold_beside_it(clock):
    clock["now"] = dt.datetime(2026, 12, 5, 6, 0, tzinfo=dt.timezone.utc); assert _box("google") is None      # November holds no spending of ours


def test_the_page_draws_the_box_and_sends_the_tap(clock, tmp_path):
    page = _render(D.panel({"acks": []}), tmp_path, "bills")["money"]
    assert "Google&#39;s page says" in page or "Google's page says" in page, page[-1500:]
    assert 'data-bill-amt="google"' in page and 'data-bill-go="google"' in page and "for December" in page
    src = open("mission_control/mission_control.html", encoding="utf-8").read(); assert "BILL|${id}|" in src
    worker = open("mission_control/worker.js", encoding="utf-8").read(); import re
    rx = re.search(r"if \(!/(\^\[A-Z\].*?\$)/\.test\(verb\)", worker).group(1); assert re.fullmatch(rx, "BILL|google|1844.00")
