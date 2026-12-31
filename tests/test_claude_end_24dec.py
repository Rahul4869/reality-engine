"""Row 17a (24 Dec 2026): his free Claude credit ends on 10 January 2027. With the clock moved: he hears of it with an amount at least 7 days before, from the end it counts as 0, and while Claude has no money no weak story and no
unjudged film is made: films wait, what lies ready goes on. Offline."""
import json, re
import pytest
from whatifs import core, dash as DS, governor as G, manage as MG, models as M, storyshort as ST
from whatifs.org import finance as FIN
from tests.test_years_24dec import _at, _utc, cards, live, plain      # noqa: F401 - live is a fixture

@pytest.fixture
def credit(live, setting):
    """USD 200 to 10 January, USD 25 of his own from before; Claude cost USD 1 a day since 14 December, the credit paid it."""
    setting("STRATEGY_ON", "TRUE"); setting("USD_INR", "100"); setting("ANTHROPIC_FUNDED_USD", "25"); setting("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 200, "from": "2026-12-13", "until": "2027-01-10"}])); setting("CREDIT_FLOOR_INR", "990")
    core.store().replace("Cost_Log", [{"ts": f"{d}T06:00:00Z", "episode_id": "SH1", "provider": "anthropic", "item": "claude", "qty": 1, "unit_usd": 1, "usd": 1, "inr": 100, "basis": "measured"} for d in [f"2026-12-{k}" for k in range(14, 32)] + ["2027-01-01", "2027-01-02"]]); FIN.forget()
    return setting

def claude(): return next(b for b in DS._balance_rows() if b["id"] == "claude")

@pytest.mark.parametrize("at", [(2027, 1, 1), (2027, 1, 3)])
def test_a_week_before_the_end_he_is_told_the_day_and_an_amount(credit, at):
    now = _utc(*at, 6)
    with _at(now):
        b = claude(); assert b["state"] == "LOW" and "2027-01-10" < b["until"] < "2027-01-16" and any(r["id"] == "bal:claude" for r in DS.low_rows()), b
        FIN.month_card(now); c, = [r for r in cards("month_card", "OPEN")]; plain(c["text"].replace(DS.recharge_urls()["claude"], ""))
        said = re.search(r"recharge Claude.*Claude: .*its free credit ends on 10 Jan; add about USD (\d+)", c["text"]); assert said and 20 <= int(said[1]) <= 45, c["text"]      # a month at a dollar a day less what is his own: never the credit's own pace

def test_with_no_money_of_his_own_the_last_day_is_the_credits(credit):
    credit("ANTHROPIC_FUNDED_USD", "15")
    with _at(_utc(2027, 1, 3, 6)): assert claude()["until"] == "2027-01-10"

def test_long_before_the_end_nothing_is_said(credit):
    with _at(_utc(2026, 12, 20, 6)): assert claude()["state"] == "OK" and G.runway_days("anthropic") == 999

def test_from_the_end_the_credit_counts_nothing(credit):
    with _at(_utc(2027, 1, 10, 6)): assert FIN.lane() and G._balance("anthropic") > 100
    FIN.forget()
    with _at(_utc(2027, 1, 11, 6)):
        assert FIN.lane() is None and G._balance("anthropic") == pytest.approx(25 - 20) and claude()["state"] == "LOW" and FIN.wide_run("story", 1.0, lambda: 1 / 0)[0] != "ran"      # what is left is his own alone; no lane of the credit runs
        credit("ANTHROPIC_FUNDED_USD", "15"); assert claude()["state"] == "EMPTY" and not G.claude_allowed()

def test_without_money_no_story_is_written_and_what_lies_ready_is_filmed(credit, monkeypatch):
    now = _utc(2027, 1, 11, 6); asked = []; ready = ST.first(); credit("STORY_STANDIN", "")      # with nobody to stand in (L81: test_standin_writer_25dec.py has the other case)
    with _at(now):
        FIN.forget(); credit("ANTHROPIC_FUNDED_USD", "15"); monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_claude", lambda r, *a, **k: asked.append(r) or 1 / 0); monkeypatch.setattr(M, "_gemini", lambda r, *a, **k: asked.append(r) or 1 / 0)
        monkeypatch.setattr(ST, "untold", lambda t=None: ready); assert ST.story("SHA", now=now)["story"]["id"] == ready["id"]
        monkeypatch.setattr(ST, "untold", lambda t=None: None)
        with pytest.raises(ST.Held, match="no story lies ready"): ST.story("SHB", now=now)
    assert asked == [], "nobody smaller wrote it"

def test_without_money_the_hourly_job_that_writes_ahead_stays_quiet(credit, monkeypatch):
    from whatifs import preprod as PP
    now = _utc(2027, 1, 11, 6); monkeypatch.setattr(PP, "_draft", lambda force, check_only: "no" if check_only else {"due": False}); monkeypatch.setattr(ST, "first_list", lambda: [])      # fewer than three stories lie ready: the least stock is asked for
    with _at(now):
        FIN.forget(); assert ST.ahead_due() and PP.run(check_only=True) == "yes"
        credit("ANTHROPIC_FUNDED_USD", "15"); credit("STORY_STANDIN", ""); monkeypatch.setattr(M, "FAKE", False); assert PP.run(check_only=True) == "no" and PP.run() == {"due": False}      # it ended red every hour: "no Opus today"

def test_the_recharge_card_says_what_the_story_road_does(credit):
    from whatifs import steward as SW
    credit("STORY_STANDIN", ""); assert SW.tell_account("claude", RuntimeError("claude 400: Your credit balance is too low to access the Anthropic API")); c, = [r for r in cards("recharge|claude")]
    assert "No new story is written" in c["text"] and "writing and checking move" not in c["text"], c["text"]
