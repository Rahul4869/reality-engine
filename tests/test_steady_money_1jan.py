"""WHEN MONEY GETS SHORT (1 Jan 2027): fewer films are begun while fal's prepaid purse is short, and the whole plan is back by itself after a recharge. Fake seller, fake balances, no network."""
import datetime as dt, json
import pytest
from whatifs import comicfilm as CF, core, costguard as CG, governor as G, notify as NT, paintalive as PA, scout as SC, shorts2 as SH, unwatched as UNW
from tests.test_k23_month_money import JAN1, ON
from tests.test_longmoney_26dec import T, at, pay

FX = 117.9


@pytest.fixture
def jan(setting, monkeypatch):
    """A month limit of Rs 13,250 that carries seven films: the count itself is planted, the purse alone is asked here."""
    for k, v in ON: setting(k, v)
    now = [T("2027-01-03 06:00")]; at(monkeypatch, now); monkeypatch.setenv("FAL_KEY", "made-up"); setting("FAL_FUNDED_USD", "")
    setting("PAINTED_ON", "TRUE")      # 1 Jan 2027: the count is bounded for painted films, by whatever they move (paintalive.planned)
    monkeypatch.setattr(CF, "week_most", lambda n: 7); monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(PA, "month_inr", lambda n, shorts=0: 0.0)
    monkeypatch.setattr(PA, "stop_holds", lambda n, price: n <= 7); monkeypatch.setattr(PA, "affordable", lambda: True); core._base["v"] = None
    return now

@pytest.fixture
def fal(monkeypatch):
    """fal as a fake: what its own page says is left (None: it does not answer)."""
    left = {"usd": 100.0, "asked": 0}
    def said(): left["asked"] += 1; return left["usd"]
    monkeypatch.setattr(SC, "fal_balance", said); return left

def one():
    """What one long film takes from fal at its usual price, and what its price may go over that, by the one list of prices."""
    v = next(x for x in CG.paid_steps("long") if x["key"] == "voices"); return v["usual_inr"] / FX, (v["most_inr"] - v["usual_inr"]) / FX

def purse(films): u, more = one(); return films * u + more + 0.01
def cards(): return [r for r in NT.open_rows() if r["kind"] == "recharge"]
def paper(fid="SC1", state="", **more):
    core.store().append(CF.ST.TAB, [{"ts": core.iso(JAN1), "kind": CF.PAPER, "id": fid, "short_id": state, "json": json.dumps({"id": fid, "begun": core.iso(JAN1), "step": "spoken", **more})}])


# ------------------------------------------------------------------ the plan
def test_the_month_carries_seven_and_the_purse_two(jan, fal):
    assert G.cap_inr() == 13250 and G.long_kept() == 7
    fal["usd"] = purse(2); UNW.balances()
    assert G.films_now() == 2 and G.long_kept() == 7      # what is kept for the films is kept on: nothing else may buy with it

def test_a_purse_that_carries_no_film_begins_none_and_a_recharge_brings_the_whole_plan_back_without_a_tap(jan, fal):
    assert CF.room(jan[0]); fal["usd"] = 0.9 * one()[0]; UNW.balances()
    assert G.films_now() == 0 and not CF.room(jan[0])
    jan[0] += dt.timedelta(minutes=30); fal["usd"] = 80.0; UNW.balances()      # the same day: asked again at every tick while the plan is held back
    assert G.films_now() == 7 and CF.room(jan[0]) and not cards()

@pytest.mark.parametrize("said", [0.0, -3.0])
def test_an_empty_purse_gives_no_film(jan, fal, said):
    fal["usd"] = said; UNW.balances(); assert G.films_now() == 0 and not CF.room(jan[0]) and G.long_kept() == 7

def test_a_balance_nobody_could_read_changes_nothing(jan, fal, setting):
    fal["usd"] = None; UNW.balances(); assert G.films_now() == G.long_kept() == 7 and CF.room(jan[0]) and not cards()
    setting("FAL_FUNDED_USD", "1"); assert G.films_now() == 7      # a figure typed long ago, never read at fal: no plan is made by it

def test_an_old_reading_is_no_reading(jan, fal):
    fal["usd"] = 1.0; UNW.balances(); assert G.films_now() == 0
    fal["usd"] = None
    for k in range(1, 5): jan[0] += dt.timedelta(days=1); UNW.balances(); assert (G.films_now() < G.long_kept()) == (k < 4), k      # three days our own books count on

def test_with_automatic_recharge_the_purse_holds_nothing_back(jan, fal, setting):
    fal["usd"] = 1.0; UNW.balances(); setting("AUTO_RELOAD_ON", "TRUE"); assert G.films_now() == 7

def test_a_film_that_stopped_half_paid_is_finished_first_and_counts_with_what_it_has(jan, fal, monkeypatch):
    u, more = one(); paper("SC1", "none", owed=True); core.store().append(CF.ST.TAB, [{"ts": core.iso(JAN1), "kind": CF.IDEA, "id": "I1", "short_id": "", "json": json.dumps({"id": "I1", "state": "waiting", "kept": "SC1"})}])
    assert G._begun_fid() == "SC1"; pay("SC1", 0.6 * u * FX, JAN1, provider="fal", item="tts"); fal["usd"] = 0.5 * u + more; UNW.balances()
    assert G.films_now() == 1 and CF._film_due(jan[0]) == "film"      # what is left would carry no new film, but it carries the rest of this one
    monkeypatch.setattr(G, "_begun_fid", lambda: ""); assert G.films_now() == 0

def test_the_film_in_the_making_goes_on_whatever_the_purse_says(jan, fal, monkeypatch):
    fal["usd"] = 0.0; UNW.balances(); monkeypatch.setattr(CF, "current", lambda: {"id": "SC1"}); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [{"id": "SC1"}] if y]); assert CF._film_due(jan[0]) == "film"

def test_what_a_begun_film_paid_is_never_counted_for_more_than_one_film(jan, fal, monkeypatch):
    u, more = one(); monkeypatch.setattr(G, "_begun_fid", lambda: "SC1"); pay("SC1", 50 * u * FX, JAN1, provider="fal", item="tts"); fal["usd"] = more + 0.01; UNW.balances()
    assert G.films_now() == 1

def test_the_month_turns_and_the_purse_does_not(jan, fal):
    jan[0] = T("2027-01-31 20:00"); fal["usd"] = purse(3); UNW.balances(); assert G.films_now() == 1      # one day left
    jan[0] = T("2027-02-01 06:00"); UNW.balances(); assert G.films_now() == 3

def test_a_finer_painter_at_fal_is_a_part_of_the_films_price_there(jan, fal, setting):
    setting("PAINTED_ON", "TRUE"); setting("PAINT_SHEET_KIND", "pic_google_wide2k"); google = G.fal_film_usd()[0]
    setting("PAINT_SHEET_KIND", "pic_gpt_wide"); assert G.fal_film_usd()[0] > google + 1

@pytest.mark.parametrize("usd", [-5, 0, 0.3, 1, 4, 9, 20, 60, None])
@pytest.mark.parametrize("spent", [0, 6000, 12900])
def test_it_never_begins_a_film_or_a_short_that_the_code_before_it_would_not(jan, fal, usd, spent):
    pay("", spent, jan[0]); before = (G.long_kept(), CF.room(jan[0]), SH._budget_ok(60.0, jan[0])[0], G.production_room_inr()); fal["usd"] = usd; UNW.balances()
    assert G.long_kept() == before[0] and G.films_now() <= before[0] and (before[1] or not CF.room(jan[0])) and (before[2] or not SH._budget_ok(60.0, jan[0])[0]) and G.production_room_inr() == before[3]


# ------------------------------------------------------------------ the Shorts
def short_usd(): return sum(x["usual_inr"] for x in CG.paid_steps("short") if x["key"] == "voice") / FX

def test_enough_for_no_film_but_for_shorts_gives_shorts_only_then_one_a_week_then_none(jan, fal, setting, monkeypatch):
    setting("STORY_3D_ON", "TRUE"); assert not G.short_redrawn(); s = G.fal_short_usd(); assert s >= short_usd() > 0      # a Short with a voice of its own
    monkeypatch.setattr(G, "fal_film_usd", lambda: (20 * s, 2 * s))
    fal["usd"] = 9 * s + 0.01; UNW.balances(); assert (G.films_now(), G.shorts_now()) == (0, 9) and G.short_held(jan[0]) == ""
    core.store().append("Specials", [{"id": "SH1", "kind": "short", "ts": core.iso(jan[0] - dt.timedelta(days=2)), "status": "POSTED", "made": core.iso(jan[0])}]); assert G.short_held(jan[0]) == ""
    fal["usd"] = 2 * s + 0.01; jan[0] += dt.timedelta(minutes=30); UNW.balances(); assert "a week" in G.short_held(jan[0]) and not SH._budget_ok(1.0, jan[0])[0]
    jan[0] += dt.timedelta(days=6); UNW.balances(); assert G.short_held(jan[0]) == ""
    fal["usd"] = 0.0; jan[0] += dt.timedelta(minutes=30); UNW.balances(); assert G.shorts_now() == 0 and not SH._budget_ok(1.0, jan[0])[0]

def test_a_short_cut_from_a_film_takes_nothing_from_fal_and_is_never_held(jan, fal):
    assert G.short_redrawn(); fal["usd"] = 0.0; UNW.balances(); assert G.shorts_now() is None and G.short_held(jan[0]) == ""

def test_the_begun_films_part_is_kept_before_a_new_short(jan, fal, setting, monkeypatch):
    setting("STORY_3D_ON", "TRUE"); s = G.fal_short_usd(); monkeypatch.setattr(G, "fal_film_usd", lambda: (20 * s, 2 * s)); fal["usd"] = 12 * s + 0.01; UNW.balances(); assert G.shorts_now() == 12
    monkeypatch.setattr(G, "_begun_fid", lambda: "SC1"); pay("SC1", 15 * s * FX, JAN1, provider="fal", item="tts"); fal["usd"] = 12 * s + 0.01; jan[0] += dt.timedelta(minutes=30); UNW.balances(); u = G.films_now()
    assert u == 1 and G.shorts_now() == 5      # 20 + 2 less the 15 paid stays for the film


# ------------------------------------------------------------------ the one card
def test_one_card_with_one_sum_and_it_leaves_by_itself(jan, fal):
    fal["usd"] = 0.0
    for _ in range(4): UNW.balances(); UNW.credit_end(); jan[0] += dt.timedelta(minutes=30)
    (c,) = cards(); need = 7 * one()[0] + one()[1]; usd = int(c["text"].split("USD ")[1].split(" ")[0])
    assert c["dedupe_key"] == "recharge|purse|2027-01|fal" and need <= usd < need + 5 and c["text"].count("for this month") == 1 and usd * FX <= G.remaining_inr()
    fal["usd"] = 100.0; UNW.balances(); UNW.credit_end(); assert not cards()

def test_he_saw_it_and_is_not_asked_again_that_week(jan, fal):
    fal["usd"] = 0.0; UNW.balances(); UNW.credit_end(); core.store().update("Owner_Actions", "id", cards()[0]["id"], {"status": "ANSWERED", "answer": "SEEN"})
    for d in range(6): jan[0] += dt.timedelta(days=1); UNW.balances(); UNW.credit_end(); assert not cards(), d
    jan[0] += dt.timedelta(days=2); UNW.balances(); UNW.credit_end(); assert len(cards()) == 1

def test_when_claudes_free_credit_ends_the_same_card_asks_for_both(jan, fal, monkeypatch):
    monkeypatch.setattr(UNW, "_claude_due", lambda now=None: {"end": dt.date(2027, 1, 10), "left": 5, "later": None}); monkeypatch.setattr(UNW, "month_need_usd", lambda: 25)
    fal["usd"] = 90.0; UNW.balances(); UNW.credit_end(); assert [c["dedupe_key"][:19] for c in cards()] == ["recharge|claude_end"]
    jan[0] += dt.timedelta(days=1); fal["usd"] = 1.0; UNW.balances(); UNW.credit_end(); (c,) = cards()
    assert c["dedupe_key"].endswith("|fal+claude") and "Claude USD 25" in c["text"] and "fal USD " in c["text"]; total = int(c["text"].split("USD ")[1].split(" ")[0]); assert total == 25 + int(c["text"].split("fal USD ")[1].split(" ")[0].rstrip(",.:"))
    from whatifs import steward as STW
    assert STW.tell_account("fal", "fal 402: exhausted balance") and STW.tell_account("claude", "credit balance is too low") and len(cards()) == 1
    jan[0] += dt.timedelta(hours=1); fal["usd"] = 90.0; UNW.balances(); UNW.credit_end(); assert [c["dedupe_key"][:19] for c in cards()] == ["recharge|claude_end"]      # only Claude is still short

def test_the_low_balances_the_card_names_are_not_asked_a_second_time(jan, fal, setting):
    for k in ("TWO_SCREENS_ON", "CARDS_RULE_ON"): setting(k, "TRUE")
    fal["usd"] = 0.0; UNW.balances(); UNW.credit_end()
    from whatifs import dash as D
    assert any(r["dedupe_key"] == "bal:fal" for r in D.low_rows()); assert [r["dedupe_key"] for r in NT.waiting() if "fal" in str(r.get("dedupe_key"))] == ["recharge|purse|2027-01|fal"]

def test_in_a_pause_the_balance_is_read_and_no_card_is_sent(jan, fal, setting):
    setting("PAUSED", "TRUE"); fal["usd"] = 1.0; UNW.credit_end(); assert fal["asked"] == 1 and G._balance("fal") == pytest.approx(1.0) and not cards()
    fal["usd"] = 90.0; jan[0] += dt.timedelta(minutes=30); UNW.credit_end(); assert G._balance("fal") == pytest.approx(90.0) and G.films_now() == 7

def test_the_weekly_line_says_what_the_purse_carries(jan, fal):
    fal["usd"] = purse(2); UNW.balances(); line = G.month_line(jan[0]); assert "2 still to come" in line and "fal" in line
    fal["usd"] = 99.0; UNW.balances(); assert "7 still to come;" in G.month_line(jan[0])
